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
- `Publish VSIX` runs the CI test matrix and packages the extension on manual dispatch or a published, non-prerelease GitHub Release. Release tags must match the package version, optionally prefixed with `v`. A non-prerelease receives the VSIX and publishes the same package to the VS Code Marketplace; prereleases are skipped entirely. Manual dispatch does not publish.
- Before publishing, create a [Trusted Publishing policy](https://code.visualstudio.com/api/working-with-extensions/publishing-extension#publish-with-github-actions-and-trusted-publishing) for the `akiega` Marketplace publisher: repository owner `ega-org`, repository `vscode-extension-tree`, workflow `publish.yml`, and an empty environment. Use the actual owner when running from another repository. The workflow no longer needs `VSCE_PAT`. For a private repository, the first successful token exchange must occur within 48 hours after policy creation; manual dispatch alone will not perform that exchange.
- `Dependabot automations` workflow auto-approves and enables auto-merge for safe Dependabot version updates.
- `Dependabot security fix` workflow (weekly + manual) checks open Dependabot alerts and opens a pull request with `npm audit fix --package-lock-only` updates when fixes are available.

## Copilot skills
- `.github/skills/dependabot-security-autofix/SKILL.md`: reusable Copilot skill to auto-fix Dependabot security alerts, validate with `npm run package` and `npm test`, and prepare a PR in this repository's security-fix format.

## Release Notes
Users appreciate release notes as you update your extension.

### 0.0.1
Initial release
