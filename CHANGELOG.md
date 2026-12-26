# Changelog

## 1.6.0

- Bundle a reproducible Linux x86-64 rclone 1.76.1 helper for account access, on-demand sync and optional scheduled runs. No separate rclone installation is needed on this platform.
- Existing scheduled users should refresh the service copy after updating the plugin. See the README before replacing it.

## 1.5.0

- Review the selected folders and confirm an initial download or two-way sync from the bar. Scheduling is optional. rclone is still required.

## 1.4.1

- Reconnect with automatic two-factor authentication and keep saved mailbox settings.
- Allow a one-time code under More options without replacing the saved authenticator.

## 1.4.0 — release candidate

- Sign in from the bar with a desktop form and inline feedback.
- Verify the login before saving, preserve existing folder settings and refresh account status on success.
- Keep advanced rclone options available for custom configurations.

## 1.3.0 — release candidate

- Rename the widget to ProtonSync while keeping the existing plugin ID, service names and settings.
- Distinguish pending, syncing, ready, waiting and error states with different button symbols.
- Show sync and account details in the menu and open the setup guide on first use.
- Preserve existing directory permissions during service installation.

## 1.2.0

- Check account access on widget startup and every five minutes, with a manual check and an option to disable automatic checks.
- Open guided interactive rclone account setup from the widget when sign-in is needed; signing in does not start file synchronization.
- Distinguish authentication failures from unavailable connections and avoid exposing raw account-check diagnostics.
- Document the standard Omarchy plugin installation directory and verify native installation with isolated desktop IPC.

## 1.1.1

- Icon-only bar in both orientations; state details stay in the tooltip.
- Context menu includes panel padding and borders and fits its action labels.
- Error-only “Debug and explain with AI” action launches the default Omarchy agent.

## 1.1.0 — release candidate

First distributable repository, based on Ben Lewies's installed 1.0.0 widget and services.

- Portable folder/remote configuration shared by status and sync.
- Pair-bound initialization, exclusive locking, explicit failure handling and recovery guidance.
- Service installer with explicit replacement backups; removal preserves data.
- Original app and bar icons, status colors and marketplace preview artwork.
- Five-second status polling, compact vertical bar, setup and troubleshooting guides.
- MIT license, copyright Ben Lewies, automated tests and CI.

## 1.0.0 — local installation

Machine-local Proton Drive status widget and scheduled rclone bisync workflow.
