(function () {
  'use strict';
  var desktop = !!(window.__TAURI__ && window.__TAURI__.core);
  document.documentElement.classList.toggle('bench-desktop', desktop);
  document.querySelectorAll('[data-desktop-promo]').forEach(function (element) {
    if (desktop) element.hidden = true;
  });
  var announcement = document.querySelector('.workspace-desktop');
  if (announcement) {
    try { if (localStorage.getItem('cb-desktop-promo-dismissed') === '1') announcement.hidden = true; } catch (_) {}
    announcement.querySelector('[data-dismiss-desktop]').addEventListener('click', function () {
      announcement.hidden = true;
      try { localStorage.setItem('cb-desktop-promo-dismissed', '1'); } catch (_) {}
    });
  }
  var status = document.getElementById('desktopReleaseStatus');
  if (!status) return;
  var platform = navigator.userAgentData && navigator.userAgentData.platform || navigator.platform || navigator.userAgent;
  var recommended = /win/i.test(platform) ? 'windows' : /linux/i.test(platform) ? 'linux' : '';
  document.querySelectorAll('[data-platform]').forEach(function (card) {
    if (card.dataset.platform === recommended) {
      card.classList.add('recommended');
      card.querySelector('[data-recommended]').hidden = false;
    }
  });
  var releaseURL = 'https://github.com/cubeon-mc/cubeon_web/releases/tag/bench-v0.1.0';
  var files = {windows: 'Cubeon-Bench-0.1.0-windows-x64-setup.exe', appimage: 'Cubeon-Bench-0.1.0-linux-x86_64.AppImage', deb: 'Cubeon-Bench-0.1.0-linux-amd64.deb'};
  // Only offer binaries once GitHub confirms that this public Bench release has them.
  // The release page remains available when the API is offline or rate limited.
  fetch('https://api.github.com/repos/cubeon-mc/cubeon_web/releases/tags/bench-v0.1.0', {headers: {Accept: 'application/vnd.github+json'}})
    .then(function (response) { if (!response.ok) throw new Error('Release unavailable'); return response.json(); })
    .then(function (release) {
      var available = 0;
      document.querySelectorAll('[data-bench-download]').forEach(function (link) {
        var name = files[link.dataset.benchDownload];
        var asset = (release.assets || []).find(function (item) { return item.name === name && item.state === 'uploaded'; });
        if (!asset) return;
        // Build download URLs locally instead of trusting arbitrary API URLs.
        link.href = 'https://github.com/cubeon-mc/cubeon_web/releases/download/bench-v0.1.0/' + encodeURIComponent(name);
        link.removeAttribute('aria-disabled');
        link.removeAttribute('tabindex');
        available++;
      });
      status.textContent = available ? 'Version 0.1.0 · 64-bit desktop · Free to download' : 'Desktop builds are being prepared. Check the release page for availability.';
    })
    .catch(function () { status.textContent = 'Desktop builds are being prepared, or release details are unavailable. Check the release page for downloads.'; });
  document.querySelectorAll('[data-bench-download]').forEach(function (link) {
    link.addEventListener('click', function (event) { if (link.getAttribute('aria-disabled') === 'true') event.preventDefault(); });
  });
  document.querySelectorAll('[data-bench-release]').forEach(function (link) { link.href = releaseURL; });
})();
