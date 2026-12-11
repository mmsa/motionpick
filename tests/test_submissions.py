import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from motionpick import MotionPick


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database = Path(directory.name) / "db"
        self.service = MotionPick(self.database)
        self.clock = self.enter_patch("motionpick.time.time", return_value=1000)
        self.enter_patch("motionpick.render", return_value=(b"gif", 4))

    def enter_patch(self, name, **kwargs):
        patcher = patch(name, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def test_full_flow(self):
        for _ in range(3):
            self.assertEqual(self.service.submit("a").status, "allow")
        challenge = self.service.submit("a").challenge
        self.assertEqual(self.service.submit("a", challenge.id, 4).status, "allow")
        self.assertEqual(self.service.submit("a", challenge.id, 4).status, "challenge")
        challenge = self.service.submit("a").challenge
        limited = self.service.submit("a", challenge.id, 3)
        self.assertEqual((limited.status, limited.retry_after), ("rate_limited", 60))
        self.clock.return_value += 59
        self.assertEqual(self.service.submit("a").retry_after, 1)
        self.clock.return_value += 1
        self.assertEqual(self.service.submit("a").status, "allow")

    def test_shared_bucket_persists_and_challenges_stay_session_bound(self):
        for session in ("a", "b", "c"):
            self.assertEqual(self.service.submit(session, rate_key="client").status, "allow")
        service = MotionPick(self.database)
        challenge = service.submit("d", rate_key="client").challenge
        self.assertEqual(service.submit("e", challenge.id, 4, rate_key="client").status, "challenge")
        self.assertEqual(service.submit("d", challenge.id, 4, rate_key="client").status, "allow")
        self.assertEqual(service.submit("d", rate_key="another-client").status, "allow")

    def test_concurrent_requests_observe_same_budget(self):
        with ThreadPoolExecutor(8) as pool:
            outcomes = list(pool.map(self.service.submit, ["a"] * 16))
        statuses = [result.status for result in outcomes]
        self.assertEqual(statuses.count("allow"), 3)
        self.assertEqual(statuses.count("challenge"), 4)
        self.assertEqual(statuses.count("rate_limited"), 9)

    def test_interaction_flags_persist_across_posts(self):
        summary = dict(clicks=8, fastClicks=8, moves=30, repeatedSteps=30, keys=0, regularKeys=0)
        challenge = self.service.submit("a", interaction=summary).challenge
        self.assertIsNotNone(challenge)
        self.assertEqual(self.service.submit("a").status, "challenge")
        self.assertEqual(self.service.submit("a", challenge.id, 4).status, "allow")
        self.assertEqual(self.service.submit("b").status, "allow")
        self.clock.return_value += 60
        self.assertEqual(self.service.submit("a").status, "allow")

    def test_sparse_or_invalid_interactions_preserve_rate_policy(self):
        one_signal = dict(clicks=0, fastClicks=0, moves=0, repeatedSteps=0, keys=20, regularKeys=20)
        for evidence in (one_signal, "invalid", {"moves": -1}):
            self.assertEqual(self.service.submit("a", interaction=evidence).status, "allow")
        self.assertEqual(self.service.submit("a", interaction=one_signal).status, "challenge")

    def test_declared_agent_quota_is_separate(self):
        for _ in range(self.service.max_attempts):
            self.assertEqual(self.service.submit_agent("a").status, "allow")
        self.assertEqual(self.service.submit_agent("a").retry_after, 60)
        self.assertEqual(self.service.submit("a").status, "allow")
        self.clock.return_value += 60
        self.assertEqual(self.service.submit_agent("a").status, "allow")

    def test_last_slot_can_complete_challenge(self):
        service = MotionPick(self.database, free_attempts=1, max_attempts=3)
        self.assertEqual(service.submit("a").status, "allow")
        challenge = service.submit("a").challenge
        self.assertEqual(service.submit("a", challenge.id, 4).status, "allow")
        self.assertEqual(service.submit("a").status, "rate_limited")

    def test_rolling_window(self):
        for offset in (0, 10, 20):
            self.clock.return_value = 1000 + offset
            self.service.submit("a")
        self.clock.return_value = 1060
        self.assertEqual(self.service.submit("a").status, "allow")
        self.assertEqual(self.service.submit("a").status, "challenge")
