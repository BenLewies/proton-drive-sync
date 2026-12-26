### Repository URL

https://github.com/BenLewies/proton-drive-sync

### Category

Productivity

### Tags

bar, quickshell, system

### Suggest a missing tag

_No response_

### Maintainer notes

ProtonSync 1.4.1 is an independent MIT-licensed bar widget for two-way Proton Drive sync. Please apply `manual-setup`. Users connect through a GTK 4 sign-in window, choose folders, initialize an empty local folder and enable a systemd user timer. Sync propagates deletions both ways.

The sign-in window verifies access through rclone before saving the login and preserves existing automatic two-factor authentication. The widget checks access on startup and every five minutes unless `check_login` is false. The service installer runs as the user and requires `--replace` to replace program files. Installing missing system packages may require administrator access.

Optional AI troubleshooting runs only when selected and may share log excerpts with the configured provider. No telemetry. The preview uses original artwork and example data.

### Submission checklist

- [ ] The repository is public and contains installation and removal instructions.
- [ ] I have documented the plugin license and any external dependencies.
- [ ] I confirm that I own or have permission to submit this plugin and its preview assets.
- [ ] The plugin does not overwrite user configuration without explicit consent.
- [ ] I understand that approval is for listing and is not a security review.
