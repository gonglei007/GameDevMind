import unittest
from demo import EVIDENCE
from planning import milestone


class MilestoneTests(unittest.TestCase):
    def test_current(self):
        self.assertEqual(milestone("rc2", EVIDENCE), "evidence complete")

    def test_stale_or_failed(self):
        for version, passed in (("rc1", True), ("rc2", False), ("rc2", "pass")):
            last = ("stop", version, "dev", "qa", passed)
            with self.assertRaisesRegex(ValueError, "unverified: stop"):
                milestone("rc2", EVIDENCE[:-1] + [last])

    def test_missing_and_duplicate(self):
        for rows in (EVIDENCE[:-1], EVIDENCE[:-1] + [EVIDENCE[0]]):
            with self.assertRaises(ValueError):
                milestone("rc2", rows)

    def test_author_cannot_sign(self):
        with self.assertRaisesRegex(ValueError, "independent"):
            milestone("rc2", EVIDENCE[:-1] + [("stop", "rc2", "dev", "dev", True)])
