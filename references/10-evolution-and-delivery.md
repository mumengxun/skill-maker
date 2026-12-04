# Versions and delivery

Before an upgrade, record the entry point, how it is invoked, the version and the original samples. Explain any compatibility change in the delivery note, and mark which material belongs to the earlier version. Add every input that this round fixed to the regression set.

The target path is whatever the user named, or the import point of the client concerned. The distributed directory name must match `name`. The Doubao target includes a display panel; a portable target keeps the standard entry. Only touch anything remote when the installation request covers account sync and the user accepts sending the material. After delivering a ZIP, unpack it again and run the real checks in the new directory, so that no missing file or dependency travels unnoticed.

Keep rollback as an independent copy of the old version. Confirm validation passes before moving the new version into place; if the move fails, restore the original name. If an upgrade changes scope, data recipient or permissions, confirm before performing the new action.

A delivery summary gives the version and entry point, one prompt that can be tried immediately, the run results that can be re-checked, and any host observation still outstanding.

## Export formats

Keep release archives outside the package, or in `releases/`, `release/` or `dist/` at the repository root. The packager skips those directories, Git-managed files, and any same-named skill ZIP already exported at the repository root. A ZIP that is a business input or template may live in `assets/`.

`python scripts/package_skill.py SKILL NEW.zip --profile standard` exports the public format, suitable for cross-platform validation. A Doubao personal skill uses `--profile doubao` to produce a separate client package, which mirrors the top-level `display_name` and marks itself in `metadata.format`. The display name may be English or Chinese, for example Skill Maker. Give the export a new ZIP path, then check the actual display and invocation against the delivery target.
