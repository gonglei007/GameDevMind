from pathlib import Path
import tempfile
import unittest

from arena import Arena
from drills import Alarm, drain_run, steps_to_clear


class OperationsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a = Arena(Path(tmp.name) / "arena.db")
        self.addCleanup(self.a.close)

    def test_slow_then_recover_under_continued_input(self):
        history = drain_run(self.a)
        self.assertEqual([s[2] for s in history], [1, 2, 3, 4, 2, 0, 0, 0])
        self.assertEqual([s[5] for s in history], [False, False, False, True, True, True, False, False])
        self.assertEqual(self.a.observe(8), (0, 0, True))

    def test_paused_consumer_age_alarm(self):
        self.a.admit("M", "R", 1, 10, 0)
        self.a.settle(0, 1)
        self.assertEqual(self.a.consume(0), 0)
        self.assertTrue(Alarm().sample(*self.a.observe(2)))
        self.assertEqual(self.a.consume(1), 1)

    def test_empty_queue_does_not_prove_recovery(self):
        with self.a.db:
            self.a.db.execute("INSERT INTO board VALUES('R',1,5)")
        alarm = Alarm()
        self.assertTrue(alarm.sample(*self.a.observe(2)))
        self.assertTrue(alarm.sample(0, 0, True))
        self.assertTrue(alarm.sample(0, 0, False))
        self.assertTrue(alarm.sample(0, 0, True))
        self.assertFalse(alarm.sample(0, 0, True))

    def test_drain_requires_positive_net_capacity(self):
        self.assertEqual(steps_to_clear(4, 2, 4), 2)
        self.assertEqual(steps_to_clear(5, 2, 4), 3)
        self.assertIsNone(steps_to_clear(4, 2, 2))
        self.assertIsNone(steps_to_clear(4, 2, 1))
        self.assertEqual(steps_to_clear(0, 2, 2), 0)
