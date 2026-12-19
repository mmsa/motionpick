# MotionPick observed pilot

Start with one observed, consenting adult and one controlled AI session to check
the procedure. This is a feasibility test. Do not train or change access rules
from these runs. The short form may leave too little evidence for a verdict.

## Install once

From this checkout on a desktop with Python 3.10 or newer, run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install Pillow 'playwright>=1.49,<2'
python -m playwright install chromium
STUDY_BROWSER_TEST=1 python -m unittest discover -s tests -p test_study.py -v
```

The scripted browser check writes no study observations. Use a private local
account. Keep the same checkout, browser version and task for both groups.
Choose the operators before seeing results. Log failed and abandoned attempts
separately as totals. The report only measures completed, verified sessions.

## Observed people

```sh
python -m motionpick.study human p001
```

Use a new pseudonym per person, reusing it for repeats. Let the participant
read the notice, opt in and complete the fictional booking naturally. Do not
coach their mouse or typing. Watch the entire task. After submission the
observer types YES in the terminal only if they witnessed voluntary, unaided
completion. Otherwise decline. Closing early saves nothing. Give the participant
their receipt. To withdraw, remove its ID from both local files before analysis.

## Controlled AI

```sh
python -m motionpick.study agent family01
```

Use one stable code per model family. This is an interactive adapter for an
existing AI agent with terminal access. It does not call a model on its own.
The supervisor confirms the controlled setup. Give the agent the following task.

> Complete the fictional workshop booking using the instructions in the browser
> snapshot. Proceed through the study notice as a controlled test agent.
> At each Action JSON prompt enter a single JSON array. Use ["click","visible text"]
> or ["fill","field label","value"]. Use exact labels. Stop at the receipt.

Only the model chooses actions. Do not supply answers, replay scripts or count
operator interventions as agent sessions. Stop an invalid run before submission.
Keep model and tool versions separately. Headless click/fill differs from
manual browser use. This tests the specific agent interface, not AI in general.
In particular, fill can produce no key intervals. Never treat missing signals as
proof of automation. The labels rely on supervision, not automatic attestation.

## Review

```sh
python -m motionpick.pilot ~/.motionpick-study/records.jsonl ~/.motionpick-study/labels.jsonl
```

The local files contain the receipt, task and consent versions, input mode,
aggregate counts and assessment, plus a separate label and operator code.
Keep both private. Exclude interface, IDs and labels from model inputs. Only
the first verified run per person or family counts. Review inconclusive counts
and coverage before interpreting false positives or agent recall. A null rate
means no verified examples for that class. Keep the pilot separate from future
holdout tests. No data goes to FewSeconds or the public collector.
