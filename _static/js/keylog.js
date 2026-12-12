/* Keystroke logger for the free-text "Why" answers. For every textarea with class "keylog" it streams a
 * compact event to the server via oTree's liveSend on each edit:
 *     { field: <textarea name>, t: <ms since load>, type: <inputType> }
 * Paste is NOT blocked (we want to detect pasted / AI-written text): a paste raises a 'paste' event and an
 * 'insertFromPaste' inputType, which the server counts. The server keeps, per field, the keystroke count,
 * the minimum inter-keystroke gap (a very small gap suggests pasting/automation) and the total typing time.
 * A live character counter enforces the minimum length client-side (the server re-checks).
 */
(function () {
  var t0 = performance.now();
  function now() { return Math.round(performance.now() - t0); }

  function send(field, type) {
    if (typeof liveSend === 'function') {
      liveSend({ field: field, t: now(), type: type });
    }
  }

  function attach(ta) {
    var field = ta.name;
    var counter = document.querySelector('.charcount[data-for="' + field + '"]');
    var min = parseInt(ta.dataset.min || '0', 10);

    function updateCounter() {
      if (!counter) return;
      var n = ta.value.trim().length;
      counter.textContent = n + ' / ' + min + ' characters';
      counter.classList.toggle('ok', n >= min);
    }

    ta.addEventListener('input', function (e) {
      send(field, (e && e.inputType) ? e.inputType : 'input');
      updateCounter();
    });
    ta.addEventListener('paste', function () { send(field, 'paste'); });
    updateCounter();
  }

  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('textarea.keylog').forEach(attach);
  });
})();
