#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Ben Lewies
"""Check remote access without syncing; credentials stay in interactive rclone."""
import argparse
import json
import subprocess
import tempfile

import backend
from config import load, read_config


def check(force=False):
    try:
        _, remote, _ = load()
        if not force and not read_config().get('check_login', True):
            return {'state': 'disabled', 'detail': 'Automatic account checks are disabled.'}
    except (OSError, ValueError):
        return {'state': 'configuration_error', 'detail': 'Check the ProtonSync configuration.'}
    if not backend.available():
        return {'state': 'missing_dependency', 'detail': 'Sync runtime unavailable. Check the installation guide.'}
    # Discard directory names; retain at most 16 KiB of diagnostic text privately
    # for classification. Never return raw stderr, account data or filenames.
    with tempfile.TemporaryFile() as errors:
        try:
            result = subprocess.run([
                backend.RCLONE, 'lsd', remote, '--max-depth', '1',
                '--contimeout', '8s', '--timeout', '15s', '--retries', '1',
                '--low-level-retries', '1', '--ask-password=false', '--log-level', 'ERROR',
            ], stdout=subprocess.DEVNULL, stderr=errors, timeout=25)
        except subprocess.TimeoutExpired:
            return {'state': 'unavailable', 'detail': 'Account check timed out. Check your connection and try again.'}
        except OSError:
            return {'state': 'unavailable', 'detail': 'Could not run the account check.'}
        if result.returncode == 0:
            return {'state': 'ready', 'detail': 'Account access verified.'}
        errors.seek(0)
        message = errors.read(16384).decode('utf-8', errors='replace').lower()
    if "didn't find section in config file" in message:
        return {'state': 'not_configured', 'detail': 'Sign in to Proton Drive with rclone to finish account setup.'}
    if any(term in message for term in (
            'invalid credentials', 'invalid refresh token', 'invalid access token',
            'incorrect username or password', 'invalid username or password',
            'unauthorized', '401', 'session expired', 'invalid 2fa')):
        return {'state': 'login_required', 'detail': 'Account authentication failed. Sign in again with rclone.'}
    return {'state': 'unavailable', 'detail': 'Could not verify account access. Check your connection or open account setup.'}


def login():
    if not backend.available():
        print('Sync runtime unavailable. Check the installation guide.')
        input('Press Enter to close. ')
        return 1
    try:
        _, remote, _ = load()
    except (OSError, ValueError):
        print('Fix the ProtonSync configuration before signing in.')
        input('Press Enter to close. ')
        return 1
    name = remote.split(':', 1)[0]
    print('ProtonSync — account setup\n')
    print('First open https://drive.proton.me in your browser and sign in once.')
    print('In rclone, create a new remote named ' + ascii(name) + ' using the protondrive backend,')
    print('or edit that existing remote to update your password and current two-factor code.')
    print('Enter credentials only in rclone prompts. Quit rclone when finished.')
    print('This does not initialize sync or start the sync timer.\n')
    subprocess.run([backend.RCLONE, 'config'], check=False)
    result = check(force=True)
    print('\n' + result['detail'])
    if result['state'] == 'ready':
        print('Account connected. Follow docs/SETUP.md if file synchronization is not initialized yet.')
    input('Press Enter to close. ')
    return 0 if result['state'] == 'ready' else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--login', action='store_true', help='Open interactive rclone account setup')
    parser.add_argument('--force', action='store_true', help='Check access even if automatic checks are disabled')
    args = parser.parse_args()
    if args.login:
        return login()
    print(json.dumps(check(force=args.force)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
