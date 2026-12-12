import unittest
from motionpick.pilot import report


class PilotTests(unittest.TestCase):
    def test_empty_missing_and_grouped(self):
        self.assertIsNone(report([], [])['human_false_positive_rate'])
        records = [dict(id=str(i), assessment=dict(version='interaction-v1', verdict=v)) for i,v
                   in enumerate(['inconclusive','agent_like','agent_like','human_like'])]
        labels = [dict(id=str(i), label='human', operator_group=g, evidence='observed_person')
                  for i,g in enumerate(['A','A','B'])]
        summary = report(records, labels)
        self.assertEqual(summary['human_false_positive_rate'], 0.5)
        self.assertEqual(summary['coverage'], 0.5)
        self.assertEqual(summary['repeated_sessions'], 1)
        self.assertEqual(summary['unverified_records'], 1)
        with self.assertRaises(ValueError):
            report(records, [{**labels[0], 'evidence':'model_prediction'}])
