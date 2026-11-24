# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Ben Lewies
"""Shared configuration; credentials remain in rclone's own config."""
import json
import os
from pathlib import Path


def read_config():
    home = Path.home()
    config = Path(os.environ.get('XDG_CONFIG_HOME', home / '.config')) / 'proton-drive-sync/config.json'
    data = json.loads(config.read_text()) if config.exists() else {}
    if not isinstance(data, dict) or set(data) - {'local_folder', 'remote', 'check_login'}:
        raise ValueError('Config accepts only local_folder, remote and check_login')
    if not isinstance(data.get('check_login', True), bool):
        raise ValueError('check_login must be true or false')
    return data


def load():
    home = Path.home()
    data = read_config()
    local = data.get('local_folder', str(home / 'ProtonDrive'))
    remote = data.get('remote', 'proton:')
    if not isinstance(local, str) or not local or not Path(local).expanduser().is_absolute():
        raise ValueError('local_folder must be an absolute path or start with ~/')
    if not isinstance(remote, str) or ':' not in remote or remote.startswith(('-', ':', '/')) or any(c in remote for c in '\n\r\0'):
        raise ValueError('remote must be a named rclone remote, for example proton:')
    local = Path(local).expanduser().resolve()
    state = Path(os.environ.get('XDG_STATE_HOME', home / '.local/state')) / 'proton-drive-sync'
    state = state.resolve()
    if local == home or local == Path('/') or local == state or local in state.parents or state in local.parents:
        raise ValueError('Choose a dedicated sync folder outside the state directory')
    return local, remote, state
