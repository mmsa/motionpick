// Attach once to explicitly enabled forms. Keep only adjacent-event state in memory.
for (const form of document.querySelectorAll("form[data-motionpick]")) {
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
    if (!event.target.matches("textarea[data-motionpick-rhythm],input[type=text][data-motionpick-rhythm]") ||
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
  form.addEventListener("formdata", event => {
    event.formData.set("motionpick_interaction", JSON.stringify(summary));
  });
}
