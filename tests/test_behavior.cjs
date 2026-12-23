const test = require('node:test');
const assert = require('node:assert/strict');
const base = require('../motionpick/assessment.cjs');
const {assessBehavior,trackBehavior} = require('../motionpick/behavior.js');
const form = new EventTarget();
const read = trackBehavior(form);
const initial = read();
const assess = (features={}, counters={}) => assessBehavior(base({
  clicks:6,fastClicks:0,moves:0,repeatedSteps:0,keys:25,regularKeys:25,...counters
}), {...initial,...features});
test('low coverage and ordinary click speed do not decide a verdict', () => {
  assert.equal(assess().verdict,'inconclusive');
  assert.equal(assess({transitions:3,sparse:3}).verdict,'inconclusive');
  assert.equal(assess({transitions:6,sparse:6},{keys:0,regularKeys:0}).verdict,'inconclusive');
  assert.equal(assess({holds:23,shortHolds:23}).verdict,'inconclusive');
});
test('mouse discontinuity plus regular keys supports automation', () => {
  for (const feature of ['sparse','jumps'])
    assert.equal(assess({transitions:6,[feature]:5}).verdict,'agent_like');
});
test('trajectory and keyboard evidence must agree', () => {
  const path = {segments:60,turns:10,accelerations:16,pauses:2};
  assert.equal(assess(path,{moves:65,regularKeys:5}).verdict,'human_like');
  assert.equal(assess(path,{moves:65}).verdict,'inconclusive');
});
test('touch and pen do not contribute mouse transitions, reset empties counters', () => {
  for (const pointerType of ['touch','pen','mouse']) {
    for(let i=0;i<6;i++) form.dispatchEvent(Object.assign(new Event('pointerdown'),
      {pointerType,clientX:i*80,clientY:100,button:0}));
    assert.equal(read().sparse,pointerType==='mouse'?5:0);
  }
  form.dispatchEvent(new Event('reset'));
  assert.deepEqual(read(),initial);
});

// Observed demo totals, with representative counts inside the displayed pattern bands.
const demo = {clicks:7,keys:80,regularKeys:8,moves:4};
const sparseDemo = {transitions:5,sparse:5,pauses:3};
test('direct clicks remain agent-like with or without a straight movement burst', () => {
  for (const [features,counters] of [
    [sparseDemo,demo],
    [{transitions:5,sparse:4,segments:42,turns:1,accelerations:12,pauses:2},
      {...demo,moves:46,repeatedSteps:40}],
    [{transitions:5,sparse:4,segments:198,turns:1,accelerations:71,pauses:3},
      {...demo,moves:204,repeatedSteps:199}]
  ]) {
    const result = assess(features,counters);
    assert.equal(result.verdict,'agent_like');
    assert.equal(result.score,4);
    assert.match(result.justification,/Sparse movement/);
    assert.equal(result.version,'interaction-v2.2-experimental');
  }
});
test('missing input, recorded holds and ordinary paths do not trigger the direct-click rule', () => {
  for (const [features,counters] of [
    [{sparse:3},{}], [{holds:60},{}], [{corrections:1},{}],
    [{},{moves:0}], [{},{clicks:4}], [{},{keys:11}],
    [{segments:42,turns:6},{moves:46,repeatedSteps:40}],
    [{segments:42,turns:1},{moves:46,repeatedSteps:5}]
  ]) assert.equal(assess({...sparseDemo,...features},{...demo,...counters}).verdict,'inconclusive');
});

// Local browser replay with curved motion and ordinary automated text entry.
const curved = {transitions:7,segments:108,turns:13,accelerations:57,pauses:3,
  typingGaps:84,rapidGaps:82};
const replay = {clicks:8,fastClicks:1,moves:118,repeatedSteps:3,keys:80,regularKeys:20};
test('rapid unpaired typing is detected even with a curved path', () => {
  const result = assess(curved,replay);
  assert.equal(result.verdict,'agent_like');
  assert.equal(result.score,4);
  assert.deepEqual(result.weights,{timing:0,typing:4,mouse:0});
  assert.match(result.justification,/rapid typing/);
});
test('zero holds alone, slower input, paired keys and short samples are insufficient', () => {
  for (const [features,counters] of [
    [{rapidGaps:0},{}], [{rapidGaps:58},{}], [{holds:70},{}],
    [{typingGaps:39,rapidGaps:39},{keys:37}], [{transitions:3},{}],
    [{},{clicks:4}], [{typingGaps:0,rapidGaps:0},{keys:0,regularKeys:0}]
  ]) assert.notEqual(assess({...curved,...features},{...replay,...counters}).verdict,'agent_like');
});
test('timing counts exclude focus changes, composition, shortcuts and resets', () => {
  const target = new EventTarget();
  target.matches = () => true;
  const snapshot = trackBehavior(target);
  function key(timeStamp, props={}) {
    const e = Object.assign(new Event('keydown'),{key:'a',code:'',...props});
    Object.defineProperty(e,'timeStamp',{value:timeStamp});
    target.dispatchEvent(e);
  }
  key(0); key(35); key(71);
  key(80,{isComposing:true}); key(90);
  key(95,{ctrlKey:true}); key(100);
  target.dispatchEvent(new Event('focusout'));
  key(110); key(1110);
  assert.deepEqual(snapshot(),{...initial,typingGaps:2,rapidGaps:1});
  target.dispatchEvent(new Event('reset'));
  key(1120);
  assert.deepEqual(snapshot(),initial);
});
