// Load once with defer and data-form pointing to your form.
(() => {
  const selector = document.currentScript.dataset.form;
  const form = selector && document.querySelector(selector);
  if (!(form instanceof HTMLFormElement)) return;

  const trackers = window.MotionPick ??= {};
  const forms = trackers.correctionForms ??= new WeakMap();
  trackers.markError = target => forms.get(target)?.();
  if (forms.has(form)) return;

  const eligible = 'textarea,input[type=text],input:not([type]),input[type=email],input[type=search]';
  const round = value => Math.round(value / 10) * 10;
  const start = () => ({start: performance.now(), first: null, clicks: 0, count: 0, gaps: [], last: null});
  let phase = start();
  let before;
  let submitted;

  function firstAction() {
    if (phase.first === null) phase.first = round(performance.now() - phase.start);
  }
  form.addEventListener('click', event => {
    if (event.detail > 0) { firstAction(); phase.clicks++; }
  });
  form.addEventListener('input', event => {
    if (event.target.matches(eligible)) firstAction();
  });
  form.addEventListener('focusout', () => { phase.last = null; });
  form.addEventListener('keydown', event => {
    if (!event.target.matches(eligible) || event.repeat || event.isComposing ||
        event.ctrlKey || event.metaKey || event.altKey) {
      phase.last = null;
      return;
    }
    if (phase.last !== null) {
      // Keep at most 256 intervals for quantiles, with the full interval count.
      phase.gaps[phase.count % 256] = event.timeStamp - phase.last;
      phase.count++;
    }
    phase.last = event.timeStamp;
  });

  function summary() {
    const sorted = phase.gaps.slice().sort((a, b) => a - b);
    function quantile(q) {
      const i = (sorted.length - 1) * q;
      const lo = Math.floor(i);
      return sorted[lo] + (sorted[Math.ceil(i)] - sorted[lo]) * (i - lo);
    }
    return [phase.first, phase.clicks, phase.count, sorted.length ? round(quantile(.5)) : null,
      sorted.length >= 4 ? round(quantile(.75) - quantile(.25)) : null,
      round(performance.now() - phase.start)];
  }
  form.addEventListener('submit', () => { submitted = summary(); }, true);
  forms.set(form, () => {
    before = submitted ?? summary();
    submitted = undefined;
    phase = start();
  });
  form.addEventListener('reset', () => {
    before = submitted = undefined;
    phase = start();
  });
  form.addEventListener('formdata', event => {
    if (before) event.formData.set('motionpick_correction', JSON.stringify([before, submitted ?? summary()]));
  });
})();
