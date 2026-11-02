# Security and data safety

This plugin runs as the desktop user. It reads the configured local folder and rclone inventories, runs rclone against the configured remote, and can create, modify and delete files on both sides during sync. It uses systemd user services without sudo. Credentials remain under rclone's control; this repository contains no account configuration or runtime state.

Report vulnerabilities through GitHub private vulnerability reporting if enabled. Do not post passwords, rclone config, access tokens or unsanitized logs in public issues. For non-sensitive bugs, use the issue template.

There is no telemetry. The web action opens `https://drive.proton.me` in the default browser. Marketplace review, when obtained, does not replace independent review or backups. Only the current release candidate is maintained; live Proton backend behavior remains subject to rclone's documented limitations.
