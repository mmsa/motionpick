"""Evaluate frozen ordinary-form assessments against separately verified labels."""
import argparse
import json
import math
from pathlib import Path


def proportion(n, d):
    return n / d if d else None


def report(records, labels):
    by_id = {}
    versions = set()
    for row in records:
        if row['id'] in by_id:
            raise ValueError("Duplicate record ID")
        versions.add(row['assessment']['version'])
        if len(versions) != 1 or not versions <= {
            'interaction-v1', 'interaction-v2-experimental', 'interaction-v2.1-experimental',
            'interaction-v2.2-experimental'
        }:
            raise ValueError("Use one supported interaction version per report")
        verdict = row['assessment']['verdict']
        if verdict not in ('human_like', 'agent_like', 'inconclusive'):
            raise ValueError("Invalid verdict")
        by_id[row['id']] = verdict

    counts = {label: dict(human_like=0, agent_like=0, inconclusive=0) for label in ('human', 'agent')}
    operators, used = set(), set()
    for row in labels:  # in observation order, before unblinding predictions
        ident, label, group = row['id'], row['label'], row['operator_group']
        required = {'human': 'observed_person', 'agent': 'controlled_agent'}
        if ident not in by_id or ident in used or label not in required:
            raise ValueError("Unmatched receipt, duplicate label, or invalid class")
        if row['evidence'] != required[label] or not isinstance(group, str) or not group.strip():
            raise ValueError("Expected independent evidence and a pseudonymous operator group")
        used.add(ident)
        if (label, group) in operators:
            continue
        operators.add((label, group))
        counts[label][by_id[ident]] += 1

    h, a = counts['human'], counts['agent']
    humans, agents = sum(h.values()), sum(a.values())
    fpr = proportion(h['agent_like'], humans)
    interval = None
    if humans:
        z = 1.95996398454
        denom = 1 + z*z/humans
        center = (fpr + z*z/(2*humans))/denom
        radius = z*math.sqrt(fpr*(1-fpr)/humans + z*z/(4*humans*humans))/denom
        interval = [max(0, center-radius), min(1, center+radius)]
    return dict(counts=counts, unique_humans=humans, unique_agent_families=agents,
                unverified_records=len(by_id)-len(used), repeated_sessions=len(used)-len(operators),
                human_false_positive_rate=fpr, human_fpr_wilson_95=interval,
                agent_recall=proportion(a['agent_like'], agents),
                coverage=proportion(humans+agents-h['inconclusive']-a['inconclusive'], humans+agents))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('records', type=Path)
    parser.add_argument('verified_labels', type=Path)
    args = parser.parse_args()
    def rows(path):
        return (json.loads(line) for line in path.read_text().splitlines() if line.strip())
    print(json.dumps(report(rows(args.records), rows(args.verified_labels)), indent=2))


if __name__ == '__main__':
    main()
