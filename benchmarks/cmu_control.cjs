// Usage: node benchmarks/cmu_control.cjs /path/to/DSL-StrongPasswordData.csv
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const crypto = require('node:crypto');
const assert = require('node:assert/strict');

const csv = fs.readFileSync(process.argv[2]);
assert.equal(crypto.createHash('md5').update(csv).digest('hex'), '470235f96568f28f9ea0da62234ec857');
const lines = csv.toString().trim().split(/\r?\n/);
const header = lines.shift().split(',');
const columns = header.flatMap((name, i) => name.startsWith('DD.') ? [i] : []);
assert.equal(header[columns.at(-1)], 'DD.l.Return');

// Run the shipped browser functions; the mock only supplies unused UI hooks.
const ctx = vm.createContext({document:{getElementById:()=>({addEventListener(){}})},
                              performance:{now:()=>0}});
vm.runInContext(fs.readFileSync(path.join(__dirname,'../motionpick/reaction.js'),'utf8'), ctx);
const summarizeGaps = vm.runInContext('gaps => { phase = {gaps, first:null, clicks:0, start:0}; return summarize(); }',ctx);
const sessions = new Map();
for (const line of lines) {
  const row = line.split(',');
  const key = row[0] + ':' + row[1];
  if (!sessions.has(key)) sessions.set(key, new Map());
  const entries = sessions.get(key);
  const rep = Number(row[2]);
  assert(!entries.has(rep));
  entries.set(rep, columns.map(i => Number(row[i])*1000));
}
assert.equal(sessions.size, 408);
for (const includeReturn of [false,true]) {
  const counts = {}, reasons = {};
  const agentSubjects = new Set();
  for (const [key, entries] of sessions) {
    assert.equal(entries.size, 50);
    function phaseFor(rep) {
      const gaps = entries.get(rep);
      return summarizeGaps(includeReturn ? gaps.slice() : gaps.slice(0,-1));
    }
    for (let rep=1; rep<=50; rep+=2) {
      const [label, reason] = ctx.rhythmVerdict(phaseFor(rep),phaseFor(rep+1));
      counts[label] = (counts[label] || 0)+1;
      reasons[reason] = (reasons[reason] || 0)+1;
      if (label === 'Likely agent') agentSubjects.add(key.split(':')[0]);
    }
  }
  console.log(JSON.stringify({includeReturn,counts,reasons,agentSubjects:agentSubjects.size}));
}
