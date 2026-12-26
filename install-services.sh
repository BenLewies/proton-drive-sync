#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Ben Lewies
set -euo pipefail
umask 077
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
[[ $# == 0 || ( $# == 1 && $1 == --replace ) ]] || { echo 'Usage: ./install-services.sh [--replace]' >&2; exit 2; }
for cmd in python3 systemctl; do command -v "$cmd" >/dev/null || { echo "Missing dependency: $cmd" >&2; exit 1; }; done
python3 -B -c 'import sys; sys.path.insert(0, sys.argv[1]); import backend; sys.exit(0 if backend.available() else "Missing sync runtime")' "$root"
lib="$HOME/.local/lib/proton-drive-sync"
bin="$HOME/.local/bin/proton-drive-sync"
units="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
config="${XDG_CONFIG_HOME:-$HOME/.config}/proton-drive-sync"
paths=("$lib" "$bin" "$units/proton-drive-sync.service" "$units/proton-drive-sync.timer")
for path in "${paths[@]}"; do
  if [[ -e $path && ${1:-} != --replace ]]; then
    echo "Existing installation: $path. Review docs/SETUP.md; --replace backs up program files." >&2; exit 1
  fi
done
if [[ ${1:-} == --replace ]]; then
  systemctl --user stop proton-drive-sync.timer proton-drive-sync.service
  backup="${XDG_STATE_HOME:-$HOME/.local/state}/proton-drive-sync/install-backups/$(date +%Y%m%d-%H%M%S)-$$"
  mkdir -p "$backup"
  labels=(library launcher service timer)
  for i in "${!paths[@]}"; do
    path=${paths[$i]}
    if [[ -e $path ]]; then
      mkdir -p "$backup/${labels[$i]}"
      cp -a -- "$path" "$backup/${labels[$i]}/"
    fi
  done
fi
mkdir -p -- "$lib" "$(dirname -- "$bin")" "$units" "$config"
mkdir -p -- "$lib/runtime"
install -m 755 "$root/runtime/rclone" "$lib/runtime/"
install -m 644 "$root/runtime/NOTICES.txt" "$lib/runtime/"
install -m 644 "$root/backend.py" "$root/config.py" "$root/sync.py" "$lib/"
cat > "$bin" <<'WRAPPER'
#!/usr/bin/env bash
exec python3 "$HOME/.local/lib/proton-drive-sync/sync.py" "$@"
WRAPPER
chmod 755 "$bin"
install -m 644 "$root/systemd/"* "$units/"
if [[ ! -e $config/config.json ]]; then
  install -m 600 "$root/config.example.json" "$config/config.json"
fi
systemctl --user daemon-reload
printf '%s\n' 'Services installed, timer not started. Follow docs/SETUP.md to configure rclone, initialize, and enable the timer.'
