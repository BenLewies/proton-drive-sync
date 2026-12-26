# SPDX-License-Identifier: MIT
"""Use the checked-in helper on Linux x86-64, never a PATH lookup."""
import os
from pathlib import Path
import platform

BUNDLED = platform.system() == 'Linux' and platform.machine() == 'x86_64'
RCLONE = str(Path(__file__).resolve().parent / 'runtime/rclone') if BUNDLED else '/usr/bin/rclone'


def available():
    return Path(RCLONE).is_file() and os.access(RCLONE, os.X_OK)
