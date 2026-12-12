// Read phase pairs on stdin and evaluate the actual local diagnostic rule.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ctx = vm.createContext({document: {getElementById: () => ({addEventListener() {}})}});
vm.runInContext(fs.readFileSync(path.join(__dirname, '../motionpick/reaction.js'), 'utf8'), ctx);
const names = {'Highly regular timing':'agent','Rhythm changed':'human','Inconclusive':'inconclusive','Not enough data':'inconclusive'};
const runs = JSON.parse(fs.readFileSync(0, 'utf8'));
console.log(JSON.stringify(runs.map(pair => names[ctx.rhythmVerdict(...pair)[0]])));
