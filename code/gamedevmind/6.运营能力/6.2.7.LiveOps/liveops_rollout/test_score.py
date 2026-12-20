import unittest
from campaign import score, connect
from demo import RESULTS


class ScoreTests(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)

    def test_duplicate(self):
        self.assertEqual(score(self.db, RESULTS, "match1", "R1", 8), "credited")
        self.assertEqual(score(self.db, RESULTS, "match1", "R1", 8), "repeat")
        self.assertEqual(self.db.execute("SELECT SUM(points) FROM scores").fetchone()[0], 8)

    def test_mismatch_is_not_a_penalty(self):
        for role, points in (("R2", 8), ("R1", 80), ("R1", -1), ("R1", 8.0)):
            self.assertEqual(score(self.db, RESULTS, "match1", role, points), "review")
        self.assertEqual(score(self.db, RESULTS, "match1", "R1", 8), "credited")

    def test_changed_authoritative_result_requires_review(self):
        score(self.db, RESULTS, "match1", "R1", 8)
        revised = {"match1": ("R1", 9)}
        self.assertEqual(score(self.db, revised, "match1", "R1", 9), "review")
        self.assertEqual(self.db.execute("SELECT points FROM scores").fetchone()[0], 8)

    def test_missing_match(self):
        self.assertEqual(score(self.db, RESULTS, "unknown", "R1", 8), "review")
