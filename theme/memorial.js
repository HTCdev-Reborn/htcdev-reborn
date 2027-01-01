(function () {
  var FLAG = 'https://htcdev-reborn.github.io/closed.json';
  var KEEP = 600000;
  var preview = window.location.hash === '#memorial-preview';
  var home = window.location.pathname === '/' || window.location.pathname === '/index.html';

  function store(name, key, value) {
    try {
      if (value === undefined) return window[name].getItem(key);
      window[name].setItem(key, value);
    } catch (e) {}
    return null;
  }

  function local(when) {
    try {
      var day = when.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' });
      var time = when.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', timeZoneName: 'short' });
      if (/\d/.test(time)) return day + ', at ' + time.replace(/\s/g, '&nbsp;');
    } catch (e) {}
    return when.toUTCString();
  }

  function memorial(when) {
    if (document.getElementById('rv-memorial')) return;
    var root = document.documentElement;
    var box = document.createElement('div');
    box.id = 'rv-memorial';
    box.tabIndex = -1;
    box.setAttribute('role', 'dialog');
    box.setAttribute('aria-modal', 'true');
    box.setAttribute('aria-labelledby', 'rv-memorial-name');
    box.innerHTML = '<div class="rv-m-bar"><div class="rv-m-in"><span class="rv-m-logo" role="img" aria-label="HTCdev Reborn"></span>'
      + '<span class="rv-m-sub" aria-hidden="true">REBORN</span><span class="rv-m-who">Unofficial community archive</span></div></div>'
      + '<div class="rv-m-stage"><div class="rv-m-main">'
      + '<div class="rv-m-phone" role="img" aria-label="An HTC Sensation showing the HTCdev homepage from 2011"></div>'
      + '<div class="rv-m-text"><h1 id="rv-memorial-name">HTCdev</h1><p class="rv-m-years">2011&ndash;2026</p>'
      + '<p class="rv-m-note">HTC\'s developer site is now offline. Its guides, documentation and downloads are preserved here.</p>'
      + '<button type="button" id="rv-memorial-enter">Continue to HTCdev Reborn</button></div></div></div>'
      + '<p class="rv-m-auto">' + (preview ? 'Preview only. The live page will give the date and time that htcdev.com went offline.'
        : 'This page was displayed automatically after our monitoring confirmed that htcdev.com went offline on ' + local(when) + '.') + '</p>';
    document.body.appendChild(box);
    root.className += ' rv-memorial-on';
    var enter = document.getElementById('rv-memorial-enter');
    enter.onclick = function () {
      if (!preview) store('localStorage', 'rv-memorial-seen', '1');
      root.className = root.className.replace(/ ?rv-memorial-on/g, '');
      box.parentNode.removeChild(box);
      var main = document.getElementById('main');
      if (main) main.focus();
      window.scrollTo(0, 0);
    };
    box.focus();
  }

  function closed(iso) {
    var p = /^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)Z$/.exec(iso || '');
    if (!p) return;
    var when = new Date(Date.UTC(+p[1], p[2] - 1, +p[3], +p[4], +p[5], +p[6]));
    var foot = document.getElementById('rv-cd-text');
    if (foot) foot.innerHTML = 'Official htcdev.com is offline';
    var divs = document.getElementsByTagName('div');
    for (var i = 0; i < divs.length; i++) {
      if (divs[i].className === 'rv-banner') {
        divs[i].getElementsByTagName('strong')[0].innerHTML = 'HTCdev has closed.';
        break;
      }
    }
    if (home && !preview && !store('localStorage', 'rv-memorial-seen')) memorial(when);
  }

  if (preview && home) memorial();
  var now = new Date().getTime();
  var cached = (store('sessionStorage', 'rv-closed') || '').split('|');
  if (cached.length === 2 && now - cached[0] < KEEP) {
    closed(cached[1]);
    return;
  }
  try {
    var xhr = new XMLHttpRequest();
    xhr.open('GET', FLAG + '?' + Math.floor(now / KEEP), true);
    xhr.onreadystatechange = function () {
      if (xhr.readyState !== 4 || xhr.status !== 200) return;
      var m = /"offline"\s*:\s*"([^"]*)"/.exec(xhr.responseText);
      store('sessionStorage', 'rv-closed', now + '|' + (m ? m[1] : ''));
      closed(m && m[1]);
    };
    xhr.send(null);
  } catch (e) {}
})();
