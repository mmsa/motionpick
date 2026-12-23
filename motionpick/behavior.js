// Experimental, local-only features. Keep the v1 submission schema unchanged.
function trackBehavior(form) {
  const zero = () => ({transitions:0, sparse:0, jumps:0, segments:0, turns:0,
    accelerations:0, pauses:0, holds:0, shortHolds:0, corrections:0, typingGaps:0, rapidGaps:0});
  let counts = zero(), lastTyped, point, vector, down, steps = 0, jumped = false;
  const pressed = new Map();
  const clearPath = () => { point = vector = undefined; };
  const clearMouse = () => { clearPath(); down = undefined; steps = 0; jumped = false; };
  const distance = (a,b) => Math.hypot(a.clientX-b.x, a.clientY-b.y);
  const position = e => ({x:e.clientX, y:e.clientY, time:e.timeStamp});

  form.addEventListener('pointerdown', e => {
    if (e.pointerType !== 'mouse' || e.button !== 0) return clearMouse();
    if (down && distance(e,down) >= 40) {
      counts.transitions++;
      if (steps <= 1) counts.sparse++;
      if (jumped) counts.jumps++;
    }
    down = point = position(e);
    vector = undefined;
    steps = 0;
    jumped = false;
  });
  form.addEventListener('pointerleave', clearPath);
  form.addEventListener('pointercancel', clearMouse);
  form.addEventListener('pointermove', e => {
    if (e.pointerType !== 'mouse') return clearMouse();
    const prev = point;
    point = position(e);
    if (!prev) return;
    const length = distance(e,prev), dt = point.time-prev.time;
    if (!length) return;
    steps++;
    if (dt > 180) {
      counts.pauses++;
      vector = undefined;
      return;
    }
    if (length >= 100 && dt <= 16) jumped = true;
    const next = {x:(point.x-prev.x)/length, y:(point.y-prev.y)/length,
      speed:length/Math.max(dt,1)};
    if (vector) {
      counts.segments++;
      if (next.x*vector.x + next.y*vector.y < 0.98) counts.turns++;
      if (Math.abs(next.speed-vector.speed) > 0.3*Math.max(next.speed,vector.speed))
        counts.accelerations++;
    }
    vector = next;
  });

  form.addEventListener('keydown', e => {
    if (!e.target.matches('input[type=text],textarea,input:not([type]),input[type=email],input[type=search]') ||
        e.repeat || e.isComposing || e.ctrlKey || e.altKey || e.metaKey) {
      lastTyped = undefined;
      return;
    }
    // Measure cadence even when the browser omits a physical key code.
    if (e.key.length === 1 || e.key === 'Unidentified' || !e.key) {
      const gap = e.timeStamp - lastTyped;
      if (gap >= 0 && gap < 1000) {
        counts.typingGaps++;
        if (gap <= 35) counts.rapidGaps++;
      }
      lastTyped = e.timeStamp;
    } else lastTyped = undefined;
    if (e.key === 'Backspace' || e.key === 'Delete') counts.corrections++;
    if (e.key.length === 1 && e.code) pressed.set(e.code,e.timeStamp);
  });
  form.addEventListener('keyup', e => {
    if (!pressed.has(e.code)) return;
    counts.holds++;
    if (e.timeStamp-pressed.get(e.code) <= 8) counts.shortHolds++;
    pressed.delete(e.code);
  });
  const clearKeys = () => { pressed.clear(); lastTyped = undefined; };
  form.addEventListener('focusout', clearKeys);
  form.addEventListener('reset', () => { counts = zero(); clearKeys(); clearMouse(); });
  return () => ({...counts});
}

function assessBehavior(base, features) {
  const {clicks, moves, keys} = base.signals;
  const {transitions, sparse, jumps, segments, accelerations, turns, pauses,
    holds, shortHolds, corrections} = features;
  // Positive weights favor automation. Correlated measurements share one vote.
  const timing = clicks.pattern === 'repetitive' ? 1 : 0;
  const brief = holds >= 12 && shortHolds >= holds*0.9;
  const sparsePath = transitions >= 4 && sparse >= transitions*0.8;
  const discontinuous = sparsePath || (transitions >= 4 && jumps >= transitions*0.8);
  // A single straight run can inflate movement coverage between otherwise isolated clicks.
  const isolated = segments === 0 && moves.total > 0 && moves.total < moves.minimum;
  const straight = segments >= 24 && turns <= segments*0.05 &&
    (moves.pattern === 'mixed' || moves.pattern === 'repetitive');
  const directInput = sparsePath && (isolated || straight) && clicks.total >= clicks.minimum &&
    keys.total >= keys.minimum && holds === 0 && corrections === 0;
  // A sustained burst without paired releases outweighs a smooth pointer path.
  const {typingGaps, rapidGaps} = features;
  const rapidInput = !directInput && holds === 0 && keys.total >= 40 &&
    typingGaps >= 40 && rapidGaps >= typingGaps*0.7 &&
    clicks.total >= clicks.minimum && transitions >= 4;
  // Count this combination once. Keydown cadence alone cannot offset it.
  const typing = rapidInput ? 4 : directInput ? 0 : keys.pattern === 'repetitive' || brief ? 3 :
    keys.pattern === 'varied' ? (corrections || (holds >= 12 && shortHolds <= holds/4) ? -3 : -2) : 0;
  const varied = segments >= 24 && turns >= segments*0.1 && accelerations >= segments*0.15;
  const mouse = rapidInput ? 0 : directInput ? 4 : moves.pattern === 'repetitive' ? 3 : discontinuous ? 2 :
    varied && moves.pattern === 'varied' ? (pauses ? -3 : -2) : 0;
  const score = timing + typing + mouse;
  const verdict = score >= 4 ? 'agent_like' : score <= -4 && !timing ? 'human_like' : 'inconclusive';
  const justification = verdict === 'agent_like'
    ? rapidInput
      ? 'Sustained rapid typing without recorded key holds across multiple mouse transitions suggests automation.'
      : directInput
      ? 'Sparse movement between clicks, ' + (isolated ? 'no continuous mouse path' : 'mostly straight repeated steps') +
        ' and typing without recorded key holds suggest automation.'
      : [typing > 0 && (brief ? 'Very short key holds' : 'Repetitive typing intervals'),
       mouse > 0 && (mouse === 3 ? 'repeated mouse steps' : 'sparse movement or jumps between mouse clicks'),
       timing && 'rapid clicks'].filter(Boolean).join(' and ') + ' suggest automation.'
    : verdict === 'human_like' ? 'Typing rhythm varied, and the mouse changed direction and speed.'
    : typing * mouse < 0 || (timing && (typing < 0 || mouse < 0))
      ? 'The measured patterns point in different directions.'
      : 'Too little supporting evidence across input types. Missing input alone is neutral.';
  return {version:'interaction-v2.2-experimental', verdict, justification, signals:base.signals,
    features, weights:{timing, typing, mouse}, score};
}
if (typeof module !== 'undefined' && module.exports) module.exports = {trackBehavior, assessBehavior};
