(function () {
  var form = document.getElementById('mc-embedded-subscribe-form');
  if (!form) return;

  var successNote = document.getElementById('mce-success-response');
  var errorNote = document.getElementById('mce-error-response');
  var submitBtn = document.getElementById('mc-embedded-subscribe');
  var successUrl = form.getAttribute('data-success-url') || 'thank-you.html';

  function showResponse(el, message) {
    [successNote, errorNote].forEach(function (n) {
      if (n) n.hidden = true;
    });
    if (el) {
      el.textContent = message;
      el.hidden = false;
    }
  }

  function onSubmit(e) {
    e.preventDefault();
    if (submitBtn) submitBtn.disabled = true;

    var action = form.action.replace('/post?', '/post-json?');
    var params = new URLSearchParams(new FormData(form));
    var callbackName = 'mcSignupCallback' + Date.now();
    var script = document.createElement('script');
    var settled = false;

    function cleanup() {
      clearTimeout(timeoutId);
      try { delete window[callbackName]; } catch (err) { window[callbackName] = undefined; }
      if (script.parentNode) script.parentNode.removeChild(script);
    }

    // If the JSONP request is blocked (e.g. Firefox's tracking protection
    // blocks list-manage.com) or never responds, fall back to a plain,
    // full-page form submit. That's a normal top-level navigation rather
    // than a background script/XHR request, so it isn't blocked the same
    // way, and it still reaches Mailchimp successfully.
    function fallbackToNativeSubmit() {
      if (settled) return;
      settled = true;
      cleanup();
      form.removeEventListener('submit', onSubmit);
      form.submit();
    }

    var timeoutId = setTimeout(fallbackToNativeSubmit, 10000);

    window[callbackName] = function (data) {
      if (settled) return;
      settled = true;
      cleanup();
      // Existing subscribers get an "already subscribed" error; still let them through.
      if (data && (data.result === 'success' || /already subscribed/i.test(data.msg || ''))) {
        window.location.href = successUrl;
      } else {
        var msg = (data && data.msg) ? data.msg.replace(/<[^>]*>/g, '') : 'Something went wrong. Please try again.';
        showResponse(errorNote, msg);
        if (submitBtn) submitBtn.disabled = false;
      }
    };

    script.src = action + '&' + params.toString() + '&c=' + callbackName;
    script.onerror = fallbackToNativeSubmit;
    document.body.appendChild(script);
  }

  form.addEventListener('submit', onSubmit);
})();
