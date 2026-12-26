# Contributing

Use Python 3.11+ and keep runtime dependencies in the standard library. Run:

```bash
python3 -m unittest discover -s tests -v
bash -n install-services.sh
bash -n uninstall-services.sh
python3 tests/validate_package.py
omarchy plugin validate .
# Go 1.27.5 is required only for the independent rebuild
runtime/build/verify.sh
```

Tests run in temporary directories. On Linux x86-64 the bundled helper runs without system rclone. An integration test synchronizes temporary local backends; it never contacts Proton. Test the real Proton backend separately against disposable data before release. Do not include credentials, private logs, user inventories or real screenshots containing filenames in commits or issues.

Keep `bjl.proton-drive` stable. All config and state changes need migration guidance. New synchronization behavior must fail safely if initialization is missing or interrupted. Avoid automatic resync, forced deletion limits, or changing a remote while reusing its inventory.

Contributions are provided under the repository's MIT license. Preserve existing copyright and attribution.

Run tests from a Git checkout. Node.js enables the widget expression tests. On Omarchy, the native installation test uses a disposable home directory and records shell IPC. For Qt linting, map Quickshell's virtual `qs` import to the installed shell in a temporary directory.

```bash
imports=$(mktemp -d)
ln -s "$OMARCHY_PATH/shell" "$imports/qs"
/usr/lib/qt6/bin/qmllint -I "$imports" ProtonWidget.qml
```
