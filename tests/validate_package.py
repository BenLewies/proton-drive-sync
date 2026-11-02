"""Portable package checks; Omarchy's own validator remains the authority."""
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
print('Manifest, license and assets OK')
