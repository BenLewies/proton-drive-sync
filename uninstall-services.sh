#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Ben Lewies
set -euo pipefail
systemctl --user disable --now proton-drive-sync.timer
systemctl --user stop proton-drive-sync.service
units="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
rm -f -- "$units/proton-drive-sync.service" "$units/proton-drive-sync.timer" "$HOME/.local/bin/proton-drive-sync"
rm -f -- "$HOME/.local/lib/proton-drive-sync/config.py" "$HOME/.local/lib/proton-drive-sync/sync.py"
lib="$HOME/.local/lib/proton-drive-sync"
rm -f -- "$lib/backend.py" "$lib/runtime/rclone" "$lib/runtime/NOTICES.txt"
systemctl --user daemon-reload
printf '%s\n' 'Services removed. Your local files, credentials, configuration, logs and recovery state are retained.'
