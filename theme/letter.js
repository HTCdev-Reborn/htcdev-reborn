(function() {
  var to = document.getElementById('rv-email-to');
  var subject = document.getElementById('rv-email-subject');
  var body = document.getElementById('rv-email-body');
  var open = document.getElementById('rv-email-open');
  var copy = document.getElementById('rv-email-copy');
  var status = document.getElementById('rv-email-status');
  if (!to || !subject || !body || !open || !copy) return;

  function crlf(s) { return s.replace(/\r\n|\r|\n/g, '\r\n'); }
  function say(s) { status.innerHTML = s; }

  open.onclick = function() {
    open.href = 'mailto:' + encodeURIComponent(to.value).replace(/%40/g, '@').replace(/%2C(%20)*/g, ',') + '?subject=' + encodeURIComponent(subject.value) + '&body=' + encodeURIComponent(crlf(body.value));
  };

  function copyOld() {
    var ok = false;
    body.focus();
    body.select();
    try { ok = document.execCommand('copy'); } catch (e) {}
    say(ok ? 'Message copied.' : 'The message is selected. Press Ctrl+C or Command+C to copy it.');
  }

  copy.style.display = 'inline-block';
  copy.onclick = function() {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(body.value).then(function() { say('Message copied.'); }, copyOld);
    } else {
      copyOld();
    }
  };
})();
