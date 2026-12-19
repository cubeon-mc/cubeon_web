(function () {
  'use strict';
  var fileMode = location.protocol === 'file:';
  if (fileMode) {
    document.addEventListener('DOMContentLoaded', function () {
      document.querySelectorAll('a[href="landing"], a[href="workspace"]').forEach(function (link) {
        link.setAttribute('href', link.getAttribute('href') + '.html');
      });
    }, {once: true});
  }
})();
