// Advisory comparison on this tab. Only the count leaves the browser.
for (const form of document.querySelectorAll("form[data-motionpick-repeat]")) {
  const field = form.querySelector("[data-repeat-message]");
  const output = form.querySelector('[name="semantic_matches"]');
  const status = form.querySelector("[data-semantic-status]");
  let busy = false;
  let model;

  async function compare(text) {
    await tf.setBackend("cpu");
    model ??= use.load({modelUrl:"/encoder/model.json", vocabUrl:"/encoder/vocab.json"});
    const tensor = await (await model).embed([text]);
    let vector;
    try { vector = Array.from(await tensor.data()); }
    finally { tensor.dispose(); }
    const norm = Math.hypot(...vector);
    if (!Number.isFinite(norm) || norm === 0) return;
    vector = vector.map(value => value / norm);
    const now = Date.now();
    const key = "motionpick.semantic.use-lite.v1";
    const history = JSON.parse(sessionStorage.getItem(key) || "[]")
      .filter(item => item.time > now - 60000 && item.vector.length === vector.length);
    const similar = history.filter(item =>
      item.vector.reduce((dot, value, i) => dot + value * vector[i], 0) >= 0.55);
    history.push({time: now, vector});
    sessionStorage.setItem(key, JSON.stringify(history.slice(-32)));
    output.value = String(similar.length);
  }

  form.addEventListener("submit", async event => {
    if (!field.value.trim() || !window.tf || !window.use) return;
    event.preventDefault();
    if (busy) return;
    busy = true;
    field.readOnly = true;
    status.textContent = "Comparing meaning on this device…";
    try { await compare(field.value); }
    catch { output.value = ""; }
    finally { HTMLFormElement.prototype.submit.call(form); }
  });
}
