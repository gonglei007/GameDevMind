from pathlib import Path
import tempfile
import unittest

from arena import Arena


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "arena.db"
        self.a = Arena(self.path)
        self.addCleanup(self.a.close)
        for key, score in (("M1", 10), ("M2", 20)):
            self.a.admit(key, "R1", score, 5, 0)
        self.a.settle(0, 2)

    def test_old_snapshot_never_erases_newer_score(self):
        for key in ("M2", "M1", "M1", "M2"):
            self.a.deliver(key)
            self.assertEqual(self.a.db.execute("SELECT * FROM board").fetchall(), [("R1", 2, 30)])
        self.assertEqual(self.a.observe(3), (0, 0, True))

    def test_lost_ack_replays_after_reopen(self):
        self.a.deliver("M2", lose_ack=True)
        self.a.deliver("M1")
        self.assertEqual(self.a.observe(3), (1, 3, True))
        self.a.close()
        a = Arena(self.path)
        self.addCleanup(a.close)
        self.assertEqual(a.consume(5), 1)
        self.assertEqual(a.observe(4), (0, 0, True))

    def test_conflict_halts_acknowledgement(self):
        with self.a.db:
            self.a.db.execute("INSERT INTO board VALUES('R1',2,999)")
        with self.assertRaises(ValueError):
            self.a.deliver("M2")
        self.assertEqual(self.a.observe(1), (2, 1, False))

    def test_revision_is_per_role(self):
        self.a.admit("M3", "R2", 7, 10, 1)
        self.a.settle(1, 1)
        self.a.consume(3)
        self.assertEqual(self.a.db.execute("SELECT * FROM board ORDER BY role").fetchall(),
                         [("R1", 2, 30), ("R2", 1, 7)])
