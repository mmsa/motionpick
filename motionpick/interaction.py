"""Read bounded aggregate counters from the optional browser collector."""
import json


def signal_results(summary):
    if isinstance(summary, str):
        if len(summary) > 256:
            return {}
        try:
            summary = json.loads(summary)
        except (ValueError, RecursionError):
            return {}
    if not isinstance(summary, dict):
        return {}
    signals = {}
    for total_key, unusual_key, minimum in (
        ("clicks", "fastClicks", 5), ("moves", "repeatedSteps", 24), ("keys", "regularKeys", 12)
    ):
        total, unusual = summary.get(total_key), summary.get(unusual_key)
        if type(total) is not int or type(unusual) is not int or not 0 <= unusual <= total <= 65535:
            return {}
        if total < minimum:
            status = "Too little data"
        elif unusual * 10 >= total * 9:
            status = "Flagged"
        else:
            status = "No flag"
        signals[total_key] = status
    return signals


def needs_challenge(summary):
    return list(signal_results(summary).values()).count("Flagged") >= 2
