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
