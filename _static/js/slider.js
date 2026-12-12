/* Click-to-reveal slider: no default position. The handle is hidden and the bound form field stays empty
 * until the participant clicks (or keys) the track; the first interaction sets the value at the clicked
 * position, reveals the handle, and writes the value to the hidden field and the numeric read-out.
 *
 * Markup (see Round.html):
 *   <div class="slider-wrap" data-slider data-field="belief_successes"
 *        data-min="0" data-max="10" data-step="0.1" data-decimals="1" data-suffix="">
 *     <div class="slider-row">
 *       <input type="range" class="no-handle" ...>
 *       <span class="slider-value unset">—</span>
 *     </div>
 *     <div class="slider-ends">...</div>
 *     <input type="hidden" name="belief_successes" value="">
 *   </div>
 */
(function () {
  var sliders = [];

  function fmt(val, decimals, suffix) {
    return Number(val).toFixed(decimals) + (suffix || '');
  }

  function init(wrap) {
    var range = wrap.querySelector('input[type=range]');
    var hidden = wrap.querySelector('input[type=hidden]');
    var readout = wrap.querySelector('.slider-value');
    var decimals = parseInt(wrap.dataset.decimals || '0', 10);
    var suffix = wrap.dataset.suffix || '';
    var min = parseFloat(range.min), max = parseFloat(range.max), step = parseFloat(range.step) || 1;
    var state = { wrap: wrap, hidden: hidden, touched: false, field: wrap.dataset.field };

    function sync() {
      hidden.value = range.value;
      readout.textContent = fmt(range.value, decimals, suffix);
      readout.classList.remove('unset');
    }

    function reveal() {
      if (!state.touched) {
        state.touched = true;
        range.classList.remove('no-handle');
      }
      wrap.classList.remove('slider-missing');
    }

    // Set the value from the click position, so the very first click lands where the pointer is
    // (even if that equals the hidden starting value and would fire no 'input' event).
    function setFromClientX(clientX) {
      var rect = range.getBoundingClientRect();
      if (rect.width <= 0) return;
      var frac = (clientX - rect.left) / rect.width;
      frac = Math.max(0, Math.min(1, frac));
      var raw = min + frac * (max - min);
      var snapped = Math.round(raw / step) * step;
      snapped = Math.max(min, Math.min(max, snapped));
      range.value = snapped;
    }

    range.addEventListener('pointerdown', function (e) {
      setFromClientX(e.clientX);
      reveal();
      sync();
    });
    range.addEventListener('input', function () { reveal(); sync(); });
    range.addEventListener('change', function () { reveal(); sync(); });
    range.addEventListener('keydown', function () { reveal(); });

    sliders.push(state);
  }

  window.Sliders = {
    untouched: function () {
      return sliders.filter(function (s) { return !s.touched; }).map(function (s) { return s.field; });
    },
    flagUntouched: function () {
      var first = null;
      sliders.forEach(function (s) {
        if (!s.touched) {
          s.wrap.classList.add('slider-missing');
          if (!first) first = s.wrap;
        }
      });
      if (first) first.scrollIntoView({ behavior: 'smooth', block: 'center' });
    },
  };

  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('[data-slider]').forEach(init);
  });
})();
