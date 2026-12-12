import json
import unittest
from html.parser import HTMLParser

from motionpick.contributions import research_invitation


class Fields(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "input":
            self.fields[attrs["name"]] = attrs


class ContributionTests(unittest.TestCase):
    def test_requires_owner_enable_and_valid_numeric_pair(self):
        data = {"motionpick_correction": json.dumps([[1, 1, 8, 90, 10, 500]] * 2)}
        self.assertEqual(research_invitation(data), "")
        for raw in ('["someone typed this"]', '[]', 'null', 'x' * 513):
            self.assertEqual(research_invitation({"motionpick_correction": raw}, enabled=True), "")

    def test_invitation_contains_only_approved_fields_and_requires_consent(self):
        phases = [[1, 1, 8, 90, 10, 500]] * 2
        html = research_invitation({"motionpick_correction": json.dumps(phases),
                                    "email": "secret@example.org"}, enabled=True)
        self.assertNotIn("secret@example.org", html)
        fields = Fields()
        fields.feed(html)
        self.assertEqual(set(fields.fields), {"summary", "agreement"})
        consent = fields.fields["agreement"]
        self.assertIn("required", consent)
        self.assertNotIn("checked", consent)
        row = json.loads(fields.fields["summary"]["value"])
        self.assertEqual(set(row), {"run_id", "consent", "task", "phases"})
        self.assertEqual(row["phases"], phases)
