import * as assert from 'assert';
import * as fs from 'fs';
import * as os from 'os';
import * as path from 'path';
import * as vscode from 'vscode';
import { PreviewPanelManager } from '../../view/previewPanelManager';
import { FileItem, FileTreeItemsProvider } from '../../provider/fileItemProvider';

suite('Extension Test Suite', () => {
	vscode.window.showInformationMessage('Start all tests.');

	test('Sample test', () => {
		assert.strictEqual(-1, [1, 2, 3].indexOf(5));
		assert.strictEqual(-1, [1, 2, 3].indexOf(0));
	});

	test('Extension loads with AI features disabled in the test profile', async () => {
		assert.strictEqual(vscode.workspace.getConfiguration('chat').get('disableAIFeatures'), true);
		const extension = vscode.extensions.getExtension('akiega.tree');
		assert.ok(extension, 'Tree extension was not loaded');
		await extension.activate();
		const commands = await vscode.commands.getCommands(true);
		assert.ok(commands.includes('tree.cmd'));
		assert.ok(commands.includes('tree.refreshEntry'));
	});

	test('Preview panel renders sanitized tree HTML for UI smoke test', () => {
		const html = PreviewPanelManager.renderTreeHtml('src\\file.ts\n<script>alert(1)</script>', 'demo/project');
		assert.match(html, /<title>Tree from: demo\/project<\/title>/);
		assert.match(html, /<h3>File Tree<\/h3>/);
		assert.match(html, /&lt;script&gt;alert\(1\)&lt;\/script&gt;/);
		assert.match(html, /default-src 'none'; style-src 'unsafe-inline';/);
	});

	test('File tree provider sorts directories before files', () => {
		const tempRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'tree-ui-'));
		const root = vscode.Uri.file(tempRoot);
		const alphaDir = path.join(tempRoot, 'alpha');
		const gammaDir = path.join(tempRoot, 'gamma');
		fs.mkdirSync(alphaDir, { recursive: true });
		fs.mkdirSync(gammaDir, { recursive: true });
		fs.writeFileSync(path.join(tempRoot, 'beta.txt'), 'beta');
		fs.writeFileSync(path.join(tempRoot, 'zeta.txt'), 'zeta');

		try {
			const provider = new FileTreeItemsProvider([]);
			const target = [
				new FileItem('zeta.txt', vscode.Uri.joinPath(root, 'zeta.txt'), vscode.TreeItemCollapsibleState.None),
				new FileItem('alpha/', vscode.Uri.joinPath(root, 'alpha'), vscode.TreeItemCollapsibleState.Collapsed),
				new FileItem('beta.txt', vscode.Uri.joinPath(root, 'beta.txt'), vscode.TreeItemCollapsibleState.None),
				new FileItem('gamma/', vscode.Uri.joinPath(root, 'gamma'), vscode.TreeItemCollapsibleState.Collapsed)
			];

			const sorted = provider.sortFileItems(target);
			assert.deepStrictEqual(sorted.map(item => item.label), ['alpha/', 'gamma/', 'beta.txt', 'zeta.txt']);
		} finally {
			fs.rmSync(tempRoot, { recursive: true, force: true });
		}
	});

	if (process.env.TREE_SCREENSHOT_READY_FILE && process.env.TREE_SCREENSHOT_DONE_FILE) {
		test('Show the Tree preview for screenshot capture', async function () {
			this.timeout(90_000);
			const workspace = vscode.workspace.workspaceFolders?.[0];
			assert.ok(workspace, 'Screenshot workspace is missing');
			const extension = vscode.extensions.getExtension('akiega.tree');
			assert.ok(extension, 'Tree extension was not loaded');
			await extension.activate();
			await vscode.commands.executeCommand('workbench.view.explorer');
			await vscode.commands.executeCommand('fileTree.focus');

			const provider = new FileTreeItemsProvider([workspace]);
			const [root] = await provider.getChildren();
			assert.ok(root);
			const children = await provider.getChildren(root);
			const src = children.find(child => child.label === 'src/');
			assert.ok(src, 'Demo src directory is missing');
			src.collapsibleState = vscode.TreeItemCollapsibleState.Expanded;
			await provider.getChildren(src);
			await vscode.commands.executeCommand('tree.cmd', root);

			fs.writeFileSync(process.env.TREE_SCREENSHOT_READY_FILE!, 'ready');
			const doneFile = process.env.TREE_SCREENSHOT_DONE_FILE!;
			while (!fs.existsSync(doneFile)) {
				await new Promise(resolve => setTimeout(resolve, 200));
			}
		});
	}
});
