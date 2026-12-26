"""Desktop sign-in tests. Never contact Proton or use a real configuration."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import account
import backend


class TestAccount(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.path = self.home / 'test.conf'
        env = patch.dict(os.environ, HOME=temp.name, XDG_CONFIG_HOME=temp.name,
                         XDG_STATE_HOME=temp.name, XDG_RUNTIME_DIR=temp.name,
                         RCLONE_CONFIG=str(self.path))
        env.start()
        self.addCleanup(env.stop)
        for target, value in [('config_path', self.path), ('obscure', 'obscured')]:
            stub = patch('account.' + target, return_value=value)
            stub.start()
            self.addCleanup(stub.stop)
        verify = patch('account.verify', side_effect=self.verify)
        self.verify_mock = verify.start()
        self.addCleanup(verify.stop)

    def verify(self, path, name):
        self.assertNotEqual(path, self.path)
        self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)
        self.assertNotIn('secret-password', path.read_text())
        self.assertNotIn('previous-token', path.read_text())
        with path.open('a') as stream:
            stream.write('client_refresh_token = sample-token\n')

    def test_first_login(self):
        account.Account().connect('demo', 'secret-password', '012345', 'secret-password')
        data = self.path.read_text()
        self.assertIn('client_refresh_token = sample-token', data)
        self.assertNotIn('012345', data)
        self.assertIn('mailbox_password = obscured', data)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.assertFalse((self.home / 'ProtonDrive').exists())
        self.assertFalse(self.verify_mock.call_args.args[0].exists())

    def test_reconnect_preserves_settings_and_other_sections(self):
        other = '[unrelated]\ntype = local\n# hello\n'
        self.path.write_text('[proton]\ntype = protondrive\nusername = demo\nencoding = Slash\n'
                             'client_refresh_token = previous-token\n' + other)
        profile = account.Account()
        self.assertEqual(profile.username, 'demo')
        with self.assertRaises(account.SetupError):
            profile.connect('other', 'secret-password')
        self.verify_mock.assert_not_called()
        profile.connect('demo', 'secret-password')
        self.assertIn('encoding = Slash', self.path.read_text())
        self.assertTrue(self.path.read_text().endswith(other))

    def test_saved_authenticator_and_mailbox_survive_reconnect(self):
        original = ('[proton]\ntype = protondrive\nusername = demo\n'
                    'otp_secret_key = test-obscured\nmailbox_password = test-mailbox\n')
        for code in ('', '012345'):
            with self.subTest(manual=bool(code)):
                self.path.write_text(original + '2fa = 111111\n')
                profile = account.Account()
                self.assertTrue(profile.automatic_2fa)
                def verify_login(path, name):
                    staged = path.read_text()
                    self.assertIn('otp_secret_key = test-obscured', staged)
                    self.assertNotIn('111111', staged)
                    self.assertEqual('2fa =' in staged, bool(code))
                    self.verify(path, name)
                self.verify_mock.side_effect = verify_login
                profile.connect('demo', 'secret-password', code)
                saved = self.path.read_text()
                self.assertIn('otp_secret_key = test-obscured', saved)
                self.assertIn('mailbox_password = test-mailbox', saved)
                self.assertNotIn('2fa =', saved)

    def test_rejects_loss_of_saved_authenticator(self):
        original = '[proton]\ntype = protondrive\nusername = demo\notp_secret_key = test-obscured\n'
        self.path.write_text(original)
        def drop_key(path, name):
            path.write_text('[proton]\ntype = protondrive\nusername = demo\nclient_refresh_token = new\n')
        self.verify_mock.side_effect = drop_key
        with self.assertRaisesRegex(account.SetupError, 'preserve'):
            account.Account().connect('demo', 'secret-password')
        self.assertEqual(self.path.read_text(), original)

    def test_rejected_login_keeps_original(self):
        original = '[proton]\ntype = protondrive\nusername = demo\n'
        self.path.write_text(original)
        self.verify_mock.side_effect = account.SetupError('Try again')
        with self.assertRaises(account.SetupError):
            account.Account().connect('demo', 'secret-password')
        self.assertEqual(self.path.read_text(), original)
        self.assertFalse(self.verify_mock.call_args.args[0].exists())

    def test_rejects_concurrent_edit(self):
        def change(path, name):
            self.verify(path, name)
            self.path.write_text('# changed')
        self.verify_mock.side_effect = change
        with self.assertRaisesRegex(account.SetupError, 'changed'):
            account.Account().connect('demo', 'secret-password')
        self.assertEqual(self.path.read_text(), '# changed')

    def test_refuses_unsupported_config_and_existing_sync_without_identity(self):
        for data in ['RCLONE_ENCRYPT_V0:\n', '[proton]\ntype = local\n']:
            self.path.write_text(data)
            with self.assertRaises(account.SetupError):
                account.Account()
        self.path.unlink()
        self.path.symlink_to(self.home / 'other')
        with self.assertRaises(account.SetupError):
            account.Account()
        self.path.unlink()
        profile = account.Account()
        profile.state.mkdir()
        (profile.state / 'initialized').touch()
        with self.assertRaises(account.SetupError):
            profile.connect('demo', 'secret-password')
        self.verify_mock.assert_not_called()

    def test_bad_input_stays_local(self):
        for invalid in [('a\nb','pass',''), ('user','pass','1234'), ('user','','')]:
            with self.assertRaises(account.SetupError):
                account.Account().connect(*invalid)
        self.verify_mock.assert_not_called()


class TestTransport(unittest.TestCase):
    def test_password_uses_pipe(self):
        with patch('account.subprocess.run', return_value=subprocess.CompletedProcess([], 0, 'ok\n')) as run:
            account.obscure('secret-password')
            self.assertEqual(run.call_args.args[0], [backend.RCLONE, 'obscure', '-'])
            self.assertEqual(run.call_args.kwargs['input'], 'secret-password\n')

    def test_error_message_is_safe(self):
        result = subprocess.CompletedProcess([], 1, stderr=b'Invalid 2FA private-data')
        with patch('account.subprocess.run', return_value=result):
            with self.assertRaises(account.SetupError) as exc:
                account.verify(Path('example'), 'proton')
            self.assertNotIn('private-data', str(exc.exception))
            self.assertIn('six-digit', str(exc.exception))
