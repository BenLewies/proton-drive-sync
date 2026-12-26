#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")"
export GOOS=linux GOARCH=amd64 GOAMD64=v1 CGO_ENABLED=0 GOTOOLCHAIN=local
[[ $(go env GOVERSION) == go1.27.5 ]] || { echo "Go 1.27.5 required" >&2; exit 1; }
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
go build -mod=readonly -trimpath -buildvcs=false -ldflags='-s -w -buildid=' -o "$out/rclone" .
cmp "$out/rclone" ../rclone
python3 notices.py > "$out/NOTICES.txt"
cmp "$out/NOTICES.txt" ../NOTICES.txt
(cd .. && sha256sum -c SHA256SUMS)
