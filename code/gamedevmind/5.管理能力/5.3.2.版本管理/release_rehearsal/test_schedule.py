import unittest
from demo import DAYS
from planning import schedule


class ScheduleTests(unittest.TestCase):
    def test_longest_path(self):
        self.assertEqual(schedule(DAYS), (6, ("fix", "verify", "publish")))

    def test_parallel_notice_becomes_critical(self):
        self.assertEqual(schedule(dict(DAYS, notice=(6, []))), (7, ("notice", "publish")))

    def test_extra_scope_costs_buffer(self):
        extra = dict(DAYS, banner=(2, ["verify"]), publish=(1, ["notice", "banner"]))
        self.assertEqual(schedule(extra)[0], 8)

    def test_invalid_predecessors(self):
        for task in ((1, ["publish"]), (1, ["missing"]), (-1, [])):
            with self.assertRaises(ValueError):
                schedule(dict(DAYS, fix=task))
