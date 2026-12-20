import unittest
from pathlib import Path
import sqlite3
import tempfile

from reward import init, claim
from replay import replay


class RewardTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        init(self.db)
        with self.db:
            self.db.execute("INSERT INTO heroes VALUES ('R',1)")
            self.db.executemany("INSERT INTO quests VALUES (?,'R','gem',?)",
                                [("Q1", 1), ("Q2", 1), ("Q3", 0)])

    def test_last_slot_and_duplicate(self):
        self.assertEqual(claim(self.db, "R", "Q1"), "bag")
        self.assertEqual(claim(self.db, "R", "Q1"), "bag")
        self.assertEqual(claim(self.db, "R", "Q2"), "mail")
        self.assertEqual(self.db.execute("SELECT free FROM heroes").fetchone(), (0,))
        self.assertEqual(self.db.execute("SELECT count(*) FROM grants").fetchone(), (2,))

    def test_owner_completion_and_conflict(self):
        claim(self.db, "R", "Q1")
        with self.db:
            self.db.execute("UPDATE quests SET item='sword' WHERE instance='Q1'")
        for role, key in (("S", "Q2"), ("R", "Q3"), ("R", "Q1")):
            with self.assertRaises(ValueError):
                claim(self.db, role, key)

    def test_failed_grant_restores_slot(self):
        self.db.execute("""CREATE TRIGGER fail BEFORE INSERT ON grants
                           BEGIN SELECT RAISE(ABORT, 'injected failure'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            claim(self.db, "R", "Q1")
        self.assertEqual(self.db.execute("SELECT free FROM heroes").fetchone(), (1,))
        self.assertEqual(self.db.execute("SELECT count(*) FROM grants").fetchone(), (0,))

    def test_replay_and_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            expected = {
                "adapter": (False, "fallback", "off"),
                "chunks": (["A2"], ["B", "A1", "A2"]),
                "camera": [1.75, 1.75, 1.75, 1.75, 1.75, 1.95],
                "target": ["A", "A", "B"],
                "action": (("hit", 6, 0), ("cast", 3, 0)),
                "effects": (1, 1, False),
                "sweep": (0.4, "B"),
                "reward": ("mail", "mail", 1),
            }
            for run in range(2):
                self.assertEqual(replay(Path(folder) / f"{run}.db"), expected)
