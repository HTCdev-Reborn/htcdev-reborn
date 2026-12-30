(function() {
  var page = document.getElementById('rv-status-page');
  if (!page || !page.getAttribute('data-feed')) return;
  var feed = page.getAttribute('data-feed');
  var months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var places = { ia: 'Internet Archive', drive: 'Google Drive' };
  var last = null, failed = false, busy = false;

  function get(id) { return document.getElementById(id); }
  function empty(el) { while (el.firstChild) el.removeChild(el.firstChild); }
  function text(el, s) { empty(el); el.appendChild(document.createTextNode(s)); }
  function add(parent, tag, cls, s) {
    var el = document.createElement(tag);
    if (cls) el.className = cls;
    if (s !== undefined) el.appendChild(document.createTextNode(s));
    parent.appendChild(el);
    return el;
  }
  function commas(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  function size(bytes) {
    var mb = bytes / 1048576;
    if (mb >= 1024) return (mb / 1024).toFixed(1) + ' GB';
    return mb >= 10 ? Math.round(mb) + ' MB' : mb.toFixed(1) + ' MB';
  }
  function plural(n, word) { return n + ' ' + word + (n === 1 ? '' : 's'); }
  function length(seconds) {
    var hours = Math.round(seconds / 3600);
    if (hours < 1) return 'less than an hour';
    return hours < 48 ? 'about ' + plural(hours, 'hour') : 'about ' + plural(Math.round(hours / 24), 'day');
  }
  function ago(time) {
    var minutes = Math.max(0, Math.floor((new Date().getTime() / 1000 - time) / 60));
    if (minutes < 1) return 'just now';
    if (minutes < 60) return plural(minutes, 'minute') + ' ago';
    if (minutes < 2880) return plural(Math.floor(minutes / 60), 'hour') + ' ago';
    return plural(Math.floor(minutes / 1440), 'day') + ' ago';
  }
  function clock(time) {
    var d = new Date(time * 1000), h = d.getHours(), m = d.getMinutes();
    return months[d.getMonth()] + ' ' + d.getDate() + ', ' + (h % 12 || 12) + ':' + (m < 10 ? '0' : '') + m + (h < 12 ? ' AM' : ' PM');
  }
  function percent(part, whole) {
    if (!whole) return 0;
    return part >= whole ? 100 : Math.min(99.9, Math.floor(part / whole * 1000) / 10);
  }
  function fill(bar, value, label) {
    var track = bar.parentNode;
    bar.style.width = value + '%';
    track.setAttribute('role', 'progressbar');
    track.setAttribute('aria-label', label);
    track.setAttribute('aria-valuemin', '0');
    track.setAttribute('aria-valuemax', '100');
    track.setAttribute('aria-valuenow', value);
  }
  function row(list, value, label) {
    var li = add(list, 'li', 'st-row');
    var name = add(li, 'span', 'st-name');
    var track = add(li, 'div', 'st-bar');
    fill(add(track, 'div'), value, label);
    return { name: name, note: add(li, 'span', 'st-note') };
  }

  function showPlace(key, place, total) {
    var value = percent(place.bytes, total.bytes), facts = get('st-' + key + '-facts');
    text(get('st-' + key + '-percent'), value + '%');
    fill(get('st-' + key + '-bar'), value, places[key] + ' upload');
    empty(facts);
    function fact(name, s) { add(facts, 'dt', '', name); add(facts, 'dd', '', s); }
    fact('Files', commas(place.files) + ' of ' + commas(total.files));
    fact('Size', size(place.bytes) + ' of ' + size(total.bytes));
    if (place.state === 'uploading') {
      fact('Speed', place.rate ? (place.rate / 1048576).toFixed(1) + ' MB per second' : 'Measuring');
      fact('Time left', place.left ? length(place.left) : 'Measuring');
    } else {
      fact('Status', place.state === 'complete' ? 'Finished' : 'Paused');
    }
  }

  function showLists(d) {
    var now = get('st-now'), parts = get('st-parts'), log = get('st-log'), i, r, item, name, box = log.parentNode, top = box.scrollTop;
    empty(now);
    for (i = 0; i < d.ia.now.length; i++) {
      item = d.ia.now[i];
      r = row(now, item.percent, item.name);
      add(r.name, 'span', '', item.name);
      text(r.note, item.percent + '%');
    }
    if (!d.ia.now.length) add(now, 'li', 'st-empty', d.ia.state === 'complete' ? 'Every file is uploaded.' : 'No file is uploading at this moment.');

    empty(parts);
    for (i = 0; i < d.ia.parts.length; i++) {
      item = d.ia.parts[i];
      name = 'Part ' + item.part;
      r = row(parts, percent(item.bytes, item.total), name);
      if (item.files) {
        r.name = add(r.name, 'a', '', name);
        r.name.href = 'https://archive.org/details/htcdev-reborn-files-part-' + (item.part < 10 ? '0' : '') + item.part;
        r.name.target = '_blank';
        r.name.rel = 'noopener';
      } else {
        text(r.name, name);
      }
      text(r.note, item.files === item.of ? 'Finished, ' + item.of + ' files' : item.files ? item.files + ' of ' + item.of + ' files' : 'Not started');
    }

    empty(log);
    for (i = 0; i < d.log.length; i++) {
      item = d.log[i];
      r = add(log, 'li', 'st-entry');
      add(r, 'span', 'st-time', clock(item.time));
      add(r, 'span', 'st-file', item.name);
      add(r, 'span', 'st-place', places[item.to] || '');
      add(r, 'span', 'st-size', size(item.bytes));
    }
    if (!d.log.length) add(log, 'li', 'st-empty', 'No files uploaded yet.');
    box.scrollTop = top;
  }

  function showTime() {
    var light = get('st-light'), old = last && new Date().getTime() / 1000 - last.time > 900;
    var active = last && (last.ia.state === 'uploading' || last.drive.state === 'uploading');
    var done = last && last.ia.state === 'complete' && last.drive.state === 'complete';
    light.className = 'st-light' + (last && !old && !failed && (active || done) ? ' st-on' : '');
    if (!last) {
      if (failed) text(get('st-updated'), 'Live progress is not available right now. This page will keep trying.');
    } else if (old) {
      text(get('st-updated'), 'The last report came ' + ago(last.time) + '. The numbers below are from then.');
    } else {
      text(get('st-updated'), (done ? 'Finished. ' : active ? 'Uploading. ' : 'Paused. ') + 'Updated ' + ago(last.time) + '.');
    }
  }

  function load() {
    var xhr = window.XMLHttpRequest ? new XMLHttpRequest() : null;
    if (busy) return;
    if (!xhr || !window.JSON) { failed = true; showTime(); return; }
    busy = true;
    xhr.onreadystatechange = function() {
      var d;
      if (xhr.readyState !== 4) return;
      busy = false;
      failed = true;
      try {
        if (xhr.status === 200) {
          d = JSON.parse(xhr.responseText);
          if (!last || d.time > last.time) {
            showPlace('ia', d.ia, d.total);
            showPlace('drive', d.drive, d.total);
            showLists(d);
            last = d;
          }
          failed = false;
        }
      } catch (e) {}
      showTime();
    };
    try {
      xhr.open('GET', feed, true);
      xhr.send(null);
    } catch (e) {
      busy = false;
      failed = true;
      showTime();
    }
  }

  load();
  window.setInterval(function() { if (!document.hidden) load(); }, 60000);
  document.onvisibilitychange = function() { if (!document.hidden) load(); };
})();
