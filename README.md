# MotionPick

**[Try the interactive demo →](https://fewseconds.app/motionpick/demo)** Fill out a sample workshop form to see live interaction counts, an experimental verdict and the JSON output. All entries and measurements stay in your browser.

MotionPick is a Python library for protecting form submissions and studying how people and browser agents respond to the same interface. Its submission gate can accept a request, present a single-use visual CAPTCHA, or ask the caller to retry later. Its experimental correction task measures what happens when a form reports an error. The task and its classifiers run as diagnostics and have no effect on access. The correction task and optional sharing flow are included in the Python package.

## Assess ordinary submissions

The ordinary-form assessment reports a pattern and leaves submission decisions to your application. It never blocks a submission on its own. To use the experimental browser scoring in 0.7.3, run `python -m motionpick.assets static` and load the generated file.

```html
<script defer src="/static/motionpick-assess.js" data-form="#signup" data-scoring="v2"></script>
```

For the original v1 scoring with optional research sharing, load this client on a page with an existing form. It measures ordinary clicks, pointer movements and typing intervals while the visitor uses the app. No correction task is needed.

```html
<script defer src="https://motionpick-correction-trial.vercel.app/client/0.6.0/assess.js"
        data-form="#signup" data-research-sharing="true"></script>
```

```js
document.querySelector("#signup").addEventListener("motionpick:assessment", event => {
  const {verdict, justification, signals} = event.detail;
  console.log(verdict, justification, signals);
});
```

Native submit and `requestSubmit()` emit the event. For a snapshot, call `MotionPick.assess(form)`. On a native form POST or `new FormData(form)`, Flask apps can also call `motionpick.interaction.assess_interaction(request.form.get("motionpick_interaction"))`. The result includes a version, a verdict, an explanation and counts per signal.

This first version is a diagnostic heuristic. Two sufficiently sampled repetitive signals yield `agent_like`; two varied signals and no repetitive signal yield `human_like`; other cases yield `inconclusive`. These labels describe observed patterns and do not establish identity. Developers can validate the heuristic on labeled traffic from their own application.

The research attribute enables an unchecked visitor consent box. On an opted-in submission the service recomputes the assessment and saves it with the six aggregate counters, consent version, random submission ID and `ground_truth: null` in the private `interactions/` folder. Assign independently verified labels before supervised training. To keep timing data within your own app, omit the research attribute. For self-hosted JS run `python -m motionpick.assets static` and use `/static/motionpick-assess.js`. No typed characters, field values, key names or raw pointer paths are included in research records.

## Reddit developer pilot

[Join the ordinary-form pilot](https://github.com/mmsa/motionpick/issues/new?template=pilot.yml). Try the assessment on an existing form in diagnostics-only mode. You can start with local results and omit the research-sharing attribute. The host form continues to work when a research contribution fails or hits a quota.

**Validation status:** Zero independently verified people on ordinary forms so far. The false-positive rate is unknown. Correction-task trials and synthetic fixtures are excluded.

### Measure false positives on your own form

Freeze the client version and choose the sessions to evaluate before inspecting verdicts. For example, separately observe a consenting colleague using the real form as usual, or identify a session from your own controlled agent runner. Authentication alone does not verify the operator. Use independent ground truth for a subset, leave the rest unlabeled, and describe how you selected the subset when reporting results. Keep all measurement files private.

Save one ordinary-form assessment per line in `records.jsonl` with a unique `id` and the `assessment` object. Private collector records already have this shape. For local-only deployments, assign your own request ID in the app handler. Maintain a separate `labels.jsonl` in observation order, using the same ID and a stable pseudonym per person or per agent family. The supported evidence values are `observed_person` and `controlled_agent`. Example label format:

```json
{"id":"example-request","label":"human","operator_group":"participant-A","evidence":"observed_person"}
```

Run `python -m motionpick.pilot records.jsonl labels.jsonl`. The report includes a confusion table with abstentions, coverage, agent recall, and the fraction of all verified humans flagged as agents with a 95% Wilson interval. The first verified run per person or agent family counts. Missing classes yield null rates. Share aggregate reports only. The interval describes sample uncertainty and cannot correct recruitment bias.

### Hosted pilot limits

The production firewall limits `/api/` to 10 requests per IP per minute and restricts collector requests to the canonical hostname. Both intake routes share a private monthly reservation ledger. Limits are 5 accepted reservations per minute and 30 per UTC day per reported origin, with 500 total per UTC month. Missing or opaque origins share a bucket. Origins are accounting hints; the shared cap applies regardless of origin. Reservations precede writes and failed record writes can consume a reservation. Throttling returns HTTP 429; ledger failure or contention fails closed with 503. The cap covers accepted research writes, not all infrastructure requests or charges.

## Research origins

MotionPick builds on a question Mohamed Mostafa Mohamed Sayed Ahmed explored in his May 2018 thesis: **what can a user's behaviour tell us when we also know what was happening in the system?** The thesis developed PMSys using longitudinal data from an online scholarship system. It investigated relationships between user interactions, personality and emotion indicators derived from text, and four system states: idle, down, slow, and error. [Ahmed, *Modelling and Analysing Behaviours and Emotions via Complex User Interactions* (May 2018; posted to arXiv in 2019)](https://arxiv.org/abs/1902.07683)

MotionPick applies that idea to a new question: **does typing rhythm change after a validation error, and does that change help distinguish human-operated sessions from agent-operated ones?** The original study predicted system state. MotionPick's human/agent labels, timing rules, and XGBoost pilot come from separate correction-task trials. The correction task uses timing summaries and click counts; it does not infer a participant's emotion or personality.

## How it works

1. **An ordinary form submission reaches the Python gate.** MotionPick counts recent attempts for a server-selected rate key in SQLite. The application performs its protected action only after an `allow` decision. An optional browser collector can flag repeated patterns in click timing, mouse movement, and typing cadence.
2. **A challenged visitor follows a dot.** The server highlights one of six dots, animates their movement, and asks where the highlighted dot finished. The visitor picks a number. The server checks the answer against a session-bound, expiring challenge and consumes it after one answer. Further attempts remain subject to the rate limit.
3. **Researchers can separately run a two-part correction task.** A participant enters a supplied reference. The page reports that the reference expired and asks for a replacement. For each phase the browser measures time to first action, click count, number of typing intervals, median interval, interval spread, and time to submit. The browser compares the two phases and displays a timing-rule verdict with its reason. The participant sees the observed timing pattern. The Python research API also exposes a pilot model score. All splits in this model use time to first action, so the score is unsuitable for identifying individual visitors. Participants can choose to download and share their timing summaries for research. The export contains no typed characters.

## Install

Use Python 3.10 or later. Install [MotionPick 0.7.3 from PyPI](https://pypi.org/project/motionpick/0.7.3/) in your application's virtual environment:

```sh
python -m pip install "motionpick==0.7.3"
```

Start the included demo:

```sh
python -m motionpick.demo
```

Open the [local form](http://127.0.0.1:8080/) or the [local correction task](http://127.0.0.1:8080/reaction). Participants can review the timing summary and choose to send it to the person who invited them. The trial runs entirely on your installation.

## Add diagnostics to an existing form

Install the scoring extra and copy the bundled browser asset into the directory your app serves as `/static/`:

```sh
python -m pip install "motionpick[classifier]==0.7.3"
python -m motionpick.assets static
```

For an existing POST form with `id="signup"`, add one tag:

```html
<script defer src="/static/motionpick-correction.js" data-form="#signup"></script>
```

In the existing validation branch that displays an error, call:

```js
window.MotionPick?.markError(document.querySelector("#signup"));
```

In the Python POST handler, read the optional diagnostic result:

```python
from motionpick.diagnostics import score_form

diagnostics = score_form(request.form)  # Flask. In Django, pass request.POST.
```

Continue your normal validation and sign-up flow. A first-try submission or missing collector field returns `None`. A measured correction returns the timing rule and the model verdict. The collector works when the error is displayed on the same form element, including after an AJAX validation response. It appends the summary to a native POST or `new FormData(form)`. Full-page error reloads discard the in-memory first phase. Apps posting JSON can include the fields from `Object.fromEntries(new FormData(form))` and pass the parsed mapping to `score_form`.

The collector reads typing intervals on text, email and search inputs and textareas. It never reads key names, field values or passwords. It sends aggregate measurements with the form to your own server. The browser keeps up to 256 recent intervals per phase for its median and spread. These experimental diagnostics are independent of submission policy.

### Optional contributions to MotionPick research

For a browser-only integration, load the hosted, versioned collector. The app needs no Python service for contributions:

```html
<script defer src="https://motionpick-correction-trial.vercel.app/client/0.5.4/correction.js"
        data-form="#signup" data-research-sharing="true"></script>
```

Call `window.MotionPick?.markError(document.querySelector("#signup"))` when showing a same-page error. The client then offers an unchecked research checkbox. On resubmission it sends the timing summary directly to MotionPick only if checked. If the app submits with JavaScript, use a submit button or `form.requestSubmit()` so the browser fires a submit event. Omit the research attribute to disable the invitation. Use HTTPS. Sites with a restrictive CSP must allow the MotionPick origin in `script-src` and `connect-src`. A failed research request has no effect on the host form. Hosting the versioned JS therefore receives an ordinary asset request even when a visitor declines; self-host the packaged asset to avoid that request.

Alternatively, offer the invitation on a completion page using Python. Choose one invitation flow per form.

Research sharing is off by default. To offer it on the bundled Flask form, pass
`research_sharing=True` to `correction_form(...)`. For an existing app, render a separate invitation on the successful submission page:

```python
from motionpick.contributions import research_invitation

invitation = research_invitation(request.form, enabled=True)
return render_template("thanks.html", invitation=invitation)
```

Place `{{ invitation | safe }}` outside other forms in your Flask template. Only mark the HTML produced by this helper as safe. It returns an empty string when disabled or when there is no valid correction summary. If your app restricts HTML form destinations with CSP, include `https://motionpick-correction-trial.vercel.app` in its `form-action` directive to enable sending.

After completing the app's form, the participant can check an initially empty consent box and press **Send timing summary**. The button submits a separate form directly to the maintainer’s HTTPS collector and opens a receipt. Each contribution includes the twelve aggregate measurements, task version, random trial ID, consent version and a self-reported human label. Original form fields, key names, per-key timestamps, account IDs and model predictions are excluded. The receiver stores contributions in the maintainer’s private Vercel Blob store. As with any HTTPS service, the host processes network metadata such as the sender’s IP address. Provider request logs are separate from the stored research records. Training and independent label verification are separate steps.

## Add a correction form to Flask

Install `python -m pip install "motionpick[flask]"`. This single-field form measures timing around validation errors and describes the observed timing pattern on correction.

```python
from flask import Flask
from motionpick.flask import correction_form

app = Flask(__name__)

def validate(name):
    if name.casefold() == "sample north":
        return "That name is taken. Try another."

app.register_blueprint(correction_form(validate, instructions="Try sample north first."))

if __name__ == "__main__":
    app.run(port=5050)
```

## Add MotionPick to an existing app

Call `gate.submit(session_id, challenge_id, choice, rate_key=actor_id)` once inside your protected POST handler, before it performs the action. On the initial POST, both answer fields are `None`. On the answer POST, supply the challenge ID and the numbered choice as an integer. The result has three possible statuses:

| Status | What your handler does |
| --- | --- |
| `allow` | Perform the requested action. |
| `challenge` | Show the returned GIF and ask the visitor to pick its final position. Submit the answer to the same handler. |
| `rate_limited` | Return HTTP 429 with `Retry-After` set to `result.retry_after` seconds. |

### Production example with Django

This example protects an existing signed-in user's **Enable compact layout** button. The action is safe to repeat and takes no user input to preserve between requests. It assumes Django authentication, CSRF middleware and database-backed sessions. In a single-host deployment, set `MOTIONPICK_DB` to a persistent file such as `/var/lib/myapp/compact-layout.sqlite3`. Provision its parent directory with write access for every app worker.

In your app's `views.py`:

```python
import base64
import os

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from motionpick import MotionPick

gate = MotionPick(os.environ["MOTIONPICK_DB"])

@login_required
@require_POST
@never_cache
def enable_compact_layout(request):
    answer = request.POST.get("choice", "")
    result = gate.submit(
        request.session.session_key,
        request.POST.get("challenge_id"),
        int(answer) if answer in ("1", "2", "3", "4", "5", "6") else None,
        rate_key=str(request.user.pk),
    )
    if result.status == "rate_limited":
        return HttpResponse("Try again later.", status=429,
                            headers={"Retry-After": str(result.retry_after)})
    if result.status == "challenge":
        challenge = result.challenge
        return render(request, "compact_challenge.html", {
            "challenge_id": challenge.id,
            "gif": base64.b64encode(challenge.gif).decode("ascii"),
        })

    request.session["compact_layout"] = True
    return HttpResponse("Compact layout enabled.")
```

In `urls.py`, import the view and add `path("settings/compact/", enable_compact_layout, name="enable_compact_layout")` to `urlpatterns`. Point the original button's POST form at that route and include `{% csrf_token %}`. Save this answer form as `templates/compact_challenge.html`:

```html
<form method="post" action="{% url 'enable_compact_layout' %}">
  {% csrf_token %}
  <input type="hidden" name="challenge_id" value="{{ challenge_id }}">
  <p>Follow the circled dot. Which numbered position does it finish in?</p>
  <img src="data:image/gif;base64,{{ gif }}" alt="Animated dot-tracking challenge">
  <div>
    {% for number in "123456" %}
      <button type="submit" name="choice" value="{{ number }}">{{ number }}</button>
    {% endfor %}
  </div>
</form>
```

This template requires your image policy to allow `data:` images. For operations with form data, keep the validated pending operation server-side across the challenge round trip. For anonymous sign-up, use a server-issued session ID and an application-selected abuse-control key appropriate to that endpoint. The two research classifiers are available separately through [the diagnostics API](#two-diagnostic-layers).

With interaction checks inactive, the first three POSTs per actor in a rolling 60-second window pass. The fourth prompts for a CAPTCHA. Each POST uses one attempt, including correct and incorrect answers. A correct answer permits one action. The eighth attempt can complete an outstanding challenge. If it would require another puzzle, MotionPick returns a rate limit immediately. Further submissions receive a retry delay until the oldest attempt expires. Page views and blocked retries consume no additional attempts.

Choose a stable server-derived rate key, such as an authenticated account ID. Omitting it groups requests by session, so a new session gets a fresh budget. The localhost demo groups by the direct peer address so clearing cookies does not reset its budget. Shared addresses group multiple visitors. Set the thresholds to fit the action's normal use. Submission frequency always applies. Optionally enable interaction checks on selected forms.

### Optional interaction checks

Serve the packaged `motionpick/interaction.js` as a static asset and load it with a deferred script tag. Add `data-motionpick` to the form. For typing rhythm, explicitly mark eligible text inputs (with `type="text"`) or textareas with `data-motionpick-rhythm`. Pass the submitted `motionpick_interaction` field as the `interaction=` keyword to `submit()`. The demo includes a sample field whose contents are never submitted.

The collector sends six aggregate counters for click intervals, repeated mouse steps and keydown cadence. It never reads field values, key names or clipboard contents. Raw coordinates and timestamps are not transmitted. The database stores a temporary flag per rate key and discards the counters. Two sufficiently sampled, highly repetitive signals trigger a challenge for that bucket for one window. A correct answer authorizes one submission. Missing telemetry, touch-only input, autofill and a single unusual signal preserve the ordinary rate policy. These are experimental heuristics. Browser-reported counters can be omitted or fabricated, and human false-positive rates have yet to be measured.

The low-level `issue(session_id)` and `verify(session_id, challenge_id, choice)` methods remain available for integrations with their own throttling. Route protected submissions through `submit` to apply the gate.

Keep the database outside your public directory. All workers must share the same SQLite file on a local filesystem. The first submission from the issuing session consumes the challenge, including incorrect answers. Unanswered challenges expire, and issuing a challenge prunes expired rows. Use a separate verifier database per protected action if the application has multiple purposes.

## Visual challenge limitations

Population-level human and agent solve rates are unknown. Motion tracking requires context across frames, but software can process the animation too. A random guess succeeds one time in six on average. Rate-limit issuance and protected submissions, and include retries when evaluating effectiveness. This prototype alone is unsuitable for high-stakes access control.

The challenge requires vision and motion tracking. Provide an alternative such as an emailed verification link for visitors who cannot use the animation. The demo is for localhost development.

Run the regression suite with `python -m unittest discover -s tests`.

## Declared-agent route

The local demo advertises its JSON contract at `GET /api/agent`. Send `{"client":"agent"}` as an application/json POST to the same path to receive a demo receipt. The response identifies the caller as a self-declared agent. The ordinary form classifies its caller as unknown. The browser agent page can save its receipt categories in the tab for comparison with the next ordinary submission.

Use `captcha.submit_agent(server_derived_rate_key)` for an agent-specific operation. Agent traffic has a separate rolling budget of `max_attempts` per `window` and returns a retry delay when exhausted. A declaration provides no authentication or authorization to perform a protected form action.

## Local semantic comparison in the demo

The **Similar meaning (comparison only)** row uses the English Universal Sentence Encoder Lite. The demo loads TensorFlow.js and model weights from the local server. It embeds each submitted message in the tab and compares normalized vectors using cosine similarity. The experimental cutoff is 0.55. Two earlier matches in a rolling minute predict a hold. The cutoff has not been calibrated on real user traffic. The actual submission gate never reads the semantic result.

Only the match count is submitted. The last 32 vectors can remain in session storage until the tab closes; expired entries are discarded on the next comparison. Treat vectors as derived message data. The original message is not stored or posted by the demo.

Set `MOTIONPICK_ENCODER_DIR` before starting the demo to serve these local assets (the default path is `~/Library/Caches/motionpick/use-lite-v1`):

- `tf.min.js` from `@tensorflow/tfjs@4.22.0/dist` and `universal-sentence-encoder.min.js` from `@tensorflow-models/universal-sentence-encoder@1.3.3/dist`, renamed to `use.min.js`.
- `model.json` and the seven weight files named in its manifest, from the TensorFlow Hub `tensorflow/tfjs-model/universal-sentence-encoder-lite/1/default/1` model.
- `vocab.json` from the TensorFlow.js model bucket at `https://storage.googleapis.com/tfjs-models/savedmodel/universal_sentence_encoder/vocab.json`.

Without the assets the semantic row shows “Not evaluated” and the ordinary form remains usable.

## Two diagnostic layers

For Python scoring, use `python -m pip install "motionpick[classifier]==0.7.3"`. Score a downloaded trial locally:

```python
import json
from pathlib import Path
from motionpick.diagnostics import score_layers

result = score_layers(json.loads(Path("trial.json").read_text()))
print(result["timing_rule"], result["xgboost"])
```

The bundled model was fitted on three runs from one person and one agent family. In 12 subsequent trials, XGBoost labeled 1 of 11 agent runs as agent and the repeat human run as human. Ten of the agent trials were repeats from the training family. The timing rule flagged those ten and abstained on the human repeat and the Apple agent. The agent score is uncalibrated. Both layers run independently. A participant can complete the task regardless of either verdict.

Complete the local demo at `/reaction` and choose **Download timing summary**. Only the twelve phase measurements, task version and random run ID are exported. Use observed operator provenance to label each exported object with `operator` (`human` or `agent`) and `group` (a stable pseudonym per person or a stable family identifier per agent harness). Concatenate the objects as JSON Lines. Keep repeat sessions in the same group. Do not infer labels from the browser verdict.

With Python 3.10+, Node.js, and XGBoost installed in a research environment, run
`python benchmarks/reaction_xgb.py runs.jsonl results`. This writes a native XGBoost model and comparison report. The fixed 0.5 threshold is experimental. Predictions on training rows are reported separately. With at least two groups per class, the evaluator compares the rule and XGBoost on the same group-disjoint folds, reporting counts including rule abstentions. With fewer groups, held-out results are unavailable. No predictions affect access or submission policy.

## Experimental browser scoring

Build the workshop demo with `python3 demo/build.py` and open `build/demo/index.html`.
For public releases, publish the generated page at [fewseconds.app/motionpick/demo](https://fewseconds.app/motionpick/demo) by updating `magnet-words/public/motionpick-demo.html` in the FewSeconds repository. Keep the legacy demo host as a redirect.

For an existing form, rebuild the static assets and set `data-scoring="v2"`
alongside `data-form` on the generated motionpick-assess.js script tag.
The browser result includes aggregate features, signed weights and a score.
The default, server assessment and optional research receiver still use v1.
No new features are posted to the receiver.

The experimental rule uses a threshold of +4 for agent-like and −4 for
human-like, with rapid clicks blocking the human-like verdict. Normally, typing and
mouse activity each contribute at most three points. Rapid clicks contribute
one. Ordinary click speed is neutral. Sparse movement requires at least four
mouse transitions of 40 pixels or more, and at least 80% with at most one
movement event. Touch and pen input clear mouse history. A pause is a gap
over 180 ms. Changes in direction and relative speed approximate curvature and
acceleration. Input software, browser timing precision and event coalescing
can affect the counts. Never use this experimental result as proof of identity.

With `data-scoring="v2"`, the updated engine reports `interaction-v2.2-experimental`.
It assigns a single +4 mouse vote and neutralizes the typing vote when all
of these conditions hold together:

- Mouse transitions meet the sparse rule above.
- There are 1–23 mouse step comparisons with no motion comparisons, or at least
  24 motion comparisons with at most 5% turns and over half the steps repeated.
- The form records at least five click intervals and twelve typing comparisons
  with no recorded key holds or corrections.

The rule targets direct field clicks even when a long straight movement raises
the sample count. Accessibility tools or browsers that omit key codes can
produce similar observations. Keep pilot results separate by scoring version.

For other mouse paths, sustained rapid typing with zero recorded key holds
contributes +4 and makes the mouse vote neutral. This requires at least four
mouse transitions, five click intervals, 40 typing comparisons and 40 eligible
typing gaps, with at least 70% of gaps at or below 35 ms. The browser counts
gaps under a second within a field. Only aggregate counts appear in the
result. Missing holds alone do not trigger this rule. Input tools that emit
bursts of keystrokes can still produce false positives.

Run `node --test tests/test_behavior.cjs` for regression checks. Use the
pilot report with independently verified labels and separate files per
version. Compare coverage, human false positives and agent recall on held-out
people and agent families. The initial weights are hand-selected and have
not been calibrated on a labeled population.
