/* Tab / window focus tracker. Records, per page, when the participant leaves the page (switches tab,
 * minimises, or moves to another window) and returns — a proxy for looking something up elsewhere
 * (e.g. an AI assistant). Writes a JSON event list and a leave-count into hidden fields, by id:
 *   #focus_events  (JSON array of {t, type})   type: hidden | visible | blur | focus
 *   #focus_count   (number of "leave" events: hidden/blur)
 *   #page_time_ms  (time on page in ms, updated on submit)
 * Any of the three may be absent; the tracker updates whichever it finds.
 */
(function () {
  var t0 = performance.now();
  var events = [];
  var leaves = 0;

  var elEvents, elCount, elTime;

  function now() { return Math.round(performance.now() - t0); }

  function record(type) {
    events.push({ t: now(), type: type });
    if (type === 'hidden' || type === 'blur') leaves += 1;
    if (elEvents) elEvents.value = JSON.stringify(events);
    if (elCount) elCount.value = String(leaves);
  }

  document.addEventListener('DOMContentLoaded', function () {
    elEvents = document.getElementById('focus_events');
    elCount = document.getElementById('focus_count');
    elTime = document.getElementById('page_time_ms');

    document.addEventListener('visibilitychange', function () {
      record(document.hidden ? 'hidden' : 'visible');
    });
    window.addEventListener('blur', function () { record('blur'); });
    window.addEventListener('focus', function () { record('focus'); });

    var form = document.getElementById('form') || document.querySelector('form');
    if (form) {
      form.addEventListener('submit', function () {
        if (elTime) elTime.value = String(now());
      });
    }
  });
})();
