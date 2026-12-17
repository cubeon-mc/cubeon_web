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

// On first launch, the folder picker can complete after the webview loads.
let selected = null, queries = 0;
const storageWindow = {__TAURI__: {core: {invoke: async command => {
  assert.equal(command, 'get_projects_directory');
  queries++;
  return selected;
}}}};
vm.runInNewContext(read('js/desktop-storage.js'), {
  window: storageWindow, document: {addEventListener() {}},
  setTimeout: fn => { selected = '/chosen/projects'; fn(); },
});
assert.equal(await storageWindow.CubeonDesktopStorage.ready, '/chosen/projects');
assert.equal(queries, 2);

// Missing, offline, and partial releases must never produce broken downloads.
async function releasePage(response) {
  const status = {textContent: ''};
  const links = ['windows', 'appimage', 'deb'].map(key => ({
    dataset: {benchDownload: key}, attributes: {'aria-disabled': 'true'},
    removeAttribute(key) { delete this.attributes[key]; },
    getAttribute(key) { return this.attributes[key]; }, addEventListener() {},
  }));
  vm.runInNewContext(read('js/desktop-download.js'), {
    window: {}, navigator: {platform: 'Linux'},
    document: {
      documentElement: {classList: {toggle() {}}},
      getElementById: () => status,
      querySelector: () => null,
      querySelectorAll: selector => selector === '[data-bench-download]' ? links : [],
    },
    fetch: async () => { if (response instanceof Error) throw response; return response; },
    encodeURIComponent,
  });
  await new Promise(resolve => setImmediate(resolve));
  return {status, links};
}
const unavailable = await releasePage({ok: false});
assert.ok(unavailable.links.every(link => !link.href));
assert.match(unavailable.status.textContent, /prepared|unavailable/);
const offline = await releasePage(new Error('Offline'));
assert.ok(offline.links.every(link => !link.href));
const partial = await releasePage({ok: true, json: async () => ({assets: [{name: 'Cubeon-Bench-0.1.0-windows-x64-setup.exe', state: 'uploaded'}]})});
assert.match(partial.links[0].href, /releases\/download\/bench-v0\.1\.0\/Cubeon-Bench/);
assert.equal(partial.links[0].getAttribute('aria-disabled'), undefined);
assert.ok(partial.links.slice(1).every(link => !link.href));
console.log('Desktop configuration, export/cancel/failure, startup folder timing and release availability checks passed.');
