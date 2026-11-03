<div align="center">
  <img src="assets/icon.png" width="112" alt="Proton Drive Sync icon">
  <h1>Proton Drive Sync</h1>
  <p><strong>Your drive. Always in view.</strong></p>
  <p>Two-way Proton Drive folder sync with clear, live status in your Omarchy bar.</p>
  <p><a href="LICENSE">MIT license</a> · <a href="docs/SETUP.md">Setup guide</a> · <a href="docs/TROUBLESHOOTING.md">Troubleshooting</a> · <a href="CHANGELOG.md">What's new</a></p>
</div>

![Illustrated Omarchy bar with the Proton Drive Sync widget; example data](preview.png)

## Know where your files stand

- **At-a-glance status.** A compact cloud icon uses color for state; hover for status, counts and timestamps.
- **Two-way synchronization.** Local edits and cloud changes are reconciled by rclone bisync.
- **Useful detail without the clutter.** Hover for a concise summary. Read transfer detail, estimated pending changes, inventory age and diagnostics with `python3 status.py`.
- **Quiet background operation.** A systemd user timer checks five minutes after the previous run finishes; overlapping runs are locked out.
- **One click to your files.** Left-click opens the local folder; right-click opens the folder or Proton Drive on the web.
- **Designed for Omarchy.** Horizontal and vertical bars both use the compact icon without text. Original SVG artwork scales cleanly.

This is an independent community integration, not an official Proton application and not affiliated with Proton AG. rclone supplies the Proton Drive backend; this project supplies scheduling and desktop visibility. Sync propagates deletions in both directions. Keep independent backups.

## Requirements

Omarchy 4.x with Quickshell, Python 3.11+, rclone with Proton Drive and bisync support, systemd user services, Bash, and `xdg-open`. Development validation uses `jq` through `omarchy plugin validate`. The packaged workflow was checked against Omarchy 4.0.4 and rclone 1.75.1; other versions need testing. No third-party Python packages are required.

## Install

The repository is currently private: Git must be authenticated as an authorized collaborator. Public marketplace installation becomes available after a public release and marketplace approval.

```bash
omarchy plugin add https://github.com/BenLewies/proton-drive-sync --enable
cd ~/.config/omarchy/plugins/bjl.proton-drive
./install-services.sh
```

Service installation does not start syncing. Follow the [setup guide](docs/SETUP.md) to authenticate with `rclone config`, select your folder, initialize from the cloud, then enable the timer. If the installer detects existing program files, it stops; migration and `--replace` are documented there.

## Everyday use

| Bar state | Meaning |
| --- | --- |
| Mint icon | No pending changes at the last successful check |
| Violet icon | A scan or transfer is running |
| Violet icon (pending) | Estimated changes waiting; hover for detail |
| Red icon | The latest sync or conflict needs attention |

The widget reads local state every five seconds. Remote changes are discovered during scheduled syncs, not continuously. Pending counts are estimates, and “up to date” refers to the last check. Larger folders can take longer to scan. There is no telemetry or analytics.

```bash
systemctl --user start proton-drive-sync.service   # Check now
systemctl --user stop proton-drive-sync.timer      # Pause future checks
systemctl --user start proton-drive-sync.timer     # Resume checks
```

Stopping the timer does not stop an active sync. See [troubleshooting](docs/TROUBLESHOOTING.md) before interrupting one.

When an error is present, right-click → **Debug and explain with AI** opens your default Omarchy coding agent. The prompt requests read-only investigation and a plain-language explanation before proposing changes. The agent may inspect relevant local logs through its configured AI provider; this action does not run until clicked. Configure an installed default agent in Omarchy settings first. Launcher failures produce a desktop notification (`notify-send`).

## Update and remove

```bash
omarchy plugin update bjl.proton-drive
cd ~/.config/omarchy/plugins/bjl.proton-drive
./install-services.sh --replace
systemctl --user enable --now proton-drive-sync.timer
```

`--replace` stops both units and saves the previous program files before updating. Configuration and sync state are retained. When migrating from the old machine-local scripts, complete the migration procedure before starting the timer.

To remove services **before** removing the plugin:

```bash
cd ~/.config/omarchy/plugins/bjl.proton-drive
./uninstall-services.sh
omarchy plugin remove bjl.proton-drive
```

Your synchronized folder, rclone credentials, configuration, logs and recovery state are kept. Removing only the widget does not remove the independently installed services.

## Contribute

Run `python3 -m unittest discover -s tests -v` and `omarchy plugin validate .`. The optional real-rclone integration test uses temporary local folders, never a Proton account. See [CONTRIBUTING.md](CONTRIBUTING.md). Publishing materials live in [docs/PUBLISHING.md](docs/PUBLISHING.md).

## License and credits

Copyright © 2026 **Ben Lewies**. Code and original icon/preview artwork are distributed under the [MIT License](LICENSE). Proton, Proton Drive, Omarchy, Quickshell and rclone names belong to their respective owners; dependency licenses and trademarks are not relicensed by this repository.
