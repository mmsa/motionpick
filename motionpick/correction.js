// Load once with defer and data-form pointing to your form.
(() => {
  const config = document.currentScript.dataset;
  const selector = config.form;
  const researchEnabled = config.researchSharing === 'true';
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
  let invitation;
  let pending = false;
  let sent = false;
  let runId;

  function offerSharing() {
    if (!researchEnabled || invitation || !window.isSecureContext) return;
    const label = document.createElement('label');
    const choice = document.createElement('input');
    choice.type = 'checkbox';
    choice.autocomplete = 'off';
    choice.checked = false;
    // No name: the host app's form does not receive the research consent field.
    label.append(choice, ' Optional: I completed this myself and agree to send my before/after timing summary to the MotionPick maintainer to train and evaluate the model when I resubmit. Includes timing, click counts and a random trial ID. Excludes typed text and key names.');
    const status = document.createElement('small');
    status.setAttribute('role', 'status');
    label.append(status);
    form.insertAdjacentElement('afterend', label);
    invitation = {label, choice, status};
  }

  async function contribute(after) {
    const offered = invitation;
    if (!offered?.choice.checked || !before || pending || sent) return;
    pending = true;
    try {
      runId ??= crypto.randomUUID();
      const contribution = {task: 'reaction-v1', run_id: runId, phases: [before, after],
        consent: 'model-training-evaluation-v1'};
      const response = await fetch('https://motionpick-correction-trial.vercel.app/api/contribute', {
        method: 'POST', keepalive: true, credentials: 'omit', referrerPolicy: 'no-referrer',
        body: new URLSearchParams({agreement: 'human-v1', summary: JSON.stringify(contribution)})
      });
      if (!response.ok) throw new Error('Contribution unavailable');
      if (invitation === offered) {
        sent = true;
        offered.choice.disabled = true;
        offered.status.textContent = ' Timing summary shared.';
      }
    } catch {
      offered.status.textContent = ' Sharing could not be confirmed.';
    } finally {
      pending = false;
    }
  }

  form.addEventListener('submit', () => {
    submitted = summary();
    if (researchEnabled) void contribute(submitted);
  }, true);
  forms.set(form, () => {
    before = submitted ?? summary();
    offerSharing();
    submitted = undefined;
    phase = start();
  });
  form.addEventListener('reset', () => {
    invitation?.label.remove();
    invitation = undefined;
    runId = undefined;
    sent = false;
    before = submitted = undefined;
    phase = start();
  });
  form.addEventListener('formdata', event => {
    if (before) event.formData.set('motionpick_correction', JSON.stringify([before, submitted ?? summary()]));
  });
})();
