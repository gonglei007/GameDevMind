import unittest
from dataclasses import replace

from coop_plan import Candidate, Record, REQUIRED, WINDOW, review, schedule, schedules, tasks


class WindowTests(unittest.TestCase):
    def test_two_orders_do_not_mutate_dependencies(self):
        graph = tasks()
        self.assertEqual(schedule(graph)[0], 8)
        result = schedules(graph)
        self.assertEqual(result["ui_test"], (9, ("rules", "client", "ui_test",
                                                 "state_test", "joint", "review")))
        self.assertEqual(result["state_test"][0], 10)
        self.assertEqual(graph, tasks())

    def test_scope_reverses_preferred_order(self):
        graph = tasks(animation=True)
        self.assertEqual(schedule(graph)[0], WINDOW)
        result = schedules(graph)
        self.assertEqual(result["ui_test"][0], 11)
        self.assertEqual(result["state_test"][0], 10)
        self.assertEqual(schedules(graph, testers=2)["parallel"][0], WINDOW)

    def test_delay_consumes_wait_before_moving_finish(self):
        for delay, finish in ((0, 9), (1, 9), (2, 10)):
            self.assertEqual(schedules(tasks(delay=delay))["ui_test"][0], finish)

    def test_compare_against_all_start_times(self):
        # 独立枚举起点，检查等待、串行占用和最终两天的交接。
        for animation in (False, True):
            for delay in range(5):
                ui_ready, state_ready = 3 + 2 * animation, 4 + delay
                for testers in (1, 2):
                    earliest = min(
                        max(a, b) + 4
                        for a in range(ui_ready, 15)
                        for b in range(state_ready, 15)
                        if testers == 2 or abs(a - b) >= 2
                    )
                    choices = schedules(tasks(animation, delay), testers)
                    self.assertEqual(min(days for days, _ in choices.values()), earliest)

    def test_invalid_estimates(self):
        for delay in (True, -1, 0.5):
            with self.assertRaises(ValueError):
                tasks(delay=delay)
        for testers in (True, 0, 3):
            with self.assertRaises(ValueError):
                schedules(tasks(), testers)

    def test_missing_or_cyclic_dependency(self):
        for dependency in ("missing", "review"):
            with self.assertRaises(ValueError):
                schedules({**tasks(), "rules": (1, (dependency,))})


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.target = Candidate("R17-v1", "rc2", "p3", "c8")
        self.rows = [Record(key, self.target, "qa", "lead", True) for key in REQUIRED]

    def test_complete(self):
        self.assertEqual(set(REQUIRED), {"return", "expired", "finished", "repeat"})
        self.assertEqual(review(self.target, reversed(self.rows)), "ready-for-review")

    def test_each_input_is_bound(self):
        for field in ("requirement", "build", "protocol", "config"):
            changed = replace(self.target, **{field: "next"})
            self.assertEqual(review(changed, self.rows), "stale")
            with self.assertRaises(ValueError):
                review(replace(self.target, **{field: " "}), self.rows)

    def test_mixed_records(self):
        old = replace(self.rows[1], candidate=replace(self.target, config="c7"))
        self.rows[1] = old
        self.assertEqual(review(self.target, self.rows), "stale")

    def test_missing_duplicate_and_unexpected(self):
        self.assertEqual(review(self.target, self.rows[1:]), "missing")
        for key in ("return", "unknown"):
            self.assertEqual(review(self.target, self.rows[:-1] + [replace(self.rows[-1], case=key)]),
                             "invalid-case")

    def test_independent_review(self):
        for reviewer in ("qa", " qa ", ""):
            self.rows[0] = replace(self.rows[0], reviewer=reviewer)
            self.assertEqual(review(self.target, self.rows), "needs-reviewer")

    def test_failure_is_not_a_schedule_result(self):
        for passed in (False, 1, None):
            self.rows[-1] = replace(self.rows[-1], passed=passed)
            self.assertEqual(review(self.target, self.rows), "failed:repeat")


if __name__ == "__main__":
    unittest.main()
