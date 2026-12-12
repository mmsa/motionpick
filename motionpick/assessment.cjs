// Shared by the browser client and the private contribution receiver.
function assessInteraction(counters) {
  const specs = [
    ['clicks', 'fastClicks', 5],
    ['moves', 'repeatedSteps', 24],
    ['keys', 'regularKeys', 12]
  ];
  const signals = {};
  const agent = [], human = [];
  for (const [name, unusual, minimum] of specs) {
    const total = counters?.[name], count = counters?.[unusual];
    if (!Number.isInteger(total) || !Number.isInteger(count) ||
        count < 0 || count > total || total > 65535) throw new TypeError('Invalid aggregate');
    let pattern = 'insufficient';
    if (total >= minimum) {
      pattern = count * 10 >= total * 9 ? 'repetitive' : count * 2 <= total ? 'varied' : 'mixed';
      if (pattern === 'repetitive') agent.push(name);
      if (pattern === 'varied') human.push(name);
    }
    signals[name] = {total, unusual: count, minimum, pattern};
  }
  let verdict = 'inconclusive';
  let justification = 'Insufficient or conflicting evidence across interaction types.';
  if (agent.length >= 2) {
    verdict = 'agent_like';
    justification = 'At least 90% of sampled events met the regularity or rapid-click rule for: ' + agent.join(', ') + '.';
  } else if (!agent.length && human.length >= 2) {
    verdict = 'human_like';
    justification = 'At most half of sampled events met the regularity or rapid-click rule for: ' + human.join(', ') + '.';
  }
  return {version: 'interaction-v1', verdict, justification, signals};
}
if (typeof module !== 'undefined' && module.exports) module.exports = assessInteraction;
