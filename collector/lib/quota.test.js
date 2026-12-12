import assert from 'node:assert/strict';
import {appKey, reserve} from './quota.js';
const state = {total:0,apps:{}};
const t = Date.UTC(2026,11,12);
for(let minute=0; minute<6; minute++){
  for(let i=0;i<5;i++) assert.equal(reserve(state,'a',t+60000*minute),0);
  assert.ok(reserve(state,'a',t+60000*minute)>0);
}
assert.ok(reserve(state,'a',t+60000*10)>0);
assert.equal(reserve(state,'b',t),0);
assert.equal(reserve(state,'a',t+86400000),0);
state.total=500;
assert.ok(reserve(state,'new',t)>0);
assert.equal(state.total,500);
assert.equal(appKey('null'),appKey(null));
