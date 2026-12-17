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
  var platform = navigator.userAgentData && navigator.userAgentData.platform || navigator.platform || navigator.userAgent;
  var recommended = /win/i.test(platform) ? 'windows' : /linux/i.test(platform) ? 'linux' : '';
  document.querySelectorAll('[data-platform]').forEach(function (card) {
    if (card.dataset.platform === recommended) {
      card.classList.add('recommended');
      card.querySelector('[data-recommended]').hidden = false;
    }
  });
  // Links point straight at the published release assets so downloads do not
  // depend on the rate-limited GitHub API or client-side JavaScript.
  if (status) status.textContent = 'Version 0.1.0 · 64-bit desktop · Free to download';
  document.querySelectorAll('[data-bench-release]').forEach(function (link) {
    link.href = 'https://github.com/cubeon-mc/cubeon_web/releases/tag/bench-v0.1.0';
  });
})();
