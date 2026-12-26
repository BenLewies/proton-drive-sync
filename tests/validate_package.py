"""Portable package checks; Omarchy's own validator remains the authority."""
import hashlib
import os
import json
from pathlib import Path
import xml.etree.ElementTree as ET
root = Path(__file__).resolve().parents[1]
m = json.loads((root / 'manifest.json').read_text())
assert m['schemaVersion'] == 1 and m['id'] == 'bjl.proton-drive'
assert m['author'] == 'Ben Lewies' and m['kinds'] == ['bar-widget']
for entry in m['entryPoints'].values():
    assert not Path(entry).is_absolute() and '..' not in Path(entry).parts
    assert (root / entry).is_file()
for path in (root / 'assets').glob('*.svg'):
    ET.parse(path)
assert 'Copyright (c) 2026 Ben Lewies' in (root / 'LICENSE').read_text()
assert (root / 'preview.png').read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
assert m['name'] == m['barWidget']['displayName'] == 'ProtonSync'
assert m['license'] == 'MIT'
assert len(list(root.glob('preview.*'))) == 1
assert not any(p.is_symlink() for p in root.rglob('*') if '.git' not in p.parts)
for name in ['README.md', 'auth.py', 'account.py', 'signin.py', 'status.py', 'sync.py', 'config.py',
             'config.example.json', 'docs/SETUP.md', 'i18n/en.json', 'assets/icon.png',
             'systemd/proton-drive-sync.service', 'systemd/proton-drive-sync.timer']:
    assert (root / name).is_file(), name
preview = root / 'preview.png'
assert preview.stat().st_size <= 50_000_000
data = preview.read_bytes()
assert 0 < int.from_bytes(data[16:20]) * int.from_bytes(data[20:24]) <= 40_000_000
button = (root / 'assets/bar-syncing.svg').read_text()
assert (root / 'assets/icon.svg').read_text() == button
assert button.split('</title>', 1)[1].split('</svg>', 1)[0].strip() in (root / 'assets/preview.svg').read_text()
assert (root / 'assets/preview.svg').read_text().count('xlink:href="#desktop-button"') == 2
print('Package, manifest, license and assets OK')

runtime = root / 'runtime'
assert os.access(runtime / 'rclone', os.X_OK)
records = dict(line.split()[::-1] for line in (runtime / 'SHA256SUMS').read_text().splitlines())
assert set(records) == {'rclone', 'NOTICES.txt'}
for filename, checksum in records.items():
    assert hashlib.sha256((runtime / filename).read_bytes()).hexdigest() == checksum, filename
print('Runtime hashes and executable mode OK')
