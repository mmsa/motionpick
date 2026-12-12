const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

class Form extends EventTarget {}
const form = new Form();
const window = {};
let now = 0;
vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../motionpick/correction.js'), 'utf8'), {
  window, HTMLFormElement: Form, performance: {now: () => now},
  document: {currentScript: {dataset: {form: '#signup'}}, querySelector: () => form}
});
function payload() {
  const event = Object.assign(new Event('formdata'), {formData: new Map()});
  form.dispatchEvent(event);
  return event.formData.get('motionpick_correction');
}
assert.equal(payload(), undefined);
now = 100;
form.dispatchEvent(new Event('submit'));
now = 500;
window.MotionPick.markError(form);
now = 800;
form.dispatchEvent(new Event('submit'));
assert.deepEqual(JSON.parse(payload()), [[null,0,0,null,null,100],[null,0,0,null,null,300]]);
window.MotionPick.markError(form);
now = 900;
assert.deepEqual(JSON.parse(payload())[0], [null,0,0,null,null,300]);
form.dispatchEvent(new Event('reset'));
assert.equal(payload(), undefined);
