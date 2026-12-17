import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

const read = path => fs.readFileSync(new URL('../' + path, import.meta.url), 'utf8');
const config = JSON.parse(read('desktop/src-tauri/tauri.conf.json'));
assert.equal(config.build.frontendDist, '../../dist');
assert.equal(config.app.windows[0].url, 'cubeon-bench/workspace.html');
assert.equal(config.app.windows[0].dragDropEnabled, false);
assert.ok(config.bundle.targets.includes('nsis'));
assert.ok(config.bundle.targets.includes('appimage'));
for (const icon of config.bundle.icon) assert.ok(fs.existsSync(new URL('../desktop/src-tauri/' + icon, import.meta.url)), icon);
assert.equal(JSON.parse(read('desktop/package.json')).version, config.version);
assert.equal(read('index.html'), read('landing.html'));

// Exports must wait for the native write and propagate cancel/failure to callers.
let received;
const desktopWindow = {CubeonDesktopStorage: {async saveExport(blob, name) { received = {blob, name}; return false; }}};
vm.runInNewContext(read('js/archive.js'), {window: desktopWindow});
const blob = new Blob(['test']);
assert.equal(await desktopWindow.BenchArchive.download(blob, 'pack:/?.zip'), false);
assert.equal(received.blob, blob);
assert.equal(received.name, 'pack.zip');
desktopWindow.CubeonDesktopStorage.saveExport = async () => { throw new Error('Disk full'); };
await assert.rejects(desktopWindow.BenchArchive.download(blob, 'pack.zip'), /Disk full/);

// The web path still downloads normally and returns a completed result.
let clicked = false, revoked = false;
const browserWindow = {};
vm.runInNewContext(read('js/archive.js'), {
  window: browserWindow,
  URL: {createObjectURL: () => 'blob:export', revokeObjectURL: () => { revoked = true; }},
  document: {createElement: () => ({click() { clicked = true; }, remove() {}}), body: {appendChild() {}}},
  setTimeout: fn => fn(),
});
assert.equal(await browserWindow.BenchArchive.download(blob, 'pack.zip'), true);
assert.ok(clicked && revoked);

// Fresh installs open the app without a picker; the folder button drives the
// first selection. `ready` resolves immediately so the welcome screen renders.
let queries = 0;
const storageWindow = {__TAURI__: {core: {invoke: async command => {
  assert.equal(command, 'get_projects_directory');
  queries++;
  return null;
}}}};
vm.runInNewContext(read('js/desktop-storage.js'), {
  window: storageWindow, document: {addEventListener() {}},
});
assert.equal(await storageWindow.CubeonDesktopStorage.ready, null);
assert.equal(queries, 1);
const workspaceHtml = read('workspace.html');
assert.match(workspaceHtml, /id="desktopFolderSetup"[^>]*hidden/);
assert.match(workspaceHtml, /id="desktopChooseFolder"[\s\S]*?<span>Choose folder<\/span>/);
assert.match(workspaceHtml, /id="welcomeActions"/);
const configSource = read('desktop/src-tauri/src/lib.rs');
assert.ok(!configSource.includes('choose_startup_directory'));
assert.ok(configSource.includes('blocking_pick_folder'));
const nsisConfig = JSON.parse(read('desktop/src-tauri/tauri.conf.json')).bundle.windows.nsis;
assert.equal(nsisConfig.installerIcon, '../icons/icon.ico');
assert.equal(nsisConfig.headerImage, 'nsis/header.bmp');
assert.equal(nsisConfig.sidebarImage, 'nsis/sidebar.bmp');
assert.equal(nsisConfig.installerHooks, 'nsis/installer-hooks.nsh');
for (const asset of ['header.bmp', 'sidebar.bmp', 'installer-hooks.nsh']) {
  assert.ok(fs.existsSync(new URL('../desktop/src-tauri/nsis/' + asset, import.meta.url)), asset);
}
assert.match(read('desktop/src-tauri/nsis/installer-hooks.nsh'), /NSIS_HOOK_POSTINSTALL[\s\S]*Software\\Wine/);

// Installer links are static direct release URLs so downloads never depend on
// the rate-limited GitHub API or client-side script execution.
const downloads = read('downloads.html');
const expectedAssets = {
  windows: 'Cubeon-Bench-0.1.0-windows-x64-setup.exe',
  appimage: 'Cubeon-Bench-0.1.0-linux-x86_64.AppImage',
  deb: 'Cubeon-Bench-0.1.0-linux-amd64.deb',
};
for (const [key, name] of Object.entries(expectedAssets)) {
  const tag = downloads.match(new RegExp(`<a[^>]*data-bench-download="${key}"[^>]*>`))?.[0];
  assert.ok(tag, key);
  assert.ok(tag.includes(`href="https://github.com/cubeon-mc/cubeon_web/releases/download/bench-v0.1.0/${name}"`), tag);
  assert.ok(!tag.includes('aria-disabled'), tag);
  assert.ok(!tag.includes('tabindex="-1"'), tag);
}
assert.ok(!read('js/desktop-download.js').includes('api.github.com'));
assert.match(downloads, /id="desktopReleaseStatus"[^>]*>Version 0\.1\.0 · 64-bit desktop · Free to download</);
const status = {textContent: ''};
const recommendedCard = {dataset: {platform: 'linux'}, classList: {added: [], add(name) { this.added.push(name); }}, querySelector: () => ({hidden: true})};
const otherCard = {dataset: {platform: 'windows'}, classList: {add() {}}, querySelector: () => ({hidden: true})};
vm.runInNewContext(read('js/desktop-download.js'), {
  window: {}, navigator: {platform: 'Linux'},
  document: {
    documentElement: {classList: {toggle() {}}},
    getElementById: () => status,
    querySelector: () => null,
    querySelectorAll: selector => selector === '[data-platform]' ? [recommendedCard, otherCard] : [],
  },
});
assert.deepEqual(recommendedCard.classList.added, ['recommended']);
assert.equal(status.textContent, 'Version 0.1.0 · 64-bit desktop · Free to download');
console.log('Desktop configuration, export/cancel/failure, startup folder timing and direct download links passed.');
