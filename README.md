<div align="center">
  <img src="assets/icon.svg" width="88" alt="ProtonSync cloud button">
  <h1>ProtonSync</h1>
  <p>Sync a local folder with Proton Drive. See what’s waiting, what’s moving and when your files last synced, right from the Omarchy bar.</p>
  <p><a href="#install">Install</a> · <a href="docs/SETUP.md">Setup guide</a> · <a href="docs/TROUBLESHOOTING.md">Troubleshooting</a> · <a href="CHANGELOG.md">What’s new</a></p>
</div>

![ProtonSync button and illustrated menu during a sync](preview.png)

> **Before you sync**
>
> Changes and deletions travel both ways. Keep a separate backup and start with an empty local folder. For a first trial, use a small test folder on Proton Drive. Review [rclone’s Proton Drive limitations](https://rclone.org/protondrive/) before trusting important files to it.

## Install

On **Linux x86-64**, one command installs the widget and its [bundled sync runtime](runtime/README.md). No separate rclone installation, build or service is required. The plugin uses Omarchy’s plugin CLI, Quickshell, Git, Bash and Python 3.11+ (tested on Omarchy 4.6.1). On other architectures, supply a compatible `/usr/bin/rclone` with Proton Drive and bisync support.

GTK 4 and python-gobject provide the sign-in window. Without them, sign-in uses the terminal. The widget uses xdg-open for links and notify-send for launch errors. Only scheduled sync uses systemd user services.

**1. Add the widget.** Already installed? See [Update](#update).

```bash
omarchy plugin add https://github.com/BenLewies/proton-drive-sync --enable
```

The button can check account access immediately. File sync starts only after you set it up.

**2. Sign in.** Click the cloud button and enter your Proton email and password. Enter a six-digit code if needed. Saved rclone authenticators work automatically. Choose **Sign in**. When you see **Proton Drive connected**, continue below.

New to Proton Drive? [Open it in your browser](https://drive.proton.me) once first. To renew a session, right-click the cloud and select **Reconnect Proton Drive…**. [More sign-in options](docs/SETUP.md#1-sign-in)

**3. Sync on demand.** Right-click the cloud and choose **Review first download…**.
The terminal shows both paths. The default downloads **all of** `proton:` to
`~/ProtonDrive`. Press Enter to cancel or type `YES` to proceed. For a smaller
folder, [configure the pair](docs/SETUP.md#2-choose-the-sync-pair) first.
After the download, use **Sync now…** to review and confirm each two-way run.
No service installation is needed for this mode. Keep the terminal open until the run ends.

### Optional scheduled sync

**Install the user service and choose folders.**

```bash
cd ~/.config/omarchy/plugins/bjl.proton-drive
./install-services.sh
```

Open `~/.config/proton-drive-sync/config.json` before continuing. The default pairs **all of** `proton:` with `~/ProtonDrive`. To try one existing cloud folder, change `remote` to a path such as `proton:SyncTest`. Use an empty or new local folder. [See the full configuration and migration guide](docs/SETUP.md).

**Download the first copy if you have not already initialized this pair.** Leave both folders unchanged until the command finishes.

```bash
~/.local/bin/proton-drive-sync --initialize
```

Check the downloaded files. If initialization failed, [follow the recovery steps](docs/SETUP.md#3-initialize-deliberately) before continuing. After a successful download, enable scheduled sync.

```bash
systemctl --user enable --now proton-drive-sync.timer
systemctl --user list-timers proton-drive-sync.timer
```

## Using the button

**Hover** for status and estimated changes. **Click** to sign in when prompted, open setup before initialization or open your synced folder. **Right-click** for the menu, including the online drive and account controls. **Esc** closes it.

| Button | What it means |
| --- | --- |
| <img src="assets/bar-idle.svg" width="28" alt="Three dots"> | Waiting for setup, a scan or account verification. Hover for the next step. |
| <img src="assets/bar-syncing.svg" width="28" alt="Two arrows"> | A scan or transfer is running. |
| <img src="assets/bar-pending.svg" width="28" alt="Clock hands"> | Changes are waiting for the next sync. |
| <img src="assets/bar-synced.svg" width="28" alt="Check mark"> | The last successful check found no pending changes. |
| <img src="assets/bar-error.svg" width="28" alt="Exclamation mark"> | A sync, conflict, sign-in or configuration issue needs attention. [Troubleshoot](docs/TROUBLESHOOTING.md). |

The widget reads local status every five seconds while the bar is uncovered. Cloud changes appear during sync runs. For scheduled installations, the timer normally waits five minutes after each run finishes. Pausing the timer leaves any active run alone.

```bash
systemctl --user start proton-drive-sync.service  # Sync now
systemctl --user stop proton-drive-sync.timer     # Pause scheduled runs
systemctl --user start proton-drive-sync.timer    # Resume
```

For detailed transfer activity, run `python3 ~/.config/omarchy/plugins/bjl.proton-drive/status.py`. The output can include private filenames.

## Privacy and network access

- Like other Omarchy plugins, ProtonSync runs unsandboxed as your user. The local sign-in window verifies your account through rclone and saves the verified login in your rclone configuration. [How credentials are handled](SECURITY.md). There is no telemetry.
- On startup and every five minutes, the widget asks rclone to list the configured remote to verify access. It discards the listing and times out after 25 seconds. Set `"check_login": false` in the config to stop automatic account checks. Manual checks and scheduled file sync remain independent.
- **Debug and explain with AI…** appears on sync errors. Selecting it launches your configured Omarchy coding agent with a request for read-only diagnosis. Your AI provider may receive local log excerpts and paths. The agent is optional. [Manual troubleshooting](docs/TROUBLESHOOTING.md) works without it.

## Update

For an older standalone runner, read [Migration](docs/SETUP.md#migrating-the-original-machine-local-version) first. For a widget-only install, use just the first command.

```bash
omarchy plugin update bjl.proton-drive
```

If you installed the optional service, refresh its separate copy of the runtime after updating the plugin. Wait for sync to finish. Replacement stops both units and backs up program files while preserving configuration and sync history.

```bash
cd ~/.config/omarchy/plugins/bjl.proton-drive
./install-services.sh --replace
```

If you previously had scheduled sync running, resume with `systemctl --user start proton-drive-sync.timer`.

## Removal

If you installed the service, wait for sync to finish and remove the service **before** the widget. Skip this block for widget-only installs.

```bash
~/.config/omarchy/plugins/bjl.proton-drive/uninstall-services.sh
```

Remove the widget from Omarchy.

```bash
omarchy plugin remove bjl.proton-drive
```

Local and cloud files, rclone credentials, configuration, logs and recovery state are retained. Removing the widget alone leaves any installed timer running.

## Credits

Independent community plugin by **Ben Lewies**. ProtonSync is unaffiliated with Proton AG. Proton and Proton Drive belong to their respective owners. Code and original artwork are [MIT licensed](LICENSE).

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Marketplace preparation](docs/PUBLISHING.md)
