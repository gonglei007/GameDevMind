from contextlib import closing
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from incident import Alarm, Arena, decision, replay, steps_to_clear


class IncidentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = replay()

    def setUp(self):
        self.report = deepcopy(self.baseline)
        self.steps = self.report["timeline"]
        self.rows = [step["canary"] for step in self.steps]

    def test_matched_load(self):
        for step in self.steps:
            base, probe = step["control"], step["canary"]
            self.assertEqual(base["pending"], 0)
            self.assertEqual(base["config"], "c7")
            self.assertEqual(base["build"], probe["build"])
            self.assertEqual(base["settled"], 2)
            self.assertEqual(base["settled"], probe["settled"])
            self.assertEqual([v["truth"] for v in base["views"]], [v["truth"] for v in probe["views"]])

    def test_detection_mitigation_recovery(self):
        self.assertEqual([s["pending"] for s in self.rows], [1, 2, 3, 4, 2, 0, 0, 0])
        self.assertEqual([s["confirmed"] for s in self.rows], [1, 1, 1, 1, 4, 4, 2, 2])
        self.assertEqual(self.report["first_alarm"], 3)
        self.assertEqual(self.report["rollback"], 4)
        self.assertEqual(self.report["estimated_drain_steps"], 2)
        self.assertTrue(self.rows[5]["alert"])
        self.assertEqual(self.report["first_review"], 6)
        self.assertEqual([s["gate"] for s in self.steps], ["hold"] * 6 + ["review"] * 2)

    def test_distinct_roles_not_samples(self):
        self.assertEqual(self.report["control"]["mismatches"], 0)
        self.assertEqual(self.report["canary"], {"roles": ["blue", "red"], "samples": 16,
                                                 "mismatches": 9})
        self.assertEqual(self.rows[3]["views"][0], {"role": "blue", "truth": [4, 4], "shown": [2, 2]})
        self.assertIsNone(self.rows[0]["views"][0]["shown"])

    def test_no_change(self):
        report = replay(0)
        self.assertIsNone(report["first_alarm"])
        self.assertEqual(report["first_review"], 1)
        self.assertEqual(report["canary"], report["control"])

    def test_no_rollback(self):
        report = replay(8)
        self.assertIsNone(report["first_review"])
        self.assertIsNone(report["rollback"])
        self.assertEqual(report["timeline"][-1]["canary"]["pending"], 8)
        self.assertEqual(report["canary"]["mismatches"], 15)

    def test_late_recovery_has_no_second_sample(self):
        report = replay(5)
        self.assertEqual(report["estimated_drain_steps"], 3)
        self.assertEqual(report["timeline"][-1]["canary"]["pending"], 0)
        self.assertIsNone(report["first_review"])

    def test_not_enough_capacity(self):
        for rate in (1, 2):
            self.assertIsNone(steps_to_clear(4, 2, rate))
        self.assertEqual(steps_to_clear(4, 2, 3), 4)

    def test_missing_and_out_of_order_samples(self):
        for rows in ([], self.steps[6:7], self.steps[5::2], self.steps[6:][::-1], [self.steps[6]] * 2):
            self.assertEqual(decision(rows), "hold")
        del self.steps[5]["control"]
        self.assertEqual(decision(self.steps[:7]), "hold")
        self.assertEqual(decision(self.steps), "review")

    def test_incomplete_telemetry(self):
        for field in ("confirmed", "budget", "config", "build", "consistent", "alert", "views", "oldest"):
            with self.subTest(field=field):
                row = self.rows[-1]
                saved = row.pop(field)
                self.assertEqual(decision(self.steps), "hold")
                row[field] = saved

    def test_control_can_block_review(self):
        self.steps[6]["control"]["consistent"] = False
        self.assertEqual(decision(self.steps), "hold")

    def test_equal_but_stale_views(self):
        view = self.rows[-1]["views"][0]
        view["truth"] = view["shown"] = [7, 7]
        self.assertEqual(decision(self.steps), "hold")

    def test_empty_queue_but_missing_view(self):
        with TemporaryDirectory() as folder, closing(Arena(Path(folder) / "lab.db")) as arena:
            arena.admit("red-0", "red", 1, 5, 0)
            arena.settle(0, 1)
            arena.consume(1)
            with arena.db:
                arena.db.execute("DELETE FROM board WHERE role='red'")
            self.assertEqual(arena.observe(0), (0, 0, False))
            self.assertTrue(Alarm().sample(*arena.observe(0)))

    def test_missing_ack_with_correct_projection(self):
        with TemporaryDirectory() as folder, closing(Arena(Path(folder) / "lab.db")) as arena:
            arena.admit("blue-0", "blue", 1, 5, 0)
            arena.settle(0, 1)
            arena.deliver("blue-0", lose_ack=True)
            self.assertEqual(arena.observe(2), (1, 2, True))
            self.assertTrue(Alarm().sample(*arena.observe(2)))
            arena.consume(1)
            self.assertEqual(arena.observe(3), (0, 0, True))
            self.assertEqual(arena.db.execute("SELECT total FROM scores").fetchone(), (1,))

    def test_invalid_step(self):
        for tick in (-1, 9, 1.5, True):
            with self.assertRaises(ValueError):
                replay(tick)


if __name__ == "__main__":
    unittest.main()
