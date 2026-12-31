(function () {
  if (window.jQuery) jQuery(window).load(function () {
    var $ = jQuery;
    $('#downloads_filter select').each(function () {
      var sel = this, name = sel.getAttribute('aria-label');
      function label() {
        var text = sel.value ? sel.options[sel.selectedIndex].text : 'any';
        $('#' + sel.id + '-button').attr('aria-label', name + ': ' + text);
      }
      $(sel).bind('change', label);
      label();
    });
    $('.green-button, .green-button-big').parent().find('input[type="submit"]').attr('tabindex', '-1');
  });
})();
(function () {
  var nav = document.getElementById('homepage_marquee_nav');
  if (!nav || !window.jQuery) return;
  jQuery(function ($) {
    var items = $(nav).find('.rv-pick');
    items.bind('keydown', function (e) {
      if (e.which === 13 || e.which === 32) { e.preventDefault(); $(this).click(); }
    }).bind('click', function () {
      var link = $('div.' + $(this).parent()[0].className.split(' ')[0] + ' a').attr('href');
      if (link && $(window).width() <= 700) { window.location.href = link; return; }
      items.attr('aria-pressed', 'false');
      $(this).attr('aria-pressed', 'true');
    });
  });
})();
(function () {
  var el = document.getElementById('rv-cd-text');
  if (!el) return;
  var left = Date.UTC(2026, 11, 31, 23, 59, 59) - (new Date()).getTime();
  var days = Math.floor(left / 86400000);
  el.innerHTML = left <= 0 ? 'HTC planned to close htcdev.com on Dec 31, 2026'
    : days < 1 ? 'Official htcdev.com closes today'
    : 'Official htcdev.com closes in ' + days + (days === 1 ? ' day' : ' days');
})();
(function () {
  var buttons = document.getElementsByTagName('button');
  var themes = [];
  var i;

  function toggles(button, panel) {
    button.onclick = function () {
      var open = button.getAttribute('aria-expanded') !== 'true';
      button.setAttribute('aria-expanded', open ? 'true' : 'false');
      panel.className = panel.className.replace(/ ?rv-open/g, '') + (open ? ' rv-open' : '');
    };
  }
  function showTheme() {
    var mode = window.rvTheme.get();
    for (var j = 0; j < themes.length; j++) {
      themes[j].setAttribute('aria-pressed', themes[j].getAttribute('data-theme') === mode ? 'true' : 'false');
    }
  }

  for (i = 0; i < buttons.length; i++) {
    if (buttons[i].className === 'rv-menu') toggles(buttons[i], document.getElementById('nav'));
    if (buttons[i].className === 'rv-section') toggles(buttons[i], document.getElementById('side_navigation_container'));
    if (buttons[i].getAttribute('data-theme')) {
      themes.push(buttons[i]);
      buttons[i].onclick = function () {
        window.rvTheme.set(this.getAttribute('data-theme'));
        showTheme();
      };
    }
  }
  if (window.rvTheme) showTheme();
})();
