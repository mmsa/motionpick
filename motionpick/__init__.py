"""Session-bound, single-use visual challenges."""
import hashlib
import math
import secrets
import sqlite3
import time
from contextlib import closing
from dataclasses import dataclass, field

from typing import Literal

from .animation import render
from .interaction import needs_challenge


@dataclass(frozen=True)
class Challenge:
    id: str
    gif: bytes


@dataclass(frozen=True)
class Submission:
    status: Literal["allow", "challenge", "rate_limited"]
    challenge: Challenge | None = None
    retry_after: int = 0
    reason: str = field(default="", compare=False, repr=False)


def _binding(session):
    if not isinstance(session, str) or not session:
        raise ValueError("Supply a nonempty server-authenticated session identifier")
    return hashlib.sha256(session.encode()).digest()


class MotionPick:
    def __init__(self, database, ttl=120, *, free_attempts=3, max_attempts=8, window=60):
        if str(database) in ("", ":memory:") or ttl <= 0:
            raise ValueError("Use a persistent SQLite path and a positive TTL")
        if any(type(value) is not int for value in (free_attempts, max_attempts, window)):
            raise ValueError("Submission limits and window must be integers")
        if not 0 <= free_attempts < max_attempts - 1 or window < 1:
            raise ValueError("Allow space for a challenge and an answer within a positive window")
        self.free_attempts = free_attempts
        self.max_attempts = max_attempts
        self.window = window
        self.database = database
        self.ttl = ttl
        with closing(sqlite3.connect(database)) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS motionpick (
                id TEXT PRIMARY KEY, session BLOB NOT NULL, answer INTEGER NOT NULL,
                expires REAL NOT NULL)""")
            db.execute("CREATE INDEX IF NOT EXISTS motionpick_expiry ON motionpick(expires)")

            db.execute("CREATE TABLE IF NOT EXISTS motionpick_attempt (bucket BLOB, expires REAL)")
            db.execute("CREATE INDEX IF NOT EXISTS motionpick_bucket ON motionpick_attempt(bucket, expires)")
            db.execute("CREATE INDEX IF NOT EXISTS motionpick_attempt_expiry ON motionpick_attempt(expires)")

            db.execute("CREATE TABLE IF NOT EXISTS motionpick_flag (bucket BLOB PRIMARY KEY, expires REAL)")
            db.execute("CREATE INDEX IF NOT EXISTS motionpick_flag_expiry ON motionpick_flag(expires)")

    def submit_agent(self, rate_key: str) -> Submission:
        """Admit a declared-agent request to its separate quota, without authenticating it."""
        bucket = b"agent:" + _binding(rate_key)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            now = time.time()
            db.execute("DELETE FROM motionpick_attempt WHERE expires <= ?", (now,))
            count, oldest = db.execute(
                "SELECT COUNT(*), MIN(expires) FROM motionpick_attempt WHERE bucket=?",
                (bucket,)).fetchone()
            if count >= self.max_attempts:
                return Submission("rate_limited", retry_after=max(1, math.ceil(oldest - now)),
                                  reason="Agent quota reached")
            db.execute("INSERT INTO motionpick_attempt VALUES (?, ?)", (bucket, now + self.window))
        return Submission("allow", reason="Within agent quota")

    def submit(self, session: str, challenge_id: str | None = None, choice: int | None = None,
               *, rate_key: str | None = None, interaction: dict | str | None = None) -> Submission:
        """Call once per protected POST, including answer submissions."""
        _binding(session)
        bucket = _binding(session if rate_key is None else rate_key)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            now = time.time()
            db.execute("DELETE FROM motionpick_attempt WHERE expires <= ?", (now,))
            db.execute("DELETE FROM motionpick_flag WHERE expires <= ?", (now,))
            count, oldest = db.execute(
                "SELECT COUNT(*), MIN(expires) FROM motionpick_attempt WHERE bucket=?",
                (bucket,)).fetchone()
            if count >= self.max_attempts:
                return Submission("rate_limited", retry_after=max(1, math.ceil(oldest - now)), reason="Attempt limit reached")
            db.execute("INSERT INTO motionpick_attempt VALUES (?, ?)", (bucket, now + self.window))

            if needs_challenge(interaction):
                db.execute("INSERT OR REPLACE INTO motionpick_flag VALUES (?, ?)", (bucket, now + self.window))
            flagged = db.execute("SELECT 1 FROM motionpick_flag WHERE bucket=?", (bucket,)).fetchone()

        if challenge_id is not None:
            if self.verify(session, challenge_id, choice):
                return Submission("allow", reason="Correct challenge answer")
        elif count < self.free_attempts and not flagged:
            return Submission("allow", reason="Within free submission allowance")

        if count + 1 == self.max_attempts:
            return Submission("rate_limited", retry_after=max(1, math.ceil(oldest - now)), reason="Attempt limit reached")
        causes = []
        if challenge_id is not None:
            causes.append("Invalid or expired answer")
        if flagged:
            causes.append("Interaction flag active")
        if count >= self.free_attempts:
            causes.append("Free submission allowance used")
        return Submission("challenge", challenge=self.issue(session), reason=" · ".join(causes))

    def issue(self, session: str) -> Challenge:
        binding = _binding(session)
        gif, answer = render()
        challenge_id = secrets.token_urlsafe(24)
        now = time.time()
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("DELETE FROM motionpick WHERE expires <= ?", (now,))
            db.execute("INSERT INTO motionpick VALUES (?, ?, ?, ?)",
                       (challenge_id, binding, answer, now + self.ttl))
        return Challenge(challenge_id, gif)

    def verify(self, session: str, challenge_id: str, choice: int) -> bool:
        binding = _binding(session)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT answer, expires FROM motionpick WHERE id=? AND session=?",
                             (challenge_id, binding)).fetchone()
            if row is None:
                return False
            db.execute("DELETE FROM motionpick WHERE id=?", (challenge_id,))
            return row[1] > time.time() and type(choice) is int and choice == row[0]
