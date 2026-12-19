import * as path from 'path';
import * as fs from 'fs';
import * as os from 'os';

import { runTests } from '@vscode/test-electron';

async function main() {
	let userDataDir: string | undefined;
	try {
		// The folder containing the Extension Manifest package.json
		// Passed to `--extensionDevelopmentPath`
		const extensionDevelopmentPath = path.resolve(__dirname, '../../');

		// The path to test runner
		// Passed to --extensionTestsPath
		const extensionTestsPath = path.resolve(__dirname, './suite/index');

		userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'tree-vscode-test-'));
		const userSettingsDir = path.join(userDataDir, 'User');
		fs.mkdirSync(userSettingsDir);
		const screenshotWorkspace = process.env.TREE_SCREENSHOT_WORKSPACE;
		const settings: Record<string, string | boolean> = {};
		settings['chat.disableAIFeatures'] = true;
		if (screenshotWorkspace) {
			settings['tree.view-type'] = 'WebViewPanel';
			settings['window.title'] = 'Tree extension demo';
			settings['workbench.startupEditor'] = 'none';
			settings['workbench.editor.showTabs'] = 'none';
			settings['telemetry.telemetryLevel'] = 'off';
		}
		fs.writeFileSync(
			path.join(userSettingsDir, 'settings.json'),
			JSON.stringify(settings)
		);

		// Download VS Code, unzip it and run the integration test
		await runTests({
			extensionDevelopmentPath,
			extensionTestsPath,
			version: process.env.VSCODE_VERSION || 'stable',
			launchArgs: [
				'--disable-extensions', '--user-data-dir', userDataDir,
				...(screenshotWorkspace ? ['--skip-welcome', '--skip-release-notes', '--disable-workspace-trust', screenshotWorkspace] : [])
			]
		});
	} catch (err) {
		console.error('Failed to run tests', err);
		process.exitCode = 1;
	} finally {
		if (userDataDir) {
			fs.rmSync(userDataDir, { recursive: true, force: true });
		}
	}
}

main();
