# ProtonSync setup

## Install the bar plugin first

Use the standard Omarchy installation route:

```bash
omarchy plugin add https://github.com/BenLewies/proton-drive-sync --enable
cd ~/.config/omarchy/plugins/bjl.proton-drive
```

Omarchy chooses the directory from the root manifest's `bjl.proton-drive` ID. This installs and enables the widget; sign in to sync on demand. Scheduled services are optional. For an existing installation, use `omarchy plugin update bjl.proton-drive` instead of adding it again.

## 1. Sign in

Click the cloud button. Enter your Proton email and password, add a two-factor code if you use one, and choose **Sign in**. ProtonSync checks your login before saving it. You can close the window without starting a sync.

- **New to Proton Drive?** [Open Proton Drive](https://drive.proton.me) in your browser once to create your keys.
- **Automatic two-factor authentication?** ProtonSync uses your saved rclone authenticator. For a single login, you can enter a code under **More options** without replacing it.
- **Two passwords?** Open **More options** and enter your separate mailbox password.
- **Session expired?** Choose **Reconnect Proton Drive…** from the right-click menu. The account name stays fixed to protect your existing folder.
- **Custom rclone setup?** Use **More options → Manage accounts in rclone…** or on Linux x86-64 run `./runtime/rclone config` from the plugin directory. Use this for encrypted configuration files and linked files. Without GTK 4 or python-gobject the terminal opens instead. Choose the Proton Drive backend and the remote name `proton` unless you changed it in the config. Select **Check account access** when finished.

[Proton Drive backend information](https://rclone.org/protondrive/) · [Credential handling](../SECURITY.md)

## 2. Choose the sync pair

For on-demand sync, the default pair needs no configuration file. To customize it,
create the configuration directory and copy `config.example.json` to the location
below only if the file is absent. After editing, choose **Review first download…**
from the cloud menu. Subsequent runs use **Sync now…**. Both require typing
`YES` in a terminal. Skip steps 3 and 4 for this mode. For interrupted initial
downloads, follow the recovery instructions in step 3 with `python3 sync.py`
in place of the installed launcher.

For scheduled sync only, run `./install-services.sh` from the plugin directory. It installs a runner in `~/.local/bin`, Python files and a copy of the sync runtime in `~/.local/lib/proton-drive-sync`, and two systemd user units. It creates a private config file only if one is absent and never enables the timer automatically.

Edit `~/.config/proton-drive-sync/config.json` (or `$XDG_CONFIG_HOME/proton-drive-sync/config.json`):

```json
{
  "local_folder": "~/ProtonDrive",
  "remote": "proton:",
  "check_login": true
}
```

`check_login` enables the widget's read-only account check on startup and every five minutes. Set it to `false` to disable automatic checks. **Check account access** in the widget menu performs a manual check regardless. Successful account access does not mean the sync pair has been initialized. If access cannot be verified, check connectivity before changing credentials. Proton Drive must have been opened in a browser at least once so that its encryption keys exist.

Choose an empty, dedicated local folder. For a smaller cloud subtree use a remote such as `proton:Documents`. The runner records the exact pair; changing it after initialization is refused to prevent reusing the wrong bisync inventory. If XDG variables are customized, export the same values into both the desktop session and the systemd user manager before installing/running services. Defaults need no environment changes.

## 3. Initialize deliberately

```bash
~/.local/bin/proton-drive-sync --initialize
```

This checks cloud access and establishes an initial inventory, preferring cloud versions. The local folder must be empty. Initial synchronization can take a long time. If it fails partway through, fix the cause and use `--resume-initialize`; this explicitly repeats initialization with cloud preference and local recovery backups. Do not edit either side during initialization. Resume is allowed only after an initialization attempt has recorded the pair.

Only a successful rclone exit creates the initialized marker. Regular runs never silently reinitialize.

## 4. Enable background checks

```bash
systemctl --user enable --now proton-drive-sync.timer
systemctl --user list-timers proton-drive-sync.timer
```

Checks begin about two minutes after the user manager starts, or immediately if that point has passed and then five minutes after each run completes. systemd timer accuracy may add delay. User services normally run while your user manager is active; this installer does not enable lingering.

## Migrating the original machine-local version

Updating only the widget is supported with the original `~/ProtonDrive` → `proton:` pair and default state directory. The status reader can display that legacy state without changing it; background services can keep running. The following migration is needed only when replacing the old sync runner.

The old scripts used fixed home paths and an unbound `initialized` marker. The packaged runner refuses that legacy state. Your currently installed code is not changed by creating or cloning this repository.

For a clean migration, stop the old timer and service, preserve a backup of your local folder and the entire old state directory, then move those originals aside. Use an empty local folder and a fresh state directory for initialization. Keep the archived local files until you have checked that cloud and local contents agree; reconcile any unsynced changes explicitly. Do not delete inventory files and simply restart a two-way sync against existing data.

After preserving the old data, `./install-services.sh --replace` backs up the old executable and units and installs the new runner. Repeat steps 2–4. Migration deliberately requires review of local-only files; there is no unattended conversion of legacy sync state.

## Files and privacy

- `~/.config/proton-drive-sync/config.json`: folder, remote name and account check preference.
- `~/.local/state/proton-drive-sync/`: inventory, lock, last result, logs, pair binding and recovery backups (or `$XDG_STATE_HOME/proton-drive-sync`).
- rclone's own config: account credentials, managed by rclone.

Runtime files are created with a private umask. Logs and inventories contain filenames and paths; sanitize them before sharing. Each run replaces the progress log. Recovery backups are retained until you review and remove them.
