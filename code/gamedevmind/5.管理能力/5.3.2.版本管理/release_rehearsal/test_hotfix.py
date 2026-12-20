import unittest
from hotfix import rehearse


class HotfixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_data = rehearse()

    def test_published_and_patch(self):
        amounts = self.run_data["balances"]
        self.assertEqual((amounts["v1.4"], amounts["v1.4.1"]), (20, 10))

    def test_minimal_diff(self):
        self.assertEqual(self.run_data["changed"], ["policy.txt"])

    def test_unreleased_feature_stays_out(self):
        self.assertEqual(self.run_data["patch"], ["policy.txt"])
        self.assertEqual(self.run_data["main"], ["next.txt", "policy.txt"])

    def test_return_fixes_development_not_old_candidate(self):
        amounts = self.run_data["balances"]
        self.assertEqual((amounts["candidate"], amounts["main"]), (20, 10))
