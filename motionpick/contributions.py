"""Prepare an optional, timing-only research contribution."""
import json
from uuid import uuid4

from .diagnostics import _validate_phases


def _contribution(form_data):
    raw = form_data.get("motionpick_correction")
    if not isinstance(raw, str) or len(raw) > 512:
        return None
    try:
        phases = json.loads(raw)
        _validate_phases(phases)
    except (ValueError, RecursionError):
        return None
    return {
        "task": "reaction-v1",
        "run_id": str(uuid4()),
        "phases": phases,
        "consent": "model-training-evaluation-v1",
    }


def research_invitation(form_data, *, enabled=False):
    """Return a standalone opt-in form for a completion page, or an empty string."""
    from html import escape

    if enabled is not True:
        return ""
    payload = _contribution(form_data)
    if payload is None:
        return ""
    summary = escape(json.dumps(payload, separators=(",", ":")), quote=True)
    return f"""<form method="post" action="https://motionpick-correction-trial.vercel.app/api/contribute"
        target="_blank" rel="noopener noreferrer" autocomplete="off">
      <p>Optional research contribution to Mohamed Mostafa Mohamed Sayed Ahmed, the MotionPick maintainer.
      Share two sets of measurements: time to first action, clicks, number of typing intervals,
      median interval, interval spread and time to submit. The record includes a random trial ID.
      Your form entries and key names are excluded.</p>
      <input type="hidden" name="summary" value="{summary}">
      <label><input type="checkbox" name="agreement" value="human-v1" required>
      I completed this form myself and agree to contribute these measurements to train and evaluate MotionPick.</label>
      <button type="submit">Send timing summary</button>
    </form>"""
