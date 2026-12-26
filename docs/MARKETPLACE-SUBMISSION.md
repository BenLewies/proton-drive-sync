### Repository URL

https://github.com/BenLewies/proton-drive-sync

### Category

Productivity

### Tags

bar, quickshell, system

### Suggest a missing tag

_No response_

### Maintainer notes

ProtonSync is an independent MIT-licensed Omarchy bar widget by Ben Lewies. Please apply `manual-setup`. The repository includes the widget, Python helpers, artwork and optional user service installer. The optional package command in the README requires administrator privileges. The service installer runs as the user and writes a launcher, library, configuration if absent and two systemd user units. Replacing program files requires --replace. The GTK 4 sign-in window uses python-gobject and verifies credentials through rclone before writing the verified session to the user’s rclone configuration. Users sign in, choose a folder pair, initialize with an empty local folder and enable the timer explicitly. rclone bisync propagates edits and deletions in both directions.

The widget reads local inventory and state. It checks remote access via rclone on startup and every five minutes unless check_login is false. Optional AI troubleshooting sends a diagnostic request to the configured agent only when selected. The agent may inspect local logs. No telemetry. The preview is an original illustration with example data.

### Submission checklist

- [ ] The repository is public and contains installation and removal instructions.
- [ ] I have documented the plugin license and any external dependencies.
- [ ] I confirm that I own or have permission to submit this plugin and its preview assets.
- [ ] The plugin does not overwrite user configuration without explicit consent.
- [ ] I understand that approval is for listing and is not a security review.
