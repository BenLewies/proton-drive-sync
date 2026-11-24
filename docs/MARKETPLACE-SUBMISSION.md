### Repository URL

https://github.com/BenLewies/proton-drive-sync

### Category

Productivity

### Tags

bar, quickshell, system

### Suggest a missing tag

_No response_

### Maintainer notes

Independent Proton Drive integration by Ben Lewies, MIT licensed. Includes a Quickshell bar widget and separately installed systemd user service/timer backed by rclone bisync. Manual setup is required: rclone authentication, folder selection, initial synchronization and enabling the timer. Requests filesystem access for the selected sync folder and private state, and network access through rclone, including a read-only account access check on widget startup and every five minutes (disabled with `check_login: false`). Interactive account setup opens rclone in a terminal; the plugin does not collect credentials. Two-way sync propagates deletions. No telemetry. Preview is an original, labeled interface illustration. This draft is not ready to submit while the repository is private.

### Submission checklist

- [ ] The repository is public and contains installation and removal instructions.
- [ ] I have documented the plugin license and any external dependencies.
- [ ] I confirm that I own or have permission to submit this plugin and its preview assets.
- [ ] The plugin does not overwrite user configuration without explicit consent.
- [ ] I understand that approval is for listing and is not a security review.
