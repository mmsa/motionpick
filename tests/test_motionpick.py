import io
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from motionpick import MotionPick
from motionpick.animation import render


class VerificationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.service = MotionPick(Path(directory.name) / "db")
        with patch("motionpick.render", return_value=(b"gif", 4)):
            self.challenge = self.service.issue("alice")

    def submit(self, answer):
        return self.service.verify("alice", self.challenge.id, answer)

    def test_binding_and_concurrent_replay(self):
        self.assertFalse(self.service.verify("bob", self.challenge.id, 4))
        with ThreadPoolExecutor(4) as pool:
            self.assertEqual(sum(pool.map(self.submit, [4]*4)), 1)

    def test_wrong_consumes(self):
        self.assertFalse(self.submit(3))
        self.assertFalse(self.submit(4))

    def test_expired(self):
        with patch("motionpick.time.time", return_value=float("inf")):
            self.assertFalse(self.submit(4))

    def test_animation(self):
        gif, answer = render()
        with Image.open(io.BytesIO(gif)) as animation:
            self.assertEqual(animation.format, "GIF")
            self.assertGreater(animation.n_frames, 40)
            animation.seek(animation.n_frames - 1)
            self.assertEqual(animation.info["duration"], 2400)
        self.assertIn(answer, range(1, 7))
