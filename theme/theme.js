(function () {
  var doc = document;
  var MEDIA = { auto: 'screen and (prefers-color-scheme: dark)', dark: 'screen', light: 'not all' };
  function saved() {
    var m = '';
    try { m = window.localStorage.getItem('rv-theme'); } catch (e) {}
    return m === 'dark' || m === 'light' ? m : 'auto';
  }
  function apply(mode) {
    var link = doc.getElementById('rv-dark');
    if (link) link.media = MEDIA[mode];
  }
  doc.documentElement.className += ' rv-js';
  apply(saved());
  window.rvTheme = {
    get: saved,
    apply: apply,
    set: function (mode) {
      try {
        if (mode === 'auto') window.localStorage.removeItem('rv-theme');
        else window.localStorage.setItem('rv-theme', mode);
      } catch (e) {}
      apply(mode);
      for (var i = 0; i < window.frames.length; i++) {
        try { window.frames[i].rvTheme.apply(mode); } catch (e2) {}
      }
    }
  };
})();
