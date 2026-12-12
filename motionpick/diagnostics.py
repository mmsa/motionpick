"""Offline scoring of reaction-v1 summaries with the frozen research pilot."""
from functools import lru_cache
from pathlib import Path

METRICS = ("first_ms", "clicks", "intervals", "median_ms", "iqr_ms", "total_ms")
FEATURES = [f"{phase}_{metric}" for phase in ("initial", "correction", "delta") for metric in METRICS]


@lru_cache(maxsize=1)
def _model():
    import xgboost as xgb

    model = xgb.Booster()
    model.load_model(Path(__file__).with_name("reaction-xgb.json"))
    return model


def _validate_phases(phases):
    if not isinstance(phases, list) or len(phases) != 2:
        raise ValueError("Expected initial and correction phases")
    for phase in phases:
        if not isinstance(phase, list) or len(phase) != len(METRICS):
            raise ValueError("Expected six measurements per phase")
        for i, value in enumerate(phase):
            if value is None and i in (0, 3, 4):
                continue
            if type(value) is not int or not 0 <= value <= 2**53-1:
                raise ValueError("Invalid phase measurement")


def score_reaction(summary: dict) -> dict:
    """Return a diagnostic label and uncalibrated agent score for an exported run."""
    import numpy as np
    import xgboost as xgb

    if not isinstance(summary, dict) or summary.get("task") != "reaction-v1":
        raise ValueError("Expected a reaction-v1 timing export")
    phases = summary.get("phases")
    _validate_phases(phases)
    before, after = np.asarray(phases, dtype=float)
    features = np.concatenate((before, after, after-before)).reshape(1, -1)
    score = float(_model().predict(xgb.DMatrix(features, feature_names=FEATURES))[0])
    return {"label": "agent" if score >= 0.5 else "human", "agent_score": score}


def score_layers(summary: dict) -> dict:
    """Evaluate both diagnostics independently on the same timing export."""
    model = score_reaction(summary)
    before, after = summary["phases"]
    counts = (before[2], after[2])
    medians = (before[3], after[3])
    spreads = (before[4], after[4])
    rule = "inconclusive"
    if None not in medians + spreads and min(counts) >= 8 and min(medians) > 0:
        shift = abs(after[3] - before[3])
        if shift <= 10 and max(spreads) <= 10:
            rule = "agent"
        elif shift >= max(30, before[3] * 0.25) and min(spreads) >= 20:
            rule = "human"
    return {"timing_rule": rule, "xgboost": model}


def score_form(form_data):
    """Score the optional collector field in parsed POST data, or return None."""
    import json
    import logging

    raw = form_data.get("motionpick_correction")
    if not isinstance(raw, str) or len(raw) > 512:
        return None
    try:
        phases = json.loads(raw)
        return score_layers({"task": "reaction-v1", "phases": phases})
    except (ValueError, RecursionError):
        return None
    except (ImportError, OSError, RuntimeError):
        logging.getLogger(__name__).warning("MotionPick correction scorer unavailable")
        return None
