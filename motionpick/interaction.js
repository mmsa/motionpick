(() => {
// Attach once to explicitly enabled forms. Keep only adjacent-event state in memory.
const script = document.currentScript;
const ordinary = script?.dataset.form;
for (const form of ordinary ? [document.querySelector(ordinary)] : document.querySelectorAll("form[data-motionpick]")) {
  if (!(form instanceof HTMLFormElement)) continue;
  const summary = {clicks: 0, fastClicks: 0, moves: 0, repeatedSteps: 0, keys: 0, regularKeys: 0};
  let lastClick, lastPoint, lastStep, lastKey, lastGap;

  function count(name) {
    summary[name] = Math.min(65535, summary[name] + 1);
  }

  form.addEventListener("click", event => {
    if (event.detail === 0) return;
    if (lastClick !== undefined) {
      count("clicks");
      if (event.timeStamp - lastClick < 80) count("fastClicks");
    }
    lastClick = event.timeStamp;
  });

  form.addEventListener("pointermove", event => {
    if (event.pointerType !== "mouse") return;
    const point = [event.clientX, event.clientY];
    if (lastPoint) {
      const step = [point[0] - lastPoint[0], point[1] - lastPoint[1]];
      if (step[0] === 0 && step[1] === 0) return;
      if (lastStep) {
        count("moves");
        if (step[0] === lastStep[0] && step[1] === lastStep[1]) count("repeatedSteps");
      }
      lastStep = step;
    }
    lastPoint = point;
  });
  form.addEventListener("pointerleave", () => { lastPoint = lastStep = undefined; });

  form.addEventListener("keydown", event => {
    const eligible = ordinary ? 'textarea,input[type=text],input:not([type]),input[type=email],input[type=search]' :
      'textarea[data-motionpick-rhythm],input[type=text][data-motionpick-rhythm]';
    if (!event.target.matches(eligible) ||
        event.repeat || event.isComposing || event.ctrlKey || event.metaKey || event.altKey) {
      lastGap = lastKey = undefined;
      return;
    }
    if (lastKey !== undefined) {
      const gap = event.timeStamp - lastKey;
      if (gap < 1000 && lastGap !== undefined) {
        count("keys");
        if (Math.abs(gap - lastGap) <= 2) count("regularKeys");
      }
      lastGap = gap < 1000 ? gap : undefined;
    }
    lastKey = event.timeStamp;
  });
  form.addEventListener("focusout", () => { lastGap = lastKey = undefined; });
  if (ordinary && typeof assessInteraction === 'function') {
    let consent;
    if (script.dataset.researchSharing === 'true') {
      const label = document.createElement('label');
      consent = document.createElement('input');
      consent.type = 'checkbox';
      consent.autocomplete = 'off';
      consent.checked = false;
      label.append(consent, ' Optional: share aggregate interaction counts and the experimental assessment with the MotionPick maintainer for model training and evaluation when I submit. Excludes typed text, key names, form fields and raw event traces.');
      form.insertAdjacentElement('afterend', label);
    }
    const behavior = script.dataset.scoring === 'v2' ? trackBehavior(form) : null;
    const snapshot = () => {
      const base = assessInteraction({...summary});
      return behavior ? assessBehavior(base, behavior()) : base;
    };
    const api = window.MotionPick ??= {};
    const readers = api.interactionReaders ??= new WeakMap();
    readers.set(form, snapshot);
    api.assess = target => readers.get(target)?.();
    form.addEventListener('submit', () => {
      const result = snapshot();
      form.dispatchEvent(new CustomEvent('motionpick:assessment', {detail: result, bubbles: true}));
      if (!consent?.checked) return;
      consent.checked = false;
      const payload = {id: crypto.randomUUID(), consent: 'interaction-training-v1', counters: {...summary}};
      void fetch('https://motionpick-correction-trial.vercel.app/api/interaction', {
        method: 'POST', keepalive: true, credentials: 'omit', referrerPolicy: 'no-referrer',
        body: new URLSearchParams({summary: JSON.stringify(payload)})
      }).then(response => {
        form.dispatchEvent(new CustomEvent('motionpick:storage', {detail: {id: payload.id, saved: response.status === 201}}));
      }).catch(() => {
        form.dispatchEvent(new CustomEvent('motionpick:storage', {detail: {id: payload.id, saved: false}}));
      });
    }, true);
    form.addEventListener('reset', () => {
      for (const key of Object.keys(summary)) summary[key] = 0;
      lastClick = lastPoint = lastStep = lastKey = lastGap = undefined;
      if (consent) consent.checked = false;
    });
  }
  form.addEventListener("formdata", event => {
    event.formData.set("motionpick_interaction", JSON.stringify(summary));
  });
}
})();
