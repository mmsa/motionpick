"""Fit a diagnostic model and compare it to the browser rule by operator group."""
import argparse
import json
import random
import subprocess
from collections import Counter
from pathlib import Path

import numpy as np
import xgboost as xgb

METRICS = ("first_ms", "clicks", "intervals", "median_ms", "iqr_ms", "total_ms")
FEATURES = [f"{phase}_{metric}" for phase in ("initial", "correction", "delta") for metric in METRICS]
LABELS = ("human", "agent")


def validate(rows):
    seen = set()
    for row in rows:
        if row["task"] != "reaction-v1" or not row["run_id"] or row["run_id"] in seen:
            raise ValueError("Expected unique reaction-v1 runs")
        seen.add(row["run_id"])
        if row["operator"] not in LABELS or not isinstance(row["group"], str) or not row["group"].strip():
            raise ValueError("Each run needs an independently assigned operator and group")
        phases = row["phases"]
        if len(phases) != 2 or any(len(p) != len(METRICS) for p in phases):
            raise ValueError("Each run needs two complete phase summaries")
        for phase in phases:
            if any(v is not None and (type(v) is not int or v < 0) for v in phase):
                raise ValueError("Invalid timing summary")
            if any(phase[i] is None for i in (1, 2, 5)):
                raise ValueError("Missing count or elapsed duration")
    if {row["operator"] for row in rows} != set(LABELS):
        raise ValueError("Both known operator classes are required")


def matrix(rows, training=False):
    phases = np.asarray([r["phases"] for r in rows], dtype=float)
    values = np.column_stack((phases[:, 0], phases[:, 1], phases[:, 1] - phases[:, 0]))
    labels = np.array([int(r["operator"] == "agent") for r in rows])
    # Equal total training weight per class, split evenly among its groups.
    weights = None
    if training:
        groups = Counter((r["operator"], r["group"]) for r in rows)
        n_groups = Counter(label for label, _ in groups)
        weights = [len(rows)/(2*n_groups[r["operator"]]*groups[r["operator"], r["group"]]) for r in rows]
    return xgb.DMatrix(values, label=labels, weight=weights, feature_names=FEATURES)


def fit(rows):
    return xgb.train(dict(objective="binary:logistic", max_depth=2, eta=0.1,
                          min_child_weight=0.2, base_score=0.5, seed=17, nthread=1),
                     matrix(rows, training=True), num_boost_round=20)


def compare(model, rows, rules):
    predictions = model.predict(matrix(rows))
    results = []
    for row, score in zip(rows, predictions):
        results.append(dict(run_id=row["run_id"], operator=row["operator"], group=row["group"],
                            rule=rules[row["run_id"]], xgb="agent" if score >= .5 else "human",
                            agent_score=round(float(score), 5)))
    return results


def evaluate(rows, rules):
    grouped = {label: sorted({r["group"] for r in rows if r["operator"] == label}) for label in LABELS}
    folds = min(5, *(len(v) for v in grouped.values()))
    if folds < 2:
        return dict(status="unavailable", groups=grouped,
                    reason="Need at least two distinct people and two distinct agent families for grouped evaluation.")
    rng = random.Random(17)
    for groups in grouped.values():
        rng.shuffle(groups)
    results = []
    for index in range(folds):
        held = {(label, group) for label, groups in grouped.items() for group in groups[index::folds]}
        train = [r for r in rows if (r["operator"], r["group"]) not in held]
        test = [r for r in rows if (r["operator"], r["group"]) in held]
        results.extend(compare(fit(train), test, rules))
    counts = {method: {label: dict(Counter(r[method] for r in results if r["operator"] == label))
                       for label in LABELS} for method in ("xgb", "rule")}
    return dict(status="group-held-out", folds=folds, counts=counts, predictions=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, help="JSONL with independent operator and group labels")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.runs.read_text().splitlines() if line.strip()]
    validate(rows)
    # Use the same JavaScript rule the participant saw.
    script = Path(__file__).with_name("reaction_rule.cjs")
    raw = subprocess.run(["node", str(script)], input=json.dumps([r["phases"] for r in rows]),
                         text=True, capture_output=True, check=True)
    rules = dict(zip([r["run_id"] for r in rows], json.loads(raw.stdout), strict=True))
    model = fit(rows)
    report = dict(task="reaction-v1", xgboost=xgb.__version__, threshold=0.5,
                  training_only=compare(model, rows, rules), evaluation=evaluate(rows, rules))
    args.output.mkdir(parents=True, exist_ok=True)
    model.save_model(args.output / "reaction-xgb.json")
    (args.output / "comparison.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
