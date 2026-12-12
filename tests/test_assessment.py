import json
from pathlib import Path
import shutil
import subprocess
import unittest

from motionpick.interaction import assess_interaction


class AssessmentTests(unittest.TestCase):
    def test_verdicts_and_evidence(self):
        names = ("clicks", "fastClicks", "moves", "repeatedSteps", "keys", "regularKeys")
        cases = [
            ([1, 0, 2, 0, 2, 0], "inconclusive"),
            ([5, 5, 24, 24, 0, 0], "agent_like"),
            ([5, 1, 24, 4, 0, 0], "human_like"),
            ([5, 5, 24, 4, 12, 3], "inconclusive"),
        ]
        for counts, label in cases:
            counters = dict(zip(names, counts))
            expected = assess_interaction(json.dumps(counters))
            self.assertEqual(expected["verdict"], label)
            self.assertEqual(expected["signals"]["clicks"]["total"], counts[0])
            if shutil.which("node"):
                module = Path(__file__).resolve().parents[1] / "motionpick/assessment.cjs"
                actual = subprocess.check_output(["node", "-e",
                    "console.log(JSON.stringify(require(process.argv[1])(JSON.parse(process.argv[2]))))",
                    str(module), json.dumps(counters)], text=True)
                self.assertEqual(expected, json.loads(actual))
        self.assertEqual(assess_interaction(None)["verdict"], "inconclusive")
