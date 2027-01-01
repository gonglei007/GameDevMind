import unittest
from contextlib import closing
from campaign import claim, connect
from checks import Push
from demo import BEGIN, END


class ProviderTests(unittest.TestCase):
    def test_late_confirmation_without_reward_replay(self):
        with closing(connect(":memory:")) as db:
            claim(db, "R", "a", BEGIN.date().isoformat(), BEGIN, BEGIN, END)
            push = Push("R/day1")
            push.timeout(push.send())
            push.timeout(push.send())
            self.assertEqual(push.state, "fallback")
            self.assertEqual(push.sent, ["R/day1", "R/day1"])
            push.confirm("R/day1", 1)
            self.assertEqual(push.state, "confirmed")
            self.assertEqual(db.execute("SELECT SUM(amount) FROM grants").fetchone()[0], 10)

    def test_success_prevents_retry(self):
        p = Push("x")
        p.confirm("x", p.send())
        p.timeout(1)
        with self.assertRaises(ValueError):
            p.send()

    def test_wrong_callback_and_stale_timeout(self):
        p = Push("x")
        p.timeout(p.send())
        p.send()
        p.timeout(1)
        p.confirm("y", 1)
        p.confirm("x", 3)
        self.assertEqual(p.state, "waiting")

    def test_attempt_limit(self):
        p = Push("x")
        for _ in range(2):
            p.timeout(p.send())
        with self.assertRaises(ValueError):
            p.send()
