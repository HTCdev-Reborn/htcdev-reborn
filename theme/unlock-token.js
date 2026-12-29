(function() {
  var forms = document.getElementsByTagName('form');
  var i, f;
  for (i = 0; i < forms.length; i++) {
    f = forms[i];
    if ((f.getAttribute('action') || '').indexOf('process-unlock-key') !== -1) {
      var note = document.createElement('div');
      note.id = 'reborn-token-result';
      note.setAttribute('role', 'status');
      note.style.cssText = 'margin:12px 0;padding:10px 12px;background:#f5f5f5;border:1px solid #ccc;font-family:Arial,Helvetica,sans-serif;font-size:12px;color:#333;line-height:1.5;';
      note.innerHTML = '<strong>Archive Note:</strong> HTC\u2019s server-side RSA signing service (<code>/bootloader/process-unlock-key</code>) cannot be hosted offline because it requires HTC\u2019s private signing key. '
        + 'You can still paste a <code>fastboot oem get_identifier_token</code> block above to verify its format locally, or '
        + '<a href="/bootloader/unlock-instructions/page-4" style="color:#356200;text-decoration:underline;">continue to Page 4 (flashing Unlock_code.bin)</a>.';
      f.parentNode.insertBefore(note, f.nextSibling);

      f.onsubmit = function(e) {
        if (e && e.preventDefault) e.preventDefault();
        if (e) e.returnValue = false;
        var tas = this.getElementsByTagName('textarea');
        var raw = tas.length ? String(tas[0].value || '') : '';
        var hasStart = raw.indexOf('Identifier Token Start') !== -1;
        var hasEnd = raw.indexOf('Identifier Token End') !== -1;
        var hexLines = raw.replace(/[^0-9A-Fa-f]/g, '');
        var msg = '';
        if (!raw.replace(/\s+/g, '')) {
          msg = '<strong>No token pasted.</strong> Paste the output from <code>fastboot oem get_identifier_token</code> (including the Start/End lines) to check its format.';
        } else if (hasStart && hasEnd && hexLines.length >= 128) {
          msg = '<strong>Token format looks valid</strong> (' + Math.floor(hexLines.length / 2) + ' bytes of hex detected). '
            + 'Because HTCdev Reborn is an offline mirror without HTC\u2019s private RSA key, it cannot sign <code>Unlock_code.bin</code>. '
            + 'If HTCdev is still online (before Dec 31, 2026), submit this token on live htcdev.com and save your <code>Unlock_code.bin</code>. '
            + 'Next step: <a href="/bootloader/unlock-instructions/page-4" style="color:#356200;text-decoration:underline;">Page 4 (flashing Unlock_code.bin)</a>.';
        } else {
          msg = '<strong>Token format incomplete.</strong> Make sure you included both <code>&lt;&lt;&lt;&lt; Identifier Token Start &gt;&gt;&gt;&gt;</code> and <code>&lt;&lt;&lt;&lt;&lt; Identifier Token End &gt;&gt;&gt;&gt;&gt;</code> lines with no extra <code>(bootloader)</code> prefixes.';
        }
        note.innerHTML = msg;
        return false;
      };
    }
  }
})();
