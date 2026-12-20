import unittest
from demo import CAPACITY, TASKS
from planning import remaining


class SprintTests(unittest.TestCase):
    def test_total_hides_qa_shortage(self):
        left = remaining(CAPACITY, TASKS, list(TASKS))
        self.assertEqual(sum(left.values()), 1)
        self.assertEqual(left["qa"], -1)

    def test_drop_banner(self):
        self.assertEqual(remaining(CAPACITY, TASKS, ["fix", "verify"]), {"dev": 3, "qa": 1})

    def test_cannot_drop_verify_or_repeat(self):
        for scope in (["fix"], ["fix", "verify", "verify"]):
            with self.assertRaises(ValueError):
                remaining(CAPACITY, TASKS, scope)

    def test_prerequisite_and_estimates(self):
        for budget, deps in (({"qa": 1}, ["external"]), ({"dev": -1}, []),
                             ({"other": 1}, []), ({"dev": 1}, ["verify"])):
            changed = dict(TASKS, fix=(budget, deps))
            with self.assertRaises(ValueError):
                remaining(CAPACITY, changed, ["fix", "verify"])
