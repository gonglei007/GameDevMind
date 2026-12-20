import unittest
from planning import debt_status


class DebtTests(unittest.TestCase):
    def test_due_day(self):
        self.assertEqual(debt_status("ops", 7, 6, 1), "track")
        self.assertEqual(debt_status("ops", 7, 7, 1), "review")

    def test_cost_triggers_early(self):
        self.assertEqual(debt_status("ops", 7, 3, 4), "review")

    def test_no_automatic_close_at_deadline(self):
        self.assertEqual(debt_status("ops", 7, 8, 0, retired=True), "review")
        self.assertEqual(debt_status("ops", 7, 8, 0, regression=True), "review")
        self.assertEqual(debt_status("ops", 7, 8, 1, retired=True, regression=True), "review")
        self.assertEqual(debt_status("ops", 7, 8, 0, retired=True, regression=True), "closed")

    def test_invalid_record(self):
        for owner, hours in (("", 1), ("ops", -1), ("ops", True)):
            with self.assertRaises(ValueError):
                debt_status(owner, 7, 2, hours)
