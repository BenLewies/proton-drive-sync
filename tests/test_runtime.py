"""Exercise the shipped helper without PATH tools, credentials or a network."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import account
import backend


class Runtime(unittest.TestCase):
    def test_signin_primitives_and_proton_backend(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {
            'HOME': folder, 'XDG_CONFIG_HOME': folder, 'PATH': ''
        }, clear=True):
            self.assertTrue(backend.available())
            providers = subprocess.check_output([backend.RCLONE, 'config', 'providers'], timeout=10)
            self.assertIn('protondrive', {p['Name'] for p in json.loads(providers)})
            self.assertTrue(account.config_path().is_relative_to(Path(folder)))
            self.assertTrue(account.obscure('test-only'))

    def test_missing_bundle_never_runs_path_helper(self):
        with tempfile.TemporaryDirectory() as folder:
            dummy = Path(folder) / 'rclone'
            dummy.touch(mode=0o755)
            with patch.dict(os.environ, PATH=folder), patch.object(backend, 'RCLONE', str(dummy) + '.absent'):
                self.assertFalse(backend.available())
