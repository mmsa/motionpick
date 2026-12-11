# MotionPick

MotionPick is an experimental visual CAPTCHA for Python. Follow the circled dot while six dots trade places, then choose its final number. The animation loops so a visitor can watch again. The dot is marked by a ring, so recognizing colors is unnecessary.

Install the library with `python -m pip install motionpick`, then run `python -m motionpick.demo` and open http://127.0.0.1:8080.

## Use in your app

```python
from motionpick import MotionPick

captcha = MotionPick("challenges.sqlite", free_attempts=3, max_attempts=8, window=60)

# In your protected POST handler, including requests answering a challenge:
result = captcha.submit(session_id, submitted_challenge_id, choice, rate_key=actor_id)
if result.status == "allow":
    return perform_protected_action()
if result.status == "rate_limited":
    return too_many_requests(status=429, retry_after=result.retry_after)
return show_challenge(result.challenge.id, result.challenge.gif)
```

The example uses application-specific response helpers. Pass `None` for absent answers and parse the numbered choice as an integer. Preserve the original form data across the challenge round trip. Serve the GIF and form with `Cache-Control: no-store`.

By default, the first three POSTs per actor in a rolling 60-second window pass. The fourth prompts for a CAPTCHA. Each POST uses one attempt, including correct and incorrect answers. A correct answer permits one action. The eighth attempt can complete an outstanding challenge. If it would require another puzzle, MotionPick returns a rate limit immediately. Further submissions receive a retry delay until the oldest attempt expires. Page views and blocked retries consume no additional attempts.

Choose a stable server-derived rate key, such as an authenticated account ID. Omitting it groups requests by session, so a new session gets a fresh budget. The localhost demo groups by the direct peer address so clearing cookies does not reset its budget. Shared addresses group multiple visitors. Set the thresholds to fit the action's normal use. Submission frequency always applies. Optionally enable interaction checks on selected forms.

### Optional interaction checks

Serve the packaged `motionpick/interaction.js` as a static asset and load it with a deferred script tag. Add `data-motionpick` to the form. For typing rhythm, explicitly mark eligible text inputs (with `type="text"`) or textareas with `data-motionpick-rhythm`. Pass the submitted `motionpick_interaction` field as the `interaction=` keyword to `submit()`. The demo includes a sample field whose contents are never submitted.

The collector sends six aggregate counters for click intervals, repeated mouse steps and keydown cadence. It never reads field values, key names or clipboard contents. Raw coordinates and timestamps are not transmitted. The database stores a temporary flag per rate key and discards the counters. Two sufficiently sampled, highly repetitive signals trigger a challenge for that bucket for one window. A correct answer authorizes one submission. Missing telemetry, touch-only input, autofill and a single unusual signal preserve the ordinary rate policy. These are experimental heuristics. Browser-reported counters can be omitted or fabricated, and human false-positive rates have yet to be measured.

The low-level `issue(session_id)` and `verify(session_id, challenge_id, choice)` methods remain available for integrations with their own throttling. Route protected submissions through `submit` to apply the gate.

Keep the database outside your public directory. All workers must share the same SQLite file on a local filesystem. The first submission from the issuing session consumes the challenge, including incorrect answers. Unanswered challenges expire, and issuing a challenge prunes expired rows. Use a separate verifier database per protected action if the application has multiple purposes.

## What has been measured?

Human completion rates and browser-agent success rates have yet to be measured. Motion tracking requires context across frames, but software can process the animation too. A random guess succeeds one time in six on average. Rate-limit issuance and protected submissions, and include retries when evaluating effectiveness. This prototype alone is unsuitable for high-stakes access control.

The challenge requires vision and motion tracking. Provide an alternative such as an emailed verification link for visitors who cannot use the animation. The demo is for localhost development.

Run the regression suite with `python -m unittest discover -s tests`.

### Declared-agent route

The local demo advertises its JSON contract at `GET /api/agent`. Send `{"client":"agent"}` as an application/json POST to the same path to receive a demo receipt. The response identifies the caller as a self-declared agent. The ordinary form classifies its caller as unknown. The browser agent page can save its receipt categories in the tab for comparison with the next ordinary submission.

Use `captcha.submit_agent(server_derived_rate_key)` for an agent-specific operation. Agent traffic has a separate rolling budget of `max_attempts` per `window` and returns a retry delay when exhausted. A declaration provides no authentication or authorization to perform a protected form action.

### Local semantic comparison in the demo

The **Similar meaning (comparison only)** row uses the English Universal Sentence Encoder Lite. The demo loads TensorFlow.js and model weights from the local server. It embeds each submitted message in the tab and compares normalized vectors using cosine similarity. The experimental cutoff is 0.55. Two earlier matches in a rolling minute predict a hold. The cutoff has not been calibrated on real user traffic. The actual submission gate never reads the semantic result.

Only the match count is submitted. The last 32 vectors can remain in session storage until the tab closes; expired entries are discarded on the next comparison. Treat vectors as derived message data. The original message is not stored or posted by the demo.

Set `MOTIONPICK_ENCODER_DIR` before starting the demo to serve these local assets (the default on this machine is `~/Library/Caches/motionpick/use-lite-v1`):

- `tf.min.js` from `@tensorflow/tfjs@4.22.0/dist` and `universal-sentence-encoder.min.js` from `@tensorflow-models/universal-sentence-encoder@1.3.3/dist`, renamed to `use.min.js`.
- `model.json` and the seven weight files named in its manifest, from the TensorFlow Hub `tensorflow/tfjs-model/universal-sentence-encoder-lite/1/default/1` model.
- `vocab.json` from the TensorFlow.js model bucket at `https://storage.googleapis.com/tfjs-models/savedmodel/universal_sentence_encoder/vocab.json`.

Without the assets the semantic row shows “Not evaluated” and the ordinary form remains usable.

### Correction-task classifier (offline diagnostics)

Install the optional classifier with `python -m pip install "motionpick[classifier]"`. Score a downloaded trial locally:

```python
import json
from pathlib import Path
from motionpick.diagnostics import score_reaction

result = score_reaction(json.loads(Path("trial.json").read_text()))
print(result["label"], result["agent_score"])
```

The bundled model was fitted on three runs from one person and one agent family. In 12 subsequent trials, XGBoost labeled 1 of 11 agent runs as agent and the one new human run as human. Ten of the agent trials were repeats from the training family. The timing rule flagged those ten and abstained on both new operators. The agent score is uncalibrated. This pilot provides offline diagnostics only.

Complete the local demo at `/reaction` and choose **Download timing summary**. Only the twelve phase measurements, task version and random run ID are exported. Use observed operator provenance to label each exported object with `operator` (`human` or `agent`) and `group` (a stable pseudonym per person or a stable family identifier per agent harness). Concatenate the objects as JSON Lines. Keep repeat sessions in the same group. Do not infer labels from the browser verdict.

With Python 3.10+, Node.js, and XGBoost installed in a research environment, run
`python benchmarks/reaction_xgb.py runs.jsonl results`. This writes a native XGBoost model and comparison report. The fixed 0.5 threshold is experimental. Predictions on training rows are reported separately. With at least two groups per class, the evaluator compares the rule and XGBoost on the same group-disjoint folds, reporting counts including rule abstentions. With fewer groups, held-out results are unavailable. No predictions affect access or submission policy.
