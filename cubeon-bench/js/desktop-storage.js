(function () {
  'use strict';
  var api = window.__TAURI__;
  if (!api || !api.core || !api.core.invoke) return;

  var invoke = api.core.invoke;
  
  async function getDirectory() {
    var directory = await invoke('get_projects_directory');
    while (!directory) {
      await new Promise(function (resolve) { setTimeout(resolve, 150); });
      directory = await invoke('get_projects_directory');
    }
    return directory;
  }

  async function saveAssetBundle(id, bytes) {
    await invoke('begin_asset_bundle', {id: id});
    try {
      var size = 512 * 1024;
      for (var offset = 0; offset < bytes.length; offset += size) {
        await invoke('append_asset_bundle_chunk', {
          id: id,
          chunk: Array.from(bytes.subarray(offset, Math.min(offset + size, bytes.length)))
        });
      }
      await invoke('finish_asset_bundle', {id: id});
    } catch (error) {
      try { await invoke('cancel_asset_bundle', {id: id}); } catch (_) {}
      throw error;
    }
  }

  async function loadAssetBundle(id) {
    return invoke('load_asset_bundle', {id: id});
  }

  var desktop = {
    ready: getDirectory(),
    saveExport: async function (blob, name) {
      return invoke('save_export', {name: name, bytes: Array.from(new Uint8Array(await blob.arrayBuffer()))});
    },
    loadWorkspace: function () { return invoke('load_workspace'); },
    saveWorkspace: function (state) { return invoke('save_workspace', {state: state}); },
    saveAssetBundle: saveAssetBundle,
    loadAssetBundle: loadAssetBundle,
    deleteAssetBundle: function (id) { return invoke('delete_asset_bundle', {id: id}); },
    cleanAssetBundles: function (keep) { return invoke('clean_asset_bundles', {keep: keep}); }
  };
  window.CubeonDesktopStorage = desktop;

  document.addEventListener('DOMContentLoaded', function () {
    var legal = document.querySelector('.shell .legal');
    if (legal) legal.textContent = 'Projects and imported packs stay in your chosen folder. Export a ZIP to back up or share your pack.';
    var folderRow = document.getElementById('desktopProjectFolder');
    if (!folderRow) return;
    folderRow.hidden = false;

    var offlineTab = document.querySelector('[data-settings="offline"]');
    var offlinePage = document.querySelector('[data-settings-page="offline"]');
    if (offlineTab) offlineTab.hidden = true;
    if (offlinePage) offlinePage.hidden = true;

    var usage = document.getElementById('localUsage');
    var protection = document.getElementById('localProtection');
    var protect = document.getElementById('protectStorage');
    if (usage) usage.textContent = 'Workspace and imported files are saved in your selected folder.';
    if (protection) protection.textContent = 'Keep a workspace ZIP backup for an extra portable copy.';
    if (protect) protect.hidden = true;

    var pathLabel = document.getElementById('desktopProjectFolderPath');
    var choose = document.getElementById('chooseDesktopProjectFolder');
    getDirectory().then(function (path) {
      if (pathLabel) pathLabel.textContent = path;
    }).catch(function (error) {
      if (pathLabel) pathLabel.textContent = error.message;
    });

    if (choose) choose.addEventListener('click', async function () {
      choose.disabled = true;
      try {
        if (window.LocalStore && !await window.LocalStore.flush()) {
          throw new Error('Save the current workspace before changing its folder.');
        }
        var current = await getDirectory();
        var selected = await invoke('pick_projects_directory');
        if (!selected || selected === current) return;

        var existing = await invoke('project_directory_has_workspace', {path: selected});
        var message = existing
          ? 'This folder already has a Cubeon Bench workspace. Open it? Your current projects will stay in their current folder.'
          : 'Move a copy of your current workspace into this folder? The original stays in its current folder as a backup.';
        if (!window.confirm(message)) return;

        var newPath = await invoke('set_projects_directory', {path: selected});
        if (pathLabel) pathLabel.textContent = newPath;
        window.location.reload();
      } catch (error) {
        if (window.CB && window.CB.toast) window.CB.toast(error.message || 'The project folder could not be changed.');
        else window.alert(error.message || 'The project folder could not be changed.');
      } finally {
        choose.disabled = false;
      }
    });
  }, {once: true});
})();
