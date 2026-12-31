(function() {
  var buttons = document.getElementsByTagName('button');
  var status = document.getElementById('rv-sum-status');
  var i;

  function code(button) {
    return button.parentNode.getElementsByTagName('code')[0];
  }
  function done(button, ok) {
    button.innerHTML = ok ? 'Copied' : 'Press Ctrl+C';
    if (status) status.innerHTML = ok ? 'Checksum copied.' : 'The checksum is selected. Press Ctrl+C or Command+C to copy it.';
    window.setTimeout(function() { button.innerHTML = 'Copy'; }, 3000);
  }
  function copyOld(button) {
    var ok = false;
    var range;
    if (document.createRange && window.getSelection) {
      range = document.createRange();
      range.selectNodeContents(code(button));
      window.getSelection().removeAllRanges();
      window.getSelection().addRange(range);
    } else if (document.body.createTextRange) {
      range = document.body.createTextRange();
      range.moveToElementText(code(button));
      range.select();
    }
    try { ok = document.execCommand('copy'); } catch (e) {}
    done(button, ok);
  }
  function copy() {
    var button = this;
    var text = code(button).textContent;
    if (text && navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function() { done(button, true); }, function() { copyOld(button); });
    } else {
      copyOld(button);
    }
  }

  for (i = 0; i < buttons.length; i++) {
    if (buttons[i].className === 'rv-copy') {
      buttons[i].style.display = 'inline-block';
      buttons[i].onclick = copy;
    }
  }
})();
