# SPDX-License-Identifier: MIT
"""Stage a Proton login separately. Commit only the verified account section."""
import configparser
import os
from pathlib import Path
import re
import subprocess
import tempfile

import backend
from config import load


class SetupError(Exception):
    """Only fixed, user-facing messages may be raised here."""


ADVANCED = 'This account needs advanced setup. Open rclone to manage it.'
CHANGED = 'Your settings changed. Close this window and try again.'


def login_env():
    # A configured dump file or remote override must never affect a trial login.
    return {k: v for k, v in os.environ.items() if not k.startswith('RCLONE_')}


def config_path():
    result = subprocess.run([backend.RCLONE, 'config', 'file', '--ask-password=false'],
                            capture_output=True, text=True, timeout=5)
    lines = result.stdout.splitlines()
    if result.returncode or not lines or not Path(lines[-1]).is_absolute():
        raise SetupError(ADVANCED)
    return Path(lines[-1])


def read_file(path):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise SetupError(ADVANCED)
    if not path.exists():
        return ''
    if path.stat().st_size > 4_000_000:
        raise SetupError(ADVANCED)
    data = path.read_bytes().decode('utf-8')
    if 'RCLONE_ENCRYPT_V' in data or '\0' in data:
        raise SetupError(ADVANCED)
    return data


def section(data, name):
    # Preserve comments, ordering and whitespace in every unrelated remote.
    headers = list(re.finditer(r'(?m)^[ \t]*\[([^\]\r\n]+)\][^\n]*', data))
    matches = [i for i, h in enumerate(headers) if h[1].casefold() == name.casefold()]
    if not matches:
        return len(data), len(data), {}
    if len(matches) != 1 or headers[matches[0]][1] != name:
        raise SetupError(ADVANCED)
    i = matches[0]
    start = headers[i].start()
    end = headers[i+1].start() if i+1 < len(headers) else len(data)
    parser = configparser.ConfigParser(interpolation=None, delimiters=('=',))
    try:
        parser.read_string(data[start:end])
        values = dict(parser[name])
    except (configparser.Error, KeyError):
        raise SetupError(ADVANCED) from None
    if (values.get('type') != 'protondrive' or not values.get('username')
            or any('\n' in v for v in values.values())):
        raise SetupError(ADVANCED)
    return start, end, values


def obscure(secret):
    result = subprocess.run([backend.RCLONE, 'obscure', '-'], input=secret + '\n', env=login_env(),
                            capture_output=True, text=True, timeout=5)
    value = result.stdout.strip()
    if result.returncode or not re.fullmatch(r'[a-zA-Z0-9_-]+', value):
        raise SetupError('Could not save your password. Check your rclone installation.')
    return value


def validate(username, password, code, mailbox):
    if not username or not password:
        raise SetupError('Enter your Proton email and password.')
    if not re.fullmatch(r'[A-Za-z0-9_.+@-]{1,254}', username):
        raise SetupError('Check your Proton email or username.')
    if code and not re.fullmatch('[0-9]{6}', code):
        raise SetupError('Enter the six digits from your authenticator.')
    if any(c in password + mailbox for c in '\r\n\0'):
        raise SetupError('Remove line breaks from your password.')


def verify(path, name):
    try:
        result = subprocess.run([backend.RCLONE, 'lsd', name + ':', '--config', str(path),
                                 '--ask-password=false', '--max-depth', '1',
                                 '--retries', '1', '--low-level-retries', '1',
                                 '--contimeout', '8s', '--timeout', '15s', '--log-level', 'ERROR'],
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.PIPE, env=login_env(), timeout=35)
    except subprocess.TimeoutExpired:
        raise SetupError('Connection timed out. Check your internet and try again.') from None
    if result.returncode == 0:
        return
    message = result.stderr[:16384].lower()
    if any(k in message for k in (b'2fa', b'two-factor', b'totp', b'authentication code')):
        raise SetupError('Enter a fresh six-digit code from your authenticator.')
    if b'429' in message or b'too many' in message:
        raise SetupError('Too many attempts. Wait a few minutes before trying again.')
    if any(k in message for k in (b'network', b'timeout', b'dial tcp', b'no such host')):
        raise SetupError('Can’t reach Proton Drive. Check your connection and try again.')
    if b'mailbox' in message or b'unlock' in message:
        raise SetupError('Check your mailbox password under More options.')
    if b'credential' in message or b'401' in message or b'password' in message:
        raise SetupError('Check your email, password and two-factor code.')
    raise SetupError('Open Proton Drive in your browser once, then try again.')


class Account:
    def __init__(self):
        _, self.remote, self.state = load()
        self.name = self.remote.split(':', 1)[0]
        if not re.fullmatch(r'[a-zA-Z0-9_][a-zA-Z0-9_. -]*', self.name):
            raise SetupError(ADVANCED)
        prefix = 'RCLONE_CONFIG_' + self.name.upper().replace('-', '_').replace(' ', '_') + '_'
        if any(key.startswith((prefix, 'RCLONE_PROTONDRIVE_')) for key in os.environ):
            raise SetupError(ADVANCED)
        self.path = config_path()
        _, _, values = section(read_file(self.path), self.name)
        if not values and self.has_history():
            raise SetupError('Restore the original rclone account before reconnecting this folder.')
        self.username = values.get('username', '')
        self.automatic_2fa = bool(values.get('otp_secret_key'))
        self.two_passwords = bool(values.get('mailbox_password'))

    def has_history(self):
        return any((self.state / f).exists() for f in ('initialized', 'pair.json'))

    def connect(self, username, password, code='', mailbox=''):
        validate(username, password, code, mailbox)
        before = read_file(self.path)
        start, end, previous = section(before, self.name)
        if (previous.get('username', '') != self.username
                or bool(previous.get('otp_secret_key')) != self.automatic_2fa):
            raise SetupError(CHANGED)
        if self.username and self.username != username:
            raise SetupError('Reconnect the same account to protect your synced files.')
        if not self.username and self.has_history():
            raise SetupError('This folder already has a sync history. Restore its original account in rclone.')
        fields = {k: v for k, v in previous.items() if not k.startswith('client_')
                  and k not in ('password', '2fa')}
        fields.update(type='protondrive', username=username, password=obscure(password))
        if code:
            fields['2fa'] = code
        if mailbox:
            fields['mailbox_password'] = obscure(mailbox)
        header = '[' + self.name + ']\n'
        with tempfile.TemporaryDirectory(prefix='protonsync-', dir=os.getenv('XDG_RUNTIME_DIR')) as folder:
            trial = Path(folder) / 'rclone.conf'
            trial.write_text(header + ''.join(f'{k} = {v}\n' for k, v in fields.items()))
            verify(trial, self.name)
            verified = read_file(trial)
            _, _, saved = section(verified, self.name)
            # Let rclone handle the saved authenticator, including when a
            # one-time code overrides it for this login only.
            if saved.get('otp_secret_key') != previous.get('otp_secret_key'):
                raise SetupError('Could not preserve automatic two-factor authentication. Nothing was saved.')
            if saved.get('username') != username or not saved.get('client_refresh_token'):
                raise SetupError('Proton did not save a session. Try signing in again.')
            verified = re.sub(r'(?im)^[ \t]*2fa[ \t]*=.*(?:\n|$)', '', verified)
        prefix = before[:start]
        if prefix and not prefix.endswith('\n'):
            prefix += '\n'
        updated = prefix + verified.rstrip() + '\n\n' + before[end:]
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as out:
            temp = Path(out.name)
            try:
                out.write(updated.encode())
                out.flush()
                os.fsync(out.fileno())
                if (load()[1] != self.remote or config_path() != self.path
                        or (not self.username and self.has_history()) or read_file(self.path) != before):
                    raise SetupError(CHANGED)
                os.replace(temp, self.path)
            finally:
                temp.unlink(missing_ok=True)
