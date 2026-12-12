// This page deliberately has no telemetry endpoint. The reference field has no name.
const el = id => document.getElementById(id);
const metrics = ["First click or edit (ms)", "Clicks", "Typing intervals", "Median typing interval (ms)",
                 "Typing interval spread, middle 50% (ms)", "Time to submit (ms)"];
const phases = [];
let phase;
const roundTime = n => Math.round(n / 10) * 10;

function beginPhase() {
  phase = {start: performance.now(), first: null, clicks: 0, lastKey: null, gaps: []};
}
function firstAction() {
  if (phase.first === null) phase.first = roundTime(performance.now() - phase.start);
}
el("start").onclick = () => {
  el("start").hidden = true;
  el("task").hidden = false;
  el("feedback").textContent = "Enter the reference: sample north";
  beginPhase();
};
el("task").addEventListener("click", e => {
  if (e.detail > 0) { firstAction(); phase.clicks++; }
});
el("sample").addEventListener("input", firstAction);
el("sample").addEventListener("blur", () => { if (phase) phase.lastKey = null; });
el("sample").addEventListener("keydown", e => {
  if (e.repeat || e.isComposing || e.ctrlKey || e.metaKey || e.altKey) {
    phase.lastKey = null;
    return;
  }
  if (phase.lastKey !== null) phase.gaps.push(e.timeStamp - phase.lastKey);
  phase.lastKey = e.timeStamp;
});
function summarize() {
  const gaps = phase.gaps.sort((a,b) => a-b);
  function quantile(q) {
    const i = (gaps.length-1)*q, lo = Math.floor(i);
    return gaps[lo] + (gaps[Math.ceil(i)]-gaps[lo])*(i-lo);
  }
  return [phase.first, phase.clicks, gaps.length, gaps.length ? roundTime(quantile(.5)) : null,
          gaps.length >= 4 ? roundTime(quantile(.75)-quantile(.25)) : null,
          roundTime(performance.now()-phase.start)];
}
function rhythmVerdict(before, after) {
  const [, , beforeCount, beforeMedian, beforeSpread] = before;
  const [, , afterCount, afterMedian, afterSpread] = after;
  if ([beforeMedian, afterMedian, beforeSpread, afterSpread].some(v => v === null) ||
      Math.min(beforeCount, afterCount) < 8 || Math.min(beforeMedian, afterMedian) <= 0) {
    return ["Not enough data", "Both entries need at least eight measurable typing intervals and a positive median."];
  }
  const shift = Math.abs(afterMedian - beforeMedian);
  if (shift <= 10 && Math.max(beforeSpread, afterSpread) <= 10) {
    return ["Likely agent", "Typing was highly regular in both entries and the median changed by at most 10 ms."];
  }
  if (shift >= Math.max(30, beforeMedian * 0.25) && Math.min(beforeSpread, afterSpread) >= 20) {
    return ["Likely human", "Typing varied within both entries and the median shifted substantially after the error."];
  }
  return ["Not enough data", "There were enough intervals to measure, but the change in rhythm was inconclusive."];
}
// Inference for the bundled binary logistic model with numeric tree splits.
function pilotScore(learner, before, after) {
  const delta = after.map((value, i) =>
    value === null || before[i] === null ? null : value - before[i]);
  const features = [...before, ...after, ...delta];
  const base = Number(String(learner.learner_model_param.base_score).replace(/[\[\]]/g, ""));
  let margin = Math.log(base / (1 - base));
  for (const tree of learner.gradient_booster.model.trees) {
    let node = 0;
    while (tree.left_children[node] !== -1) {
      const value = features[tree.split_indices[node]];
      const left = value === null ? tree.default_left[node] : Math.fround(value) < tree.split_conditions[node];
      node = left ? tree.left_children[node] : tree.right_children[node];
    }
    margin += tree.split_conditions[node];
  }
  return 1 / (1 + Math.exp(-margin));
}
function showResults() {
  const table = document.createElement("table");
  function row(items, tag) {
    const tr = table.insertRow();
    for (const item of items) {
      const cell = document.createElement(tag);
      cell.textContent = item ?? "—";
      tr.append(cell);
    }
  }
  let baseline;
  try {
    const parsed = JSON.parse(decodeURIComponent(location.hash.slice(1)));
    if (Array.isArray(parsed) && parsed.length === 2 && parsed.every(p =>
      Array.isArray(p) && p.length === metrics.length && p.every(v =>
        v === null || (Number.isSafeInteger(v) && v >= 0)))) baseline = parsed;
  } catch {}
  row(["Measure","Your initial entry","Your correction",...(baseline ? ["Prior initial entry","Prior correction"] : [])],"th");
  metrics.forEach((label,i) => row([label, phases[0][i], phases[1][i],
                                    ...(baseline ? [baseline[0][i],baseline[1][i]] : [])],"td"));
  el("results").append(table);
  const [label, explanation] = rhythmVerdict(...phases);
  let modelVerdict = "Unavailable";
  if (typeof reactionModel !== "undefined") {
    const score = pilotScore(reactionModel.learner, ...phases);
    modelVerdict = (score >= 0.5 ? "Likely agent" : "Likely human") + " (agent score " + score.toFixed(3) + ")";
  }
  el("model-verdict").textContent = modelVerdict;
  el("verdict").textContent = label;
  el("reason").textContent = explanation;
  if (baseline) el("prior-verdict").textContent = "Prior trial: " + rhythmVerdict(...baseline)[0] + ".";
  const trial = {task: "reaction-v1", run_id: crypto.randomUUID(), phases};
  const filename = "motionpick-" + trial.run_id + ".json";
  function download(blob) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  el("export").onclick = () => download(new Blob([JSON.stringify(trial)], {type: "application/json"}));
  const consent = el("consent");
  const share = el("share");
  consent.checked = false;
  share.disabled = true;
  consent.onchange = () => { share.disabled = !consent.checked; };
  let saved = false;
  const hosted = document.body.hasAttribute("data-research-collector");
  share.onclick = async () => {
    if (!consent.checked || saved) return;
    if (hosted) {
      const status = el("share-status");
      consent.disabled = share.disabled = true;
      status.textContent = "Saving…";
      try {
        const response = await fetch("/api/contribute", {
          method: "POST", credentials: "omit", referrerPolicy: "no-referrer",
          body: new URLSearchParams({agreement: "human-v1", summary: JSON.stringify({
            ...trial, consent: "model-training-evaluation-v1"
          })})
        });
        if (response.status !== 201) throw new Error("Save failed");
        saved = true;
        status.textContent = "Saved privately. Your record: contributions/" + trial.run_id + ".json";
      } catch {
        status.textContent = "Could not confirm the save. Your trial ID is " + trial.run_id + ".";
        consent.disabled = false;
        share.disabled = !consent.checked;
      }
      return;
    }
    const contribution = {...trial, operator_self_report: "human", consent: "xgboost-training-evaluation-v1"};
    const file = new File([JSON.stringify(contribution)], filename, {type: "application/json"});
    const status = el("share-status");
    if (navigator.canShare?.({files: [file]})) {
      try {
        await navigator.share({files: [file], title: "MotionPick timing summary"});
        status.textContent = "Share dialog finished.";
        return;
      } catch (error) {
        if (error.name === "AbortError") {
          status.textContent = "Sharing canceled.";
          return;
        }
      }
    }
    download(file);
    status.textContent = "Attach the downloaded JSON file in a reply to the person who invited you. Downloading alone keeps it on your device.";
  };
  el("report").hidden = false;
  el("next").href = "/reaction#" + encodeURIComponent(JSON.stringify(phases));
  el("next").onclick = e => { e.preventDefault(); location.replace(el("next").href); location.reload(); };
}
el("task").addEventListener("submit", e => {
  e.preventDefault();
  const initial = phases.length === 0;
  const expected = initial ? "sample north" : "sample south";
  // Transient local validation only. Never retain or submit the field value.
  if (el("sample").value.trim().toLowerCase() !== expected) {
    el("feedback").textContent = "Please enter the sample reference exactly: " + expected;
    return;
  }
  phases.push(summarize());
  el("sample").value = "";
  if (initial) {
    el("feedback").textContent = "Reference expired. Enter the replacement: sample south";
    beginPhase();
  } else {
    phase = null;
    el("task").hidden = true;
    showResults();
  }
});
