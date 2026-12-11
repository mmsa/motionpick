# MotionPick

MotionPick is an experimental visual CAPTCHA for Python. Follow the circled dot while six dots trade places, then choose its final number. The animation loops so a visitor can watch again. The dot is marked by a ring, so recognizing colors is unnecessary.

Install from a checkout with `python -m pip install .`, then run `python -m motionpick.demo` and open http://127.0.0.1:8080.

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
