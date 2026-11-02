# Contributing

Use Python 3.11+ and keep runtime dependencies in the standard library. Run:

```bash
python3 -m unittest discover -s tests -v
bash -n install-services.sh uninstall-services.sh
omarchy plugin validate .
```

Tests run in temporary directories. When rclone is available, an integration test synchronizes temporary local backends; it never contacts Proton. Test the real Proton backend separately against disposable data before release. Do not include credentials, private logs, user inventories or real screenshots containing filenames in commits or issues.

Keep `bjl.proton-drive` stable. All config and state changes need migration guidance. New synchronization behavior must fail safely if initialization is missing or interrupted. Avoid automatic resync, forced deletion limits, or changing a remote while reusing its inventory.

Contributions are provided under the repository's MIT license. Preserve existing copyright and attribution.
