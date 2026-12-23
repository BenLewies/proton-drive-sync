"""Exercise the widget's actual QML expressions without starting a desktop."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
QML = (ROOT / 'ProtonWidget.qml').read_text()


class WidgetTests(unittest.TestCase):
    def test_text_sinks(self):
        self.assertEqual(QML.count('                Text {') + QML.count('\n            Text {'),
                         QML.count('textFormat: Text.PlainText'))
        tooltip = QML.split('tooltipText:', 1)[1].split('//', 1)[0]
        self.assertIn('root.summary', tooltip)
        self.assertNotIn('status.detail', tooltip)
        self.assertIn('safeDetail(status.detail)', QML)
        self.assertEqual(QML.count('["notify-send"'), 2)
        self.assertEqual(len(re.findall(r'\["notify-send", "ProtonSync",\s*strings\.t\(', QML)), 2)

    @unittest.skipUnless(shutil.which('node'), 'JavaScript expression tests need Node.js')
    def test_status_symbols_and_markup(self):
        indicator = QML.split('string indicator: ', 1)[1].split('readonly property', 1)[0]
        sanitizer = QML.split('function safeDetail(value: string): string {', 1)[1].split('}', 1)[0]
        cases = [
            ({}, 'ready', 'idle'),
            ({'running': True, 'busy': True}, 'ready', 'syncing'),
            ({'busy': True}, 'ready', 'pending'),
            ({'synced': True}, 'ready', 'synced'),
            ({'synced': True}, 'unavailable', 'idle'),
            ({'synced': True}, 'login_required', 'error'),
            ({'error': True, 'running': True}, 'ready', 'error'),
        ]
        script = f'''
            const indicator = (status, account) => ({indicator});
            function safeDetail(value) {{ {sanitizer} }}
            for (const [status, state, expected] of {json.dumps(cases)}) {{
                if (indicator(status, {{state}}) !== expected) throw Error(expected);
            }}
            const detail = safeDetail('<img src="https://example.invalid/">'.repeat(100));
            if (/[<>]/.test(detail) || detail.length !== 600) throw Error('unsafe tooltip');
        '''
        subprocess.run(['node', '-e', script], check=True)
        for _, _, state in cases:
            self.assertTrue((ROOT / 'assets' / f'bar-{state}.svg').is_file())
