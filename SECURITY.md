# Security and data safety

This plugin runs as the desktop user. It reads the configured local folder and rclone inventories, runs rclone against the configured remote, and can create, modify and delete files on both sides during sync. On Linux x86-64 it executes the bundled [rclone helper](runtime/README.md) as the current user. Scheduled sync optionally uses systemd user services without sudo. ProtonSync manages the selected rclone login locally. This repository contains no account configuration or runtime state.

Report vulnerabilities through GitHub private vulnerability reporting if enabled. Do not post passwords, rclone config, access tokens or unsanitized logs in public issues. For non-sensitive bugs, use the issue template.

There is no telemetry. The web action opens `https://drive.proton.me` in the default browser. Marketplace review, when obtained, does not replace independent review or backups. Only the current release candidate is maintained; live Proton backend behavior remains subject to rclone's documented limitations.

## Sign-in

The GTK window receives credentials locally. It passes passwords to `rclone obscure -` through standard input and verifies access with a temporary private rclone configuration. The one-time code is removed before saving. If rclone already has an authenticator key, it generates the code locally. ProtonSync preserves that key on reconnect. rclone stores reversible password obscuration and session tokens. Protect your rclone config as you would your password. The desktop bar receives only status information.

The window updates the selected Proton Drive section after a successful login. It refuses a different username for an existing remote. For encrypted or linked configuration files, use rclone directly. Avoid editing your configuration during sign-in. Connecting does not initialize a sync or start the timer. Existing scheduled syncs can use the new session.
