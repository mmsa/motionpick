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


def score_reaction(summary: dict) -> dict:
    """Return a diagnostic label and uncalibrated agent score for an exported run."""
    import numpy as np
    import xgboost as xgb

    if not isinstance(summary, dict) or summary.get("task") != "reaction-v1":
        raise ValueError("Expected a reaction-v1 timing export")
    phases = summary.get("phases")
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
    before, after = np.asarray(phases, dtype=float)
    features = np.concatenate((before, after, after-before)).reshape(1, -1)
    score = float(_model().predict(xgb.DMatrix(features, feature_names=FEATURES))[0])
    return {"label": "agent" if score >= 0.5 else "human", "agent_score": score}
