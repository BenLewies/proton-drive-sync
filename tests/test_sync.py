import fcntl
import importlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config
import sync


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.local = self.home / 'ProtonDrive'
        self.state = self.home / '.local/state/proton-drive-sync'
        self.env = patch.dict(os.environ, {'HOME': str(self.home), 'XDG_CONFIG_HOME': str(self.home / '.config'), 'XDG_STATE_HOME': str(self.home / '.local/state')})
        self.env.start()
        self.addCleanup(self.env.stop)
        old_umask = os.umask(0o077)
        self.addCleanup(os.umask, old_umask)
        self.proc = patch('sync.subprocess.run', return_value=subprocess.CompletedProcess([], 0))
        self.mock = self.proc.start()
        self.addCleanup(self.proc.stop)

    def test_declined_first_download_leaves_pair_unbound(self):
        with patch('builtins.input', return_value=''), patch('sys.stdout', new_callable=io.StringIO) as output:
            self.assertEqual(sync.run('initialize', confirm=True), 0)
        self.assertIn('proton:', output.getvalue())
        self.assertIn(str(self.local), output.getvalue())
        self.assertFalse(self.local.exists())
        self.assertFalse((self.state / 'pair.json').exists())
        self.mock.assert_not_called()

    def test_manual_runs_without_services(self):
        with patch('builtins.input', side_effect=['YES', 'no', 'YES']), patch('sys.stdout', new_callable=io.StringIO):
            sync.run('initialize', confirm=True)
            self.mock.reset_mock()
            sync.run('sync', confirm=True)
            self.mock.assert_not_called()
            sync.run('sync', confirm=True)
        self.mock.assert_called_once()
        self.assertEqual(self.mock.call_args.args[0][:2], ['rclone', 'bisync'])
        self.assertFalse((self.home / '.config/systemd').exists())

    def test_uninitialized_does_not_call_rclone(self):
        with self.assertRaisesRegex(ValueError, 'initialize'):
            sync.run('sync')
        self.mock.assert_not_called()

    def test_nonempty_folder_is_preserved(self):
        self.local.mkdir()
        (self.local / 'important.txt').write_text('keep')
        with self.assertRaisesRegex(ValueError, 'empty'):
            sync.run('initialize')
        self.assertEqual((self.local / 'important.txt').read_text(), 'keep')
        self.mock.assert_not_called()

    def test_successful_initialization_and_regular_sync(self):
        self.assertEqual(sync.run('initialize'), 0)
        self.assertTrue((self.state / 'initialized').exists())
        self.assertIn('--resync', self.mock.call_args.args[0])
        self.assertEqual(sync.run('sync'), 0)
        self.assertNotIn('--resync', self.mock.call_args.args[0])

    def test_failed_initialization_can_be_explicitly_resumed(self):
        self.mock.side_effect = [subprocess.CompletedProcess([], 0), subprocess.CompletedProcess([], 7)]
        self.assertEqual(sync.run('initialize'), 7)
        self.assertFalse((self.state / 'initialized').exists())
        self.assertTrue((self.state / 'last-result').read_text().startswith('7 '))
        self.mock.side_effect = None
        self.assertEqual(sync.run('resume'), 0)
        self.assertTrue((self.state / 'initialized').exists())

    def test_authentication_failure_is_recorded(self):
        self.mock.side_effect = subprocess.CalledProcessError(5, ['rclone'])
        with self.assertRaises(subprocess.CalledProcessError):
            sync.run('initialize')
        self.assertFalse((self.state / 'initialized').exists())
        self.assertTrue((self.state / 'last-result').read_text().startswith('1 '))

    def test_resume_without_prior_attempt_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'interrupted'):
            sync.run('resume')
        self.mock.assert_not_called()

    def test_changed_pair_is_rejected(self):
        sync.run('initialize')
        self.mock.reset_mock()
        folder = self.home / '.config/proton-drive-sync'
        folder.mkdir(parents=True)
        (folder / 'config.json').write_text('{"remote":"other:"}')
        with self.assertRaisesRegex(ValueError, 'pair changed'):
            sync.run('sync')
        self.mock.assert_not_called()

    def test_missing_local_folder_is_rejected(self):
        sync.run('initialize')
        self.local.rmdir()
        self.mock.reset_mock()
        with self.assertRaisesRegex(ValueError, 'unavailable'):
            sync.run('sync')
        self.mock.assert_not_called()

    def test_legacy_state_is_not_silently_adopted(self):
        self.state.mkdir(parents=True)
        (self.state / 'initialized').touch()
        with self.assertRaisesRegex(ValueError, 'Legacy'):
            sync.run('sync')
        self.mock.assert_not_called()

    def test_overlapping_run_is_skipped(self):
        self.state.mkdir(parents=True)
        with (self.state / 'run.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertEqual(sync.run('initialize'), 0)
        self.mock.assert_not_called()

    def test_state_cannot_be_inside_local_folder(self):
        folder = self.home / '.config/proton-drive-sync'
        folder.mkdir(parents=True)
        (folder / 'config.json').write_text(json.dumps({'local_folder': str(self.home / '.local')}))
        with self.assertRaisesRegex(ValueError, 'dedicated'):
            config.load()

    def test_status_does_not_claim_success_before_initialization(self):
        status = importlib.import_module('status')
        with patch.object(status, 'STATE', self.state), patch.object(status, 'LOCAL', self.local):
            result = status.build(False, None, False)
        self.assertFalse(result['synced'])
        self.assertIn('Initial sync required', result['detail'])

    def test_widget_reads_original_legacy_pair_without_migrating_it(self):
        status = importlib.import_module('status')
        self.state.mkdir(parents=True)
        (self.state / 'initialized').touch()
        with patch.object(status, 'STATE', self.state), patch.object(status, 'LOCAL', self.local), patch.object(status, 'REMOTE', 'proton:'), patch.object(status, 'build', return_value={'text': 'legacy readable'}) as build, patch('sys.stdout', new_callable=io.StringIO) as output:
            status.main()
            self.assertEqual(json.loads(output.getvalue())['text'], 'legacy readable')
            build.assert_called_once()
        self.assertFalse((self.state / 'pair.json').exists())

    def test_widget_rejects_unbound_legacy_state_for_a_different_remote(self):
        status = importlib.import_module('status')
        self.state.mkdir(parents=True)
        (self.state / 'initialized').touch()
        with patch.object(status, 'STATE', self.state), patch.object(status, 'LOCAL', self.local), patch.object(status, 'REMOTE', 'other:'), patch('sys.stdout', new_callable=io.StringIO) as output:
            status.main()
            self.assertTrue(json.loads(output.getvalue())['error'])

    def test_ambiguous_rename_is_not_misrepresented(self):
        status = importlib.import_module('status')
        delta = status.changes({'a': (1, 'sha1:x'), 'b': (1, 'sha1:x')}, {'c': (1, 'sha1:x')})
        self.assertEqual(delta['moved/renamed'], [])
        self.assertEqual(delta['deleted'], {'a', 'b'})

    def test_interrupted_inventory_does_not_show_synced(self):
        status = importlib.import_module('status')
        inventory = self.state / 'bisync'
        inventory.mkdir(parents=True)
        (inventory / 'test.path1.lst').write_text('incomplete')
        with patch.object(status, 'STATE', self.state), patch.object(status, 'LOCAL', self.local):
            result = status.build(False, (0, 1), True)
        self.assertFalse(result['synced'])
        self.assertIn('Counts unavailable', result['diagnostics'])


@unittest.skipUnless(shutil.which('rclone'), 'Optional integration test requires rclone')
class LocalBackendIntegration(unittest.TestCase):
    def test_initialize_bidirectional_updates_and_deletion(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            cloud = home / 'cloud'
            cloud.mkdir()
            (cloud / 'from-cloud.txt').write_text('cloud content')
            cfg = home / '.config/proton-drive-sync'
            cfg.mkdir(parents=True)
            (cfg / 'config.json').write_text(json.dumps({'remote': 'fixture:' + str(cloud)}))
            rc = home / 'rclone.conf'
            rc.write_text('[fixture]\ntype = local\n')
            env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home / '.config'), XDG_STATE_HOME=str(home / '.local/state'), RCLONE_CONFIG=str(rc))
            runner = str(Path(__file__).resolve().parents[1] / 'sync.py')
            def run(*args):
                result = subprocess.run([sys.executable, runner, *args], env=env, capture_output=True, text=True, timeout=60)
                self.assertEqual(result.returncode, 0, result.stderr)
            run('--initialize')
            local = home / 'ProtonDrive'
            self.assertEqual((local / 'from-cloud.txt').read_text(), 'cloud content')
            (local / 'from-local.txt').write_text('local content')
            (cloud / 'new-cloud.txt').write_text('new cloud')
            run()
            self.assertEqual((cloud / 'from-local.txt').read_text(), 'local content')
            self.assertEqual((local / 'new-cloud.txt').read_text(), 'new cloud')
            # Three files: one deletion stays below rclone's default deletion threshold.
            (local / 'from-cloud.txt').unlink()
            run()
            self.assertFalse((cloud / 'from-cloud.txt').exists())


if __name__ == '__main__':
    unittest.main()
