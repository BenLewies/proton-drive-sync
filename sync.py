#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Ben Lewies
"""Serialized rclone bisync runner. No network access until explicitly invoked."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import signal
import sys
import time
from config import load


def atomic(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(value)
    temporary.replace(path)


def run(mode):
    local, remote, state = load()
    os.umask(0o077)
    state.mkdir(parents=True, exist_ok=True)
    with (state / 'run.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print('A sync is already running.')
            return 0
        identity = {'local_folder': str(local), 'remote': remote}
        binding = state / 'pair.json'
        marker = state / 'initialized'
        if binding.exists() and json.loads(binding.read_text()) != identity:
            raise ValueError('Sync pair changed. Restore the original config; use a separate state directory for a new pair.')
        if marker.exists() and not binding.exists():
            raise ValueError('Legacy state detected. Follow docs/SETUP.md migration instructions before continuing.')
        if mode != 'sync' and marker.exists():
            print('Already initialized.')
            return 0
        if mode == 'sync' and not marker.exists():
            raise ValueError('Run --initialize first, with an empty local folder.')
        if mode == 'resume' and not binding.exists():
            raise ValueError('No interrupted initialization to resume.')
        if mode == 'initialize':
            local.mkdir(parents=True, exist_ok=True)
            if any(local.iterdir()):
                raise ValueError('Initial setup requires an empty local folder. Move existing files aside first.')
        if not local.is_dir():
            raise ValueError('Local folder is unavailable; refusing synchronization.')
        if not binding.exists():
            atomic(binding, json.dumps(identity) + '\n')
        os.utime(state / 'run.lock', None)
        (state / 'progress.jsonl').write_text('')
        args = ['rclone', 'bisync', str(local), remote,
                '--workdir', str(state / 'bisync'), '--compare', 'size,checksum', '--checksum',
                '--protondrive-enable-caching=false', '--conflict-resolve', 'none',
                '--conflict-loser', 'num', '--resilient', '--recover', '--max-lock', '2m',
                '--verbose', '--stats', '2s', '--use-json-log', '--log-file', str(state / 'progress.jsonl')]
        code = 1
        try:
            if mode != 'sync':
                subprocess.run(['rclone', 'lsd', remote], check=True, stdout=subprocess.DEVNULL)
                args += ['--resync', '--resync-mode', 'path2', '--backup-dir1',
                         str(state / 'recovery-backups' / time.strftime('%Y%m%d-%H%M%S'))]
            code = subprocess.run(args, check=False).returncode
            if code == 0:
                marker.touch()
            return code
        finally:
            atomic(state / 'last-result', f'{code} {int(time.time())}\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--initialize', action='store_true', help='Download cloud contents into an empty local folder and establish a baseline')
    group.add_argument('--resume-initialize', action='store_true', help='Resume an interrupted initial download, preferring cloud versions')
    args = parser.parse_args()
    # Let finally record an interrupted run when systemd stops the process group.
    signal.signal(signal.SIGTERM, lambda number, frame: sys.exit(128 + number))
    try:
        return run('initialize' if args.initialize else 'resume' if args.resume_initialize else 'sync')
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f'Proton Drive Sync: {exc}', file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
