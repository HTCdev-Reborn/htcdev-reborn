(function() {
  var entries = [];
  var filtered = [];
  var pageSize = 15;
  var currentPage = 1;
  var KEYWORD_HINT = 'Search by keyword';

  function esc(s) {
    if (s === null || s === undefined) return '';
    return String(s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function fileLink(r) {
    var name = esc(r.saved_as || r.filename);
    if (r.drive) {
      return '<a href="https://drive.google.com/uc?export=download&amp;id=' + esc(r.drive) + '" class="white-button" target="_blank" rel="noopener" title="Download ' + name + '">'
        + '<span><img src="/assets/img/search/download.png" style="margin-top: 6px;" alt="Download ' + name + '" /></span></a>'
        + '<a href="https://drive.google.com/file/d/' + esc(r.drive) + '/view" class="rv-drive" target="_blank" rel="noopener" title="Open ' + name + ' in Google Drive">Drive<span class="rv-sr">: ' + name + '</span></a>';
    }
    if (/^https?:\/\/(dl4\.htc|htcdev)\.com\//.test(r.url)) return '<a href="/status/#needed">Not saved<span class="rv-sr">: ' + name + '</span></a>';
    return '<a href="' + esc(r.url) + '" class="white-button" title="Download ' + name + '">'
      + '<span><img src="/assets/img/search/download.png" style="margin-top: 6px;" alt="Download ' + name + '" /></span></a>';
  }

  function sumLink(r) {
    if (!r.sha256) return '';
    return '<a href="' + (r.page ? esc(r.page) + '#f-' + esc(r.drive) : '/assets/data/SHA256SUMS.txt') + '" class="rv-sumlink">SHA-256<span class="rv-sr"> for ' + esc(r.saved_as || r.filename) + '</span></a>';
  }

  function trimStr(s) {
    return String(s || '').replace(/^\s+|\s+$/g, '');
  }

  function getCheckedRadio(name) {
    var inputs = document.getElementsByTagName('input');
    var i;
    for (i = 0; i < inputs.length; i++) {
      if (inputs[i].type === 'radio' && inputs[i].name === name && inputs[i].checked) {
        return inputs[i].value;
      }
    }
    return 'Kernel Source Code|Other';
  }

  function getDownloadsTable() {
    var tables = document.getElementsByTagName('table');
    var i;
    for (i = 0; i < tables.length; i++) {
      if ((' ' + tables[i].className + ' ').indexOf(' downloads ') !== -1) {
        return tables[i];
      }
    }
    return null;
  }

  function renderTable() {
    var tbl = getDownloadsTable();
    if (!tbl) return;
    var tbody = tbl.getElementsByTagName('tbody')[0];
    if (!tbody) return;

    var start = (currentPage - 1) * pageSize;
    var end = start + pageSize;
    if (end > filtered.length) end = filtered.length;

    var rowsHtml = [];
    var i, r, cls;
    for (i = start; i < end; i++) {
      r = filtered[i];
      cls = ((i - start) % 2 === 0) ? 'light' : 'dark';
      rowsHtml.push(
        '<tr class="' + cls + '">'
        + '<td class="download_date"><p>' + esc(r.device) + '</p></td>'
        + '<td class="download_carriers">' + esc(r.carrier) + '</td>'
        + '<td class="download_regions">' + esc(r.region) + '</td>'
        + '<td class="download_type">' + esc(r.type) + '</td>'
        + '<td class="download_kernel">' + esc(r.kernel) + '</td>'
        + '<td class="download_android-version">' + esc(r.android_version) + '</td>'
        + '<td class="download_size">' + esc(r.size_label) + '</td>'
        + '<td class="download_descrip"><p>' + esc(r.description) + '</p>' + sumLink(r) + '</td>'
        + '<td class="download_link">' + fileLink(r) + '</td>'
        + '</tr>'
      );
    }
    if (rowsHtml.length === 0) {
      rowsHtml.push('<tr><td colspan="9" style="padding:18px;text-align:center;">No matching entries found.</td></tr>');
    }

    var wrapper = document.createElement('div');
    wrapper.innerHTML = '<table><tbody>' + rowsHtml.join('') + '</tbody></table>';
    var newTbody = wrapper.getElementsByTagName('tbody')[0];
    tbl.replaceChild(newTbody, tbody);

    renderPager(tbl);
  }

  function hasClass(el, name) {
    return (' ' + el.className + ' ').indexOf(' ' + name + ' ') !== -1;
  }

  function renderPager(tbl) {
    var divs = tbl.getElementsByTagName('div');
    var box = null;
    var i, p;
    for (i = 0; i < divs.length; i++) {
      if (hasClass(divs[i], 'Paginator')) { box = divs[i]; }
    }
    if (!box) return;

    var total = Math.max(1, Math.ceil(filtered.length / pageSize));
    var from = Math.max(1, currentPage - 3);
    var to = Math.min(total, currentPage + 3);
    var html = [];
    function link(page, label, cls) {
      return '<a href="#downloads-results" data-page="' + page + '"' + (cls ? ' class="' + cls + '"' : '') + (label === page ? ' aria-label="Page ' + page + '"' : '') + '>' + label + '</a> ';
    }
    html.push(currentPage > 1 ? link(currentPage - 1, '&laquo; Prev', 'Prev') : '<span class="AtStart">&laquo; Prev</span> ');
    if (from > 1) html.push(link(1, '1', '') + (from > 2 ? '<span class="break">...</span> ' : ''));
    for (p = from; p <= to; p++) {
      html.push(p === currentPage ? '<span class="this-page" aria-current="page"><span class="rv-sr">Page </span>' + p + '</span> ' : link(p, p, ''));
    }
    if (to < total) html.push((to < total - 1 ? '<span class="break">...</span> ' : '') + link(total, total, ''));
    html.push(currentPage < total ? link(currentPage + 1, 'Next &raquo;', 'Next') : '<span class="AtEnd">Next &raquo;</span>');
    html.push('<br /><span class="total">' + filtered.length + ' files</span>');
    box.innerHTML = html.join('');
    var status = document.getElementById('rv-status');
    if (status) status.innerHTML = filtered.length + ' files, page ' + currentPage + ' of ' + total;

    var links = box.getElementsByTagName('a');
    for (i = 0; i < links.length; i++) {
      links[i].onclick = function() {
        currentPage = parseInt(this.getAttribute('data-page'), 10);
        renderTable();
        var top = document.getElementById('downloads-results');
        top.scrollIntoView();
        top.setAttribute('tabindex', '-1');
        top.focus();
        return false;
      };
    }
  }

  function listHas(cell, want) {
    return (', ' + cell + ', ').indexOf(', ' + want + ', ') !== -1;
  }

  function applyFilter(e) {
    if (e && e.preventDefault) e.preventDefault();
    if (e) e.returnValue = false;

    var devEl = document.getElementById('device');
    var carEl = document.getElementById('carrier');
    var regEl = document.getElementById('region');
    var andEl = document.getElementById('android_version');
    var kwEl = document.getElementById('revival-search');

    var dev = devEl ? devEl.value : '';
    var car = carEl ? carEl.value : '';
    var reg = regEl ? regEl.value : '';
    var andv = andEl ? andEl.value : '';
    var kw = trimStr(kwEl && kwEl.value !== KEYWORD_HINT ? kwEl.value : '').toLowerCase();
    var ksc = getCheckedRadio('ksc');

    filtered = [];
    var i, r, hay, t;
    for (i = 0; i < entries.length; i++) {
      r = entries[i];
      if (dev && r.device !== dev) continue;
      if (car && !listHas(r.carrier, car)) continue;
      if (reg && !listHas(r.region, reg)) continue;
      if (andv && r.android_version !== andv) continue;
      t = r.type || '';
      if (ksc === 'Other' && /^(CRC|MR|QMR)/i.test(t)) continue;
      if (ksc === 'Kernel Source Code' && /^(RUU|Stock UI|Framework)/i.test(t)) continue;
      if (kw) {
        hay = (r.device + ' ' + r.carrier + ' ' + r.region + ' ' + t + ' ' + r.kernel + ' ' + r.description + ' ' + r.filename + ' ' + (r.saved_as || '')).toLowerCase();
        if (hay.indexOf(kw) === -1) continue;
      }
      filtered.push(r);
    }
    currentPage = 1;
    renderTable();
    return false;
  }

  function bindEvent(el, evt, fn) {
    if (!el) return;
    if (el.addEventListener) {
      el.addEventListener(evt, fn, false);
    } else if (el.attachEvent) {
      el.attachEvent('on' + evt, fn);
    }
  }

  function initData(data) {
    entries = data;
    filtered = data;

    var form = document.getElementById('downloads_filter');
    if (form) {
      form.style.position = 'relative';
      var box = document.createElement('div');
      box.id = 'keyword-box';
      box.style.top = '69px';
      box.innerHTML = '<input id="revival-search" class="text" type="text" aria-label="' + KEYWORD_HINT + '" title="' + KEYWORD_HINT + '" value="' + KEYWORD_HINT + '" />';
      if ((window.innerWidth || 1000) <= 700) {
        var toggle = document.createElement('button');
        toggle.setAttribute('type', 'button');
        toggle.className = 'rv-filter';
        toggle.setAttribute('aria-expanded', 'false');
        toggle.innerHTML = 'Filters';
        toggle.onclick = function() {
          var open = toggle.getAttribute('aria-expanded') !== 'true';
          toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
          form.className = open ? '' : 'rv-folds';
        };
        form.insertBefore(toggle, form.firstChild);
        form.insertBefore(box, toggle);
        form.className = 'rv-folds';
      } else {
        form.appendChild(box);
      }
      var kw = document.getElementById('revival-search');
      bindEvent(kw, 'focus', function() { if (kw.value === KEYWORD_HINT) kw.value = ''; });
      bindEvent(kw, 'blur', function() { if (!kw.value) kw.value = KEYWORD_HINT; });
      bindEvent(kw, 'keyup', applyFilter);

      form.onsubmit = applyFilter;
      if (window.jQuery) {
        jQuery('#device, #carrier, #region, #android_version').bind('change', applyFilter);
      }
      var inputs = form.getElementsByTagName('input');
      var i;
      for (i = 0; i < inputs.length; i++) {
        if (inputs[i].type === 'radio' && inputs[i].name === 'ksc') {
          bindEvent(inputs[i], 'click', applyFilter);
        }
      }
    }
    renderTable();
  }

  function loadJson(url) {
    var xhr = null;
    if (window.XMLHttpRequest) {
      xhr = new XMLHttpRequest();
    } else if (window.ActiveXObject) {
      try { xhr = new ActiveXObject('Msxml2.XMLHTTP'); } catch (e1) {
        try { xhr = new ActiveXObject('Microsoft.XMLHTTP'); } catch (e2) {}
      }
    }
    if (!xhr) return;
    xhr.open('GET', url, true);
    xhr.onreadystatechange = function() {
      if (xhr.readyState === 4 && (xhr.status === 200 || xhr.status === 0)) {
        try {
          var parsed = (window.JSON && JSON.parse) ? JSON.parse(xhr.responseText) : eval('(' + xhr.responseText + ')');
          initData(parsed);
        } catch (err) {}
      }
    };
    xhr.send(null);
  }

  loadJson('/assets/data/downloads.json');
})();
