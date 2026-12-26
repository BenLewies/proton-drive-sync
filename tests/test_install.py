"""Verify lifecycle in an isolated HOME with a recording systemctl stub."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Installation(unittest.TestCase):
    def test_install_replacement_and_removal_preserve_user_data(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            stubs = home / 'stubs'
            stubs.mkdir()
            for name, script in {'systemctl': 'printf "%s\\n" "$*" >> "$HOME/calls"'}.items():
                target = stubs / name
                target.write_text('#!/bin/bash\n' + script + '\n')
                target.chmod(0o755)
            env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home / '.config'), XDG_STATE_HOME=str(home / '.local/state'), PATH=str(stubs) + ':' + os.environ['PATH'])
            def run(script, *args):
                return subprocess.run(['bash', str(ROOT / script), *args], env=env, capture_output=True, text=True)
            shared = home / ".local/bin"
            shared.mkdir(mode=0o750, parents=True)
            original_mode = shared.stat().st_mode
            result = run('install-services.sh')
            self.assertEqual(shared.stat().st_mode, original_mode)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn('enable', (home / 'calls').read_text())
            self.assertNotIn('start', (home / 'calls').read_text())
            runtime = home / '.local/lib/proton-drive-sync/runtime/rclone'
            self.assertTrue(os.access(runtime, os.X_OK))
            self.assertEqual(runtime.read_bytes(), (ROOT / 'runtime/rclone').read_bytes())
            config = home / '.config/proton-drive-sync/config.json'
            config.write_text('{"remote":"custom:"}')
            state = home / '.local/state/proton-drive-sync'
            state.mkdir(parents=True)
            (state / 'important').write_text('inventory')
            self.assertNotEqual(run('install-services.sh').returncode, 0)
            result = run('install-services.sh', '--replace')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(list((state / 'install-backups').glob('*/service/proton-drive-sync.service')))
            self.assertEqual(config.read_text(), '{"remote":"custom:"}')
            result = run('uninstall-services.sh')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(runtime.exists())
            self.assertTrue(config.exists())
            self.assertEqual((state / 'important').read_text(), 'inventory')
            self.assertFalse((home / '.local/bin/proton-drive-sync').exists())
