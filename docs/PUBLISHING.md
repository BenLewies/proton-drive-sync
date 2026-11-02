# Omaplug / Omarchy marketplace release preparation

Repository: https://github.com/BenLewies/proton-drive-sync  
Plugin ID: `bjl.proton-drive` (retained for existing installations)  
Name: **Proton Drive Sync**  
Category: **Productivity**  
Tags: **bar, quickshell, system**  
Pitch: **Your drive. Always in view. Two-way Proton Drive folder sync with clear status in your Omarchy bar.**

The repository is private by design. Omaplug is the plugin manager; public discovery comes through the Omarchy marketplace. This preparation does not create a listing or claim verified status.

## Release gate

1. Verify the folder/remote configuration on a disposable Proton account or test subtree. Exercise initial download, both transfer directions, deletion, conflict, interruption and authentication expiry. Automated tests do not exercise the live Proton backend.
2. Check the widget in the actual Omarchy shell at horizontal and vertical layouts. The supplied `preview.png` is a labeled illustration, not a live screenshot. Replace it with a sanitized real screenshot if desired.
3. Run Python tests and `omarchy plugin validate .`. Review changes, capabilities and third-party dependencies.
4. When ready, explicitly choose to make the repository public. Private GitHub hosting cannot satisfy the marketplace listing requirement.
5. Search the catalog to confirm the plugin ID remains available. Review the prepared submission body and check every statement only when true.
6. Tag the reviewed commit as `v1.1.0`, create release notes from CHANGELOG.md, and submit the exact public repository through the marketplace process. Request `manual-setup` handling because rclone authentication and initial synchronization are explicit steps.
7. Wait for automated validation/security checks and maintainer approval. Never describe the plugin as marketplace verified before that process completes.

## Assets

- `assets/icon.svg` / `assets/icon.png`: original scalable emblem and 512 px export.
- `assets/bar-symbolic.svg`: monochrome 24 px cloud + opposing arrows.
- `assets/bar-{idle,syncing,synced,error}.svg`: status colors used by the widget.
- `preview.png` / `assets/preview.svg`: 1600×1000 marketplace/README artwork and editable source.

Suggested GitHub topics: `omarchy`, `proton-drive`, `rclone`, `bisync`, `quickshell`, `linux`, `systemd`, `file-sync`.

## Submission draft

Title: `[Plugin]: Proton Drive Sync`  
Body: [MARKETPLACE-SUBMISSION.md](MARKETPLACE-SUBMISSION.md)

Current upstream requirements: [publishing guide](https://plugins.omarchy.org/publish.html), [submission guide](https://github.com/omacom/omarchy-plugin-marketplace/blob/main/SUBMISSION.md). Review these again at publication time because marketplace policy can change.
