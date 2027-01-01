# About
A tool of tree command utilized vscode gui functions

# Usage
1. Access side bar section named "FILE TREE" in explorer view
2. Right-click at a folder needed to cmd `tree`
3. Done. Tree cmd result will be shown in right side editor.

## Requirements
- VS Code: version 1.104.3 or later

## Extension Settings
The extension currently exposes the following setting. You can change it in user or workspace `settings.json`.

### `tree.view-type`
Controls how the tree command result is rendered. Default: `TextEditor`.

| Value | Description |
|-------|-------------|
| `TextEditor` | Renders the output as Markdown text in a new untitled editor. You can edit or save it. |
| `WebViewPanel` | Renders the output in a lightweight read‑only webview panel beside the current editor. |

Example (`settings.json`):
```jsonc
{
  // default (can be omitted)
  "tree.view-type": "TextEditor"
}
```

Choose `WebViewPanel` when you do not want to add an extra editor tab. Choose `TextEditor` when you want to further edit / reformat or save the output as a file.

## Known Issues
T.B.D

## Automation
- `CI` workflow builds the extension on push / pull request.
- `Tree screenshot` runs the existing VS Code tests plus a real WebView preview capture in an isolated Linux virtual display for same-repository PRs by owners, members, and collaborators. Its temporary Actions artifact is only a one-day transfer between workflows. Once `publish-tree-screenshot.yml` exists on the default branch, the separate `Publish Tree screenshot` workflow checks the run and current PR head, then publishes an HTML report with the screenshot and exact head commit to the PR's **Artifacts** tab. Forks, bot-authored PRs, ambiguous associations, and outdated runs are skipped; no PR code is executed in the write-enabled publisher. GitHub's PR Artifacts feature is in public preview and must be enabled to view the tab.
- `Publish VSIX` either opens a version-bump PR (manual dispatch) or, for a published non-prerelease GitHub Release whose tag is exactly `release/v<package.json version>`, validates the tag, runs CI (including `vsce package`), attaches the VSIX to the release, and publishes it to the VS Code Marketplace after approval of the `marketplace-production` environment. Prereleases and other tags are skipped. See [Release](#release).
- Workflow actions are pinned to commit SHAs via `.github/workflows/actions.lock`, managed with `gh actions-lock` (verify with `gh actions-lock --verify`); never edit the lock by hand.
- `Dependabot automations` workflow auto-approves and enables auto-merge for safe Dependabot version updates.
- `Dependabot security fix` workflow (weekly + manual) checks open Dependabot alerts and opens a pull request with `npm audit fix --package-lock-only` updates when fixes are available.

## Release
1. In **Actions > Publish VSIX > Run workflow**, select `master` and choose `patch`, `minor`, or `major`. The workflow bumps `package.json` and `package-lock.json` from the higher of the repository version and the highest public Marketplace version of `akiega.tree`, and opens a version-bump PR (this needs the **Allow GitHub Actions to create and approve pull requests** setting; if no CI runs appear, close and reopen the PR). The run never publishes or tags.
2. Merge the PR once checks pass.
3. Create and publish a stable (non-prerelease, non-draft) GitHub Release with tag `release/v<version>` on the merge commit. The workflow rejects any other tag.
4. The release triggers `Publish VSIX`: it validates the tag, runs CI, attaches `extension.vsix` to the release, then waits for approval of the `marketplace-production` environment (required reviewer, admin bypass disabled) before publishing with `vsce publish --oidc`. No PAT is used; `id-token: write` is granted only to the publish job and `contents: write` only to the attach job.

The [Marketplace Trusted Publishing policy](https://code.visualstudio.com/api/working-with-extensions/publishing-extension#publish-with-github-actions-and-trusted-publishing) for publisher `akiega` must match repository owner `ega-org`, repository `vscode-extension-tree`, workflow `publish.yml`, and environment `marketplace-production` **before the next release**. Retire any old blank-environment policy. For a private repository, the first token exchange must occur within 48 hours after policy creation.

## Copilot skills
- `.github/skills/dependabot-security-autofix/SKILL.md`: reusable Copilot skill to auto-fix Dependabot security alerts, validate with `npm run package` and `npm test`, and prepare a PR in this repository's security-fix format.

## Release Notes
Users appreciate release notes as you update your extension.

### 0.0.1
Initial release
