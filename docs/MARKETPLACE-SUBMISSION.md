### Repository URL

https://github.com/BenLewies/proton-drive-sync

### Category

Productivity

### Tags

bar, quickshell, system

### Suggest a missing tag

_No response_

### Maintainer notes

Please list ProtonSync 1.6.0 with standard installation on Linux x86-64. The repository includes a static rclone 1.76.1 helper, pinned Go modules, notices and a byte-for-byte rebuild check in runtime/build/verify.sh. No separate package, build, installer or service is required for on-demand sync on this platform. Other architectures require /usr/bin/rclone. Users sign in, review both folders and confirm each run. Deletions propagate both ways.

The sign-in window verifies access through rclone before saving the login and preserves existing automatic two-factor authentication. The widget checks access on startup and every five minutes unless `check_login` is false. The service installer runs as the user and requires `--replace` to replace program files. Scheduled sync is optional.

Optional AI troubleshooting runs only when selected and may share log excerpts with the configured provider. No telemetry. The preview uses original artwork and example data.

### Submission checklist

- [ ] The repository is public and contains installation and removal instructions.
- [ ] I have documented the plugin license and any external dependencies.
- [ ] I confirm that I own or have permission to submit this plugin and its preview assets.
- [ ] The plugin does not overwrite user configuration without explicit consent.
- [ ] I understand that approval is for listing and is not a security review.
