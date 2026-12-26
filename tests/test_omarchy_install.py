"""Verify native installation with isolated HOME and mocked desktop IPC only."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('omarchy') and shutil.which('omarchy-plugin-add'),
                     'Native installation check requires Omarchy')
class OmarchyInstallation(unittest.TestCase):
    def test_native_add_uses_standard_directory_and_enables_widget(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            # Include current working changes, rather than cloning an older HEAD.
            source = home / 'source'
            source.mkdir()
            paths = subprocess.check_output(
                ['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'],
                cwd=ROOT).decode().split('\0')
            for name in filter(None, paths):
                target = source / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / name, target)
            subprocess.run(['git', 'init', '-q', str(source)], check=True)
            subprocess.run(['git', '-C', str(source), 'add', '.'], check=True)
            subprocess.run(['git', '-C', str(source), '-c', 'user.name=Installation Test',
                            '-c', 'user.email=test@example.invalid', 'commit',
                            '--no-gpg-sign', '-qm', 'Installation fixture'], check=True)
            stubs = home / 'stubs'
            stubs.mkdir()
            shell = stubs / 'omarchy-shell'
            shell.write_text('''#!/bin/bash
set -eu
printf '%s\\n' "$*" >> "$HOME/shell-calls"
case "$*" in
  'shell rescanPlugins') ;;
  'shell listPlugins') omarchy-plugin-catalog ;;
  'shell enablePlugin bjl.proton-drive {}') printf 'ok\\n' ;;
  *) exit 1 ;;
esac
''')
            shell.chmod(0o755)
            env = dict(os.environ, HOME=str(home),
                       XDG_CONFIG_HOME=str(home / '.config'),
                       XDG_STATE_HOME=str(home / '.local/state'),
                       XDG_CACHE_HOME=str(home / '.cache'),
                       PATH=str(stubs) + ':' + os.environ['PATH'])
            # Local Git transport keeps this offline. Git, manifest validation,
            # catalog discovery and native enable commands remain real.
            result = subprocess.run(
                ['omarchy', 'plugin', 'add', str(source), '--enable', '--yes'],
                env=env, capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            installed = home / '.config/omarchy/plugins/bjl.proton-drive'
            manifest = json.loads((installed / 'manifest.json').read_text())
            self.assertTrue((installed / manifest['entryPoints']['barWidget']).is_file())
            for name in ('status.py', 'config.py', 'auth.py', 'account.py', 'signin.py', 'install-services.sh',
                         'uninstall-services.sh', 'systemd/proton-drive-sync.service',
                         'systemd/proton-drive-sync.timer', 'assets/bar-synced.svg', 'i18n/en.json'):
                self.assertTrue((installed / name).is_file(), name)
            self.assertEqual((home / 'shell-calls').read_text().splitlines(), [
                'shell rescanPlugins', 'shell listPlugins',
                'shell enablePlugin bjl.proton-drive {}'])
            self.assertFalse((home / '.config/systemd/user').exists())
            self.assertFalse((home / 'ProtonDrive').exists())
            isolated = dict(env, PATH=str(stubs), RCLONE_CONFIG=str(home / 'empty.conf'))
            auth = subprocess.run([shutil.which('python3'), str(installed / 'auth.py')],
                                  env=isolated, capture_output=True, text=True, timeout=15, check=True)
            self.assertEqual(json.loads(auth.stdout)['state'], 'not_configured', auth.stdout)
            (installed / 'keep.txt').write_text('keep')
            duplicate = subprocess.run(
                ['omarchy', 'plugin', 'add', str(source), '--yes'],
                env=env, capture_output=True, text=True, timeout=60)
            self.assertNotEqual(duplicate.returncode, 0)
            self.assertEqual((installed / 'keep.txt').read_text(), 'keep')
