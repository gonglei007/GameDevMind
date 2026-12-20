import unittest
from demo import OWNERS, PRESENT
from planning import owners


class RoleTests(unittest.TestCase):
    def test_named_decision(self):
        self.assertEqual(owners(OWNERS, PRESENT)["reopen"], "lead")

    def test_missing_and_duplicate(self):
        for rows in (OWNERS[:-1], OWNERS + [("reopen", "ops", "dev", "qa")]):
            with self.assertRaises(ValueError):
                owners(rows, PRESENT)

    def test_executor_or_decider_cannot_review(self):
        for person in ("ops", "lead"):
            with self.assertRaisesRegex(ValueError, "conflict"):
                owners(OWNERS[:-1] + [("reopen", "lead", "ops", person)], PRESENT)

    def test_explicit_delegate(self):
        present = (PRESENT - {"lead"}) | {"backup"}
        with self.assertRaisesRegex(ValueError, "unavailable"):
            owners(OWNERS, present)
        rows = [(a, "backup" if d == "lead" else d, e, r) for a, d, e, r in OWNERS]
        self.assertEqual(owners(rows, present)["reopen"], "backup")
