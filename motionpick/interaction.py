"""Read bounded aggregate counters from the optional browser collector."""
import json


def needs_challenge(summary):
    if isinstance(summary, str):
        if len(summary) > 256:
            return False
        try:
            summary = json.loads(summary)
        except (ValueError, RecursionError):
            return False
    if not isinstance(summary, dict):
        return False
    signals = 0
    for total_key, unusual_key, minimum in (
        ("clicks", "fastClicks", 5), ("moves", "repeatedSteps", 24), ("keys", "regularKeys", 12)
    ):
        total, unusual = summary.get(total_key), summary.get(unusual_key)
        if type(total) is not int or type(unusual) is not int or not 0 <= unusual <= total <= 65535:
            return False
        if total >= minimum and unusual * 10 >= total * 9:
            signals += 1
    return signals >= 2
