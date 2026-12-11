"""Score a new operator's exported trial with the frozen pilot and current rule."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from reaction_xgb import LABELS, compare, validate, xgb


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot", type=Path)
    parser.add_argument("summary", type=Path)
    parser.add_argument("operator", choices=LABELS)
    parser.add_argument("group")
    args = parser.parse_args()
    train = [json.loads(line) for line in (args.pilot / "runs.jsonl").read_text().splitlines()]
    row = json.loads(args.summary.read_text())
    row.update(operator=args.operator, group=args.group)
    validate(train + [row])
    if any(r["group"] == row["group"] and r["operator"] == row["operator"] for r in train):
        parser.error("Operator group is already in the training data")
    model_path = args.pilot / "reaction-xgb.json"
    checksum = hashlib.sha256(model_path.read_bytes()).hexdigest()
    if checksum != "0c34fddd10587c24787478647c4adfe4c83922c2e987129c803f8b235c9c7cd5":
        parser.error("Model differs from the frozen pilot")
    model = xgb.Booster()
    model.load_model(model_path)
    rule = subprocess.run(["node", str(Path(__file__).with_name("reaction_rule.cjs"))],
                          input=json.dumps([row["phases"]]), text=True, capture_output=True, check=True)
    predictions = compare(model, [row], {row["run_id"]: json.loads(rule.stdout)[0]})
    print(json.dumps(dict(model_sha256=checksum, predictions=predictions), indent=2))


if __name__ == "__main__":
    main()
