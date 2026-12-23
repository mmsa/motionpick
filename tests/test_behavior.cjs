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
    assert.equal(result.version,'interaction-v2.1-experimental');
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
