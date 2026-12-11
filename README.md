# MotionPick

MotionPick is an experimental visual CAPTCHA for Python. Follow the circled dot while six dots trade places, then choose its final number. The animation loops so a visitor can watch again. The dot is marked by a ring, so recognizing colors is unnecessary.

Install from a checkout with `python -m pip install .`, then run `python -m motionpick.demo` and open http://127.0.0.1:8080.

## Use in your app

```python
from motionpick import MotionPick

captcha = MotionPick("/path/to/private/challenges.sqlite", ttl=120)

# Inside the page handler, using the visitor's server-managed session:
challenge = captcha.issue(session_id)
# Send challenge.gif as image/gif and challenge.id as a hidden form value.
# Offer numbered buttons 1 through 6. Send Cache-Control: no-store.

# Inside the protected action handler, parse the submitted choice as an integer:
if captcha.verify(session_id, submitted_id, choice):
    perform_protected_action()
```

Keep the database outside your public directory. All workers must share the same SQLite file on a local filesystem. The first submission from the issuing session consumes the challenge, including incorrect answers. Unanswered challenges expire, and issuing a challenge prunes expired rows. Use a separate verifier database per protected action if the application has multiple purposes.

## What has been measured?

Human completion rates and browser-agent success rates have yet to be measured. Motion tracking requires context across frames, but software can process the animation too. A random guess succeeds one time in six on average. Rate-limit issuance and protected submissions, and include retries when evaluating effectiveness. This prototype alone is unsuitable for high-stakes access control.

The challenge requires vision and motion tracking. Provide an alternative such as an emailed verification link for visitors who cannot use the animation. The demo is for localhost development.

Run the regression suite with `python -m unittest discover -s tests`.
