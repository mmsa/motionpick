"""Local, observed form study. Run python -m motionpick.study --help."""
import argparse
import json
import os
import re
import uuid
from pathlib import Path

from .interaction import assess_interaction

ROOT = Path(__file__).parent
PAGE = """<!doctype html><meta charset="utf-8"><title>MotionPick study</title>
<style>
body{font:18px/1.5 system-ui;background:#eef5f5;color:#123646;margin:5vh auto;max-width:620px}
main{background:white;padding:32px;border-radius:18px}
h1{margin:0} label{display:block;margin:14px 0}
input,button{font:inherit;padding:8px;border:1px solid #799;border-radius:6px}
input[type=text]{display:block;width:94%} button{background:#075f61;color:white;padding:10px 20px}
</style>
<main><div id="intro"><h1>MotionPick form study</h1>
<p>Complete a fictional workshop booking. Use only the supplied details.
The observer will see you complete the task. We save aggregate click, mouse and
typing counts, a prediction, a study code and operator type locally for evaluation.
No entered text or raw movements are saved in the study files.</p>
<p>Participation is optional. Close this window before submitting to stop.
Ask the observer to remove your record using the receipt.</p>
<button id="begin">Agree and start</button></div>
<section hidden><h1>Book a workshop</h1>
<p>Book the afternoon session for Alex Carter, organisation River Street Studio.
Request a reminder. Use only these fictional details.</p>
<form autocomplete="off" onsubmit="return false">
<label>Full name<input type="text" required></label>
<label>Organisation<input type="text" required></label>
<label><input type="radio" name="slot" required> Morning</label>
<label><input type="radio" name="slot"> Afternoon</label>
<label><input type="checkbox"> Send a reminder</label>
<button>Book workshop</button><p role="alert"></p></form></section></main>
<script>
const form = document.querySelector('form');
document.querySelector('#begin').onclick = () => {
  document.querySelector('#intro').hidden = true;
  document.querySelector('section').hidden = false;
};
form.addEventListener('submit', event => {
  event.preventDefault();
  const [name, org, , pm, reminder] = form.elements;
  if (name.value.trim().toLowerCase() !== 'alex carter' ||
      org.value.trim().toLowerCase() !== 'river street studio' ||
      !pm.checked || !reminder.checked) {
    form.querySelector('p').textContent = 'Check the details against the instructions.';
    return;
  }
  window.result = JSON.parse(new FormData(form).get('motionpick_interaction'));
  document.querySelector('main').textContent = 'Task complete. Thank you.';
});
</script>"""


def open_task(page):
    client = '\n'.join((ROOT / file).read_text(encoding='utf8')
                       for file in ('assessment.cjs', 'interaction.js'))
    page.set_content(PAGE + '<script data-form="form">' + client + '</script>')


def agent_turn(page, instruction):
    op, name, *values = json.loads(instruction)
    if op == 'click' and not values:
        page.get_by_text(name, exact=True).click(timeout=3000)
    elif op == 'fill' and len(values) == 1:
        page.get_by_label(name, exact=True).fill(values[0], timeout=3000)
    else:
        raise ValueError('Expected ["click", "text"] or ["fill", "label", "value"]')


def save(folder, group, mode, counters):
    assessment = assess_interaction(counters)
    if not assessment['signals']:
        raise ValueError('Missing or malformed observation')
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    ident = uuid.uuid4().hex
    record = dict(id=ident, task='workshop-v1', consent='local-v1',
                  interface=mode, assessment=assessment)
    human = mode == 'human'
    label = dict(id=ident, operator_group=group, label='human' if human else 'agent',
                 evidence='observed_person' if human else 'controlled_agent')
    for file, row in [('records.jsonl', record), ('labels.jsonl', label)]:
        with (folder / file).open('a', encoding='utf8') as stream:
            print(json.dumps(row), file=stream)
    return ident


def main():
    from playwright.sync_api import sync_playwright

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['human', 'agent'])
    parser.add_argument('group', help='Stable pseudonym per person or AI family')
    parser.add_argument('--out', type=Path, default=Path.home() / '.motionpick-study')
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,60}', args.group):
        parser.error('Use a pseudonym with letters, numbers, underscore or dash')
    if args.mode == 'agent' and input('Supervisor: controlled AI only? Type YES: ') != 'YES':
        return
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=args.mode == 'agent',
                                     executable_path=os.getenv('STUDY_CHROMIUM'))
        page = browser.new_page(offline=True)
        open_task(page)
        if args.mode == 'agent':
            for _ in range(20):
                if page.evaluate('Boolean(window.result)'):
                    break
                print(page.locator('body').aria_snapshot(), flush=True)
                agent_turn(page, input('Action JSON: '))
        elif not page.evaluate('Boolean(window.result)'):
            page.wait_for_function('Boolean(window.result)', timeout=600000)
        counters = page.evaluate('window.result')
        browser.close()
    if not counters:
        raise SystemExit('Task incomplete. No record saved.')
    if args.mode == 'human' and input('Observer: witnessed consent and unaided human completion? Type YES: ') != 'YES':
        return
    print('Receipt:', save(args.out, args.group, args.mode, counters))


if __name__ == '__main__':
    main()
