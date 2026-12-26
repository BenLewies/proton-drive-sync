"""Account checks must never transfer files or expose authentication output."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import auth
import backend
import config


class AccountChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        env = patch.dict(os.environ, HOME=str(self.home),
                         XDG_CONFIG_HOME=str(self.home / '.config'),
                         XDG_STATE_HOME=str(self.home / '.local/state'))
        env.start()
        self.addCleanup(env.stop)
        dep = patch('auth.backend.available', return_value=True)
        dep.start()
        self.addCleanup(dep.stop)

    def result(self, code=0, message=''):
        def run(args, **kwargs):
            self.assertEqual(args[:2], [backend.RCLONE, 'lsd'])
            self.assertEqual(kwargs['stdout'], subprocess.DEVNULL)
            self.assertEqual(kwargs['timeout'], 25)
            self.assertIn('--ask-password=false', args)
            kwargs['stderr'].write(message.encode())
            return subprocess.CompletedProcess(args, code)
        return patch('auth.subprocess.run', side_effect=run)

    def test_success_checks_access_without_sync_or_state(self):
        with self.result() as run:
            self.assertEqual(auth.check()['state'], 'ready')
        self.assertEqual(run.call_args.args[0][2], 'proton:')
        self.assertFalse((self.home / '.local/state').exists())
        self.assertFalse((self.home / 'ProtonDrive').exists())

    def test_missing_remote_facilitates_setup(self):
        with self.result(1, "didn't find section in config file"):
            self.assertEqual(auth.check()['state'], 'not_configured')

    def test_authentication_failure_is_sanitized(self):
        with self.result(1, '401 Unauthorized secret-token private-filename'):
            result = auth.check()
        self.assertEqual(result['state'], 'login_required')
        self.assertNotIn('secret-token', json.dumps(result))
        self.assertNotIn('private-filename', json.dumps(result))

    def test_network_failure_does_not_claim_logged_out(self):
        with self.result(1, 'dial tcp: network is unreachable'):
            self.assertEqual(auth.check()['state'], 'unavailable')

    def test_timeout_is_not_an_authentication_failure(self):
        with patch('auth.subprocess.run', side_effect=subprocess.TimeoutExpired('rclone', 25)):
            self.assertEqual(auth.check()['state'], 'unavailable')

    def test_missing_dependency(self):
        with patch('auth.backend.available', return_value=None), patch('auth.subprocess.run') as run:
            self.assertEqual(auth.check()['state'], 'missing_dependency')
            run.assert_not_called()

    def test_disabled_checks_do_not_contact_remote_but_manual_check_works(self):
        folder = self.home / '.config/proton-drive-sync'
        folder.mkdir(parents=True)
        (folder / 'config.json').write_text('{"check_login":false,"remote":"custom:Documents"}')
        with self.result() as run:
            self.assertEqual(auth.check()['state'], 'disabled')
            run.assert_not_called()
            self.assertEqual(auth.check(force=True)['state'], 'ready')
            self.assertEqual(run.call_args.args[0][2], 'custom:Documents')

    def test_invalid_configuration_is_reported_without_running_rclone(self):
        folder = self.home / '.config/proton-drive-sync'
        folder.mkdir(parents=True)
        (folder / 'config.json').write_text('{"check_login":"false"}')
        with patch('auth.subprocess.run') as run:
            self.assertEqual(auth.check()['state'], 'configuration_error')
            run.assert_not_called()
        with self.assertRaises(ValueError):
            config.load()

    def test_login_uses_interactive_config_then_checks_access_without_sync(self):
        with patch('auth.subprocess.run') as run, patch('builtins.input'), \
                patch('auth.check', return_value={'state': 'ready', 'detail': 'Account access verified.'}) as check, \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(auth.login(), 0)
        run.assert_called_once_with([backend.RCLONE, 'config'], check=False)
        check.assert_called_once_with(force=True)
