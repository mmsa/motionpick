"""Session-bound, single-use visual challenges."""
import hashlib
import secrets
import sqlite3
import time
from contextlib import closing
from dataclasses import dataclass

from .animation import render


@dataclass(frozen=True)
class Challenge:
    id: str
    gif: bytes


def _binding(session):
    if not isinstance(session, str) or not session:
        raise ValueError("Supply a nonempty server-authenticated session identifier")
    return hashlib.sha256(session.encode()).digest()


class MotionPick:
    def __init__(self, database, ttl=120):
        if str(database) in ("", ":memory:") or ttl <= 0:
            raise ValueError("Use a persistent SQLite path and a positive TTL")
        self.database = database
        self.ttl = ttl
        with closing(sqlite3.connect(database)) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS motionpick (
                id TEXT PRIMARY KEY, session BLOB NOT NULL, answer INTEGER NOT NULL,
                expires REAL NOT NULL)""")
            db.execute("CREATE INDEX IF NOT EXISTS motionpick_expiry ON motionpick(expires)")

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
