# ProtonSync marketplace submission

**Title** `[Plugin]: ProtonSync`

**Body** [Submission draft](MARKETPLACE-SUBMISSION.md)

**Repository** https://github.com/BenLewies/proton-drive-sync

Keep the permanent ID `bjl.proton-drive`. The display name changed in 1.3.0. The Git URL, config paths and systemd unit names remain compatible.

## Before publishing

1. Run the [contributor checks](../CONTRIBUTING.md). Test a disposable Proton Drive subfolder with a new local folder. Check initial download, both transfer directions, deletion, conflict, interruption and expired credentials. The automated rclone test uses local folders.
2. Check horizontal and vertical bars, a transparent theme, first-run help and menu actions. The root preview is an illustration with example data. Its editable source is in `assets/preview.svg`.
3. Review the release diff and repository history for anything private before making it public. Publish the reviewed commit to the default branch only with owner approval. Verify anonymous access to the repository root and check the [registry](https://github.com/omacom/omarchy-plugin-marketplace/blob/main/registry.json) again for ID collisions.
4. Have the owner confirm all five statements in the draft, including rights to the artwork. Check all five boxes only once confirmed. Review the exact title and completed body with the owner and obtain explicit approval before filing. Preserve the six headings and their order.
5. Follow the [submission guide](https://github.com/omacom/omarchy-plugin-marketplace/blob/main/SUBMISSION.md). Disclose the required rclone dependency and optional timer. Ask the maintainer to assess installation eligibility before requesting standard installation. The package instructions, installer and service controls require maintainer review. Keep the submitted commit unchanged during review.

If validation fails, correct and edit the existing issue. Approval applies to a specific commit. Use the [verification form](https://github.com/omacom/omarchy-plugin-marketplace/issues/new?template=verify-plugin.yml) for a future update. Listing does not constitute a security audit.

[Marketplace publishing guide](https://plugins.omarchy.org/publish.html)
