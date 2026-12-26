# ProtonSync troubleshooting

| Symptom | Next step |
| --- | --- |
| Initial sync required | Choose **Review first download…** from the cloud menu. Scheduling is optional. |
| Cannot read sync status | Validate the config JSON and run `python3 status.py` from the plugin folder for the error. |
| Last sync failed | Inspect `journalctl --user -u proton-drive-sync.service -n 60` and the state directory's `progress.jsonl`. |
| Authentication failure | Click the button to sign in again. Use a fresh authenticator code and check **More options** if you use a separate mailbox password. |
| Account access unavailable | Check connectivity and retry **Check account access**. A timeout or network error does not establish that you are signed out. |
| Automatic account checks disabled | Set `"check_login": true` in the plugin config, or use **Check account access** manually. |
| Counts unavailable | Inventories may not be complete yet, or the local folder is unavailable. Do not force a resync. |
| Changes on both sides | Inspect conflict copies. The runner uses `--conflict-resolve none --conflict-loser num` rather than choosing a winner. |
| Sync pair changed | Restore the original config. A new pair needs a new state directory and empty local folder. |
| Legacy state detected | Follow the migration procedure in SETUP.md. |

Pause scheduled checks with `systemctl --user stop proton-drive-sync.timer`. If an active run must also stop, use `systemctl --user stop proton-drive-sync.service`; systemd terminates the process group and allows up to 120 seconds before forcing termination. Inspect logs before restarting. rclone's `--recover` and `--resilient` handle some interruptions; they do not make every failure recoverable.

Never automatically use `--resync` to fix a failed established sync. Read [rclone bisync recovery](https://rclone.org/bisync/) and preserve both sides and their inventories first. A sync is not a backup: deletion propagation, backend limitations and undetected same-size local edits can affect results. The widget's local pending estimates use size/mtime shortcuts; the actual sync uses rclone checksums.

The status JSON includes a `diagnostics` field with detailed transfer activity. The hover intentionally stays concise. A cloud inventory can be stale between checks; the account check verifies access only and does not refresh the sync inventory.
