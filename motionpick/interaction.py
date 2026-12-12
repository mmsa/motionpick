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


def assess_interaction(summary):
    """Assess an ordinary form POST independently of its access decision."""
    if isinstance(summary, str) and len(summary) <= 256:
        try:
            summary = json.loads(summary)
        except (ValueError, RecursionError):
            summary = None
    signals = {}
    repetitive, varied = [], []
    if signal_results(summary):
        for name, unusual, minimum in (("clicks", "fastClicks", 5), ("moves", "repeatedSteps", 24),
                                       ("keys", "regularKeys", 12)):
            total, count = summary[name], summary[unusual]
            pattern = "insufficient"
            if total >= minimum:
                if count * 10 >= total * 9:
                    pattern = "repetitive"
                    repetitive.append(name)
                elif count * 2 <= total:
                    pattern = "varied"
                    varied.append(name)
                else:
                    pattern = "mixed"
            signals[name] = dict(total=total, unusual=count, minimum=minimum, pattern=pattern)
    verdict = "inconclusive"
    reason = "Insufficient or conflicting evidence across interaction types."
    if len(repetitive) >= 2:
        verdict = "agent_like"
        reason = "At least 90% of sampled events met the regularity or rapid-click rule for: " + ", ".join(repetitive) + "."
    elif not repetitive and len(varied) >= 2:
        verdict = "human_like"
        reason = "At most half of sampled events met the regularity or rapid-click rule for: " + ", ".join(varied) + "."
    return dict(version="interaction-v1", verdict=verdict, justification=reason, signals=signals)
