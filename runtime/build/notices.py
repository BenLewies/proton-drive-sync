# SPDX-License-Identifier: MIT
"""Collect root licenses and notices from the modules linked into this build."""
from pathlib import Path
import subprocess


def go(*args):
    return subprocess.check_output(['go', *args], text=True).strip()


def emit(name, path):
    print(f'===== {name} / {path.name} =====')
    print('\n'.join(line.rstrip() for line in path.read_text(encoding='utf-8-sig').strip().splitlines()))


emit('Go ' + go('env', 'GOVERSION'), Path(go('env', 'GOROOT')) / 'LICENSE')
template = '{{if .Module}}{{if not .Module.Main}}{{.Module.Path}}@{{.Module.Version}} {{.Module.Dir}}{{end}}{{end}}'
for line in sorted(set(go('list', '-mod=readonly', '-deps', '-f', template, '.').splitlines())):
    if not line:
        continue
    name, directory = line.split(' ', 1)
    files = sorted(p for p in Path(directory).iterdir() if p.is_file()
                   and p.name.upper().startswith(('LICENSE', 'LICENCE', 'COPYING', 'NOTICE', 'COPYRIGHT')))
    if not files:
        raise SystemExit('Missing license for ' + name)
    for path in files:
        emit(name, path)
