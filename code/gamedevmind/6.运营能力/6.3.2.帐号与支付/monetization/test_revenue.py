from contextlib import redirect_stdout
from dataclasses import replace
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from revenue import Access, Charge, Ledger, run, topups


class RevenueTests(unittest.TestCase):
    def setUp(self):
        self.ledger = Ledger()
        self.paid = Charge("U1", 2, "pack", 600)
        self.period = Access("U1", 1, 4, 34, True)

    def report(self, begin=0, end=30):
        return self.ledger.report(begin, end, {"U1", "U2"}, {"U1"}, {"U1"})

    def test_reopen_replay_and_pending(self):
        with TemporaryDirectory() as root:
            self.assertEqual(topups(Path(root) / "shop.db", self.ledger), 20)
        self.assertEqual(self.report(), ((2, 1, 1, 1, 1), (2, 1200, 0, 1200), (0, 0)))

    def test_duplicate_and_conflict(self):
        for _ in range(2):
            self.ledger.charge("tx", self.paid)
        for other in (replace(self.paid, user="U2"), replace(self.paid, cents=900)):
            with self.assertRaises(ValueError):
                self.ledger.charge("tx", other)
        self.assertEqual(self.report()[1], (1, 600, 0, 600))

    def test_currency_and_units(self):
        for value in (replace(self.paid, currency="USD"), replace(self.paid, cents=6.0)):
            with self.assertRaises(ValueError):
                self.ledger.charge("tx", value)
        with self.assertRaises(ValueError):
            self.ledger.impression("i", "U1", 5, 1000, "USD")

    def test_refund_not_second_payment(self):
        self.ledger.charge("tx", self.paid)
        for _ in range(2):
            self.ledger.refund("tx", 8, 600)
        self.assertEqual(self.report()[1], (1, 600, 600, 0))
        self.assertEqual(self.report()[0][-1], 1)

    def test_later_refund(self):
        self.ledger.charge("tx", self.paid)
        self.ledger.refund("tx", 30, 600)
        self.assertEqual(self.report()[1], (1, 600, 0, 600))
        self.assertEqual(self.report(30, 60)[1], (0, 0, 600, -600))

    def test_unknown_partial_or_early_refund(self):
        self.ledger.charge("tx", self.paid)
        for args in (("other", 4, 600), ("tx", 6, 300), ("tx", 1, 600)):
            with self.assertRaises(ValueError):
                self.ledger.refund(*args)
        self.assertFalse(self.ledger.refunds)

    def test_cancel_and_expire(self):
        self.ledger.update("s", replace(self.period, renew=False))
        self.assertFalse(self.ledger.allowed("s", "U1", 3))
        self.assertTrue(self.ledger.allowed("s", "U1", 4))
        self.assertTrue(self.ledger.allowed("s", "U1", 33))
        self.assertFalse(self.ledger.allowed("s", "U1", 34))
        self.assertFalse(self.ledger.allowed("s", "U2", 33))

    def test_revocation_wins_over_old_snapshot(self):
        self.ledger.update("s", replace(self.period, version=2, revoked=True))
        self.ledger.update("s", self.period)
        self.assertFalse(self.ledger.allowed("s", "U1", 5))

    def test_snapshot_conflict(self):
        self.ledger.update("s", self.period)
        for row in (replace(self.period, renew=False), replace(self.period, version=2, user="U2")):
            with self.assertRaises(ValueError):
                self.ledger.update("s", row)

    def test_renewal_extends_access_once(self):
        self.ledger.update("s", self.period)
        for _ in range(2):
            self.ledger.update("s", replace(self.period, version=2, end=64))
        self.assertTrue(self.ledger.allowed("s", "U1", 34))
        self.assertFalse(self.ledger.allowed("s", "U1", 64))

    def test_renewal_not_a_store_conversion(self):
        self.ledger.charge("tx", Charge("U2", 5, "renew", 1200))
        self.assertEqual(self.report()[0], (2, 1, 1, 0, 1))

    def test_inactive_renewal_only_in_total(self):
        self.ledger.charge("tx", Charge("U3", 5, "renew", 1200))
        self.assertEqual(self.report()[0][-1], 0)
        self.assertEqual(self.report()[1][1], 1200)

    def test_missing_attribution(self):
        self.ledger.charge("tx", replace(self.paid, user="U2"))
        with self.assertRaisesRegex(ValueError, "unattributed"):
            self.report()

    def test_impression_does_not_grant_reward(self):
        for _ in range(2):
            self.ledger.impression("i", "U1", 2, 5000)
        self.assertEqual(self.report()[2], (1, 5000))
        self.assertFalse(self.ledger.rewards)
        with self.assertRaises(ValueError):
            self.ledger.impression("i", "U1", 2, 6000)

    def test_reward_does_not_invent_revenue(self):
        for _ in range(2):
            self.ledger.reward("w", "U1")
        self.assertEqual(len(self.ledger.rewards), 1)
        self.assertEqual(self.report()[2], (0, 0))
        with self.assertRaises(ValueError):
            self.ledger.reward("w", "U2")

    def test_active_revenue_excludes_other_renewals(self):
        self.ledger.charge("a", self.paid)
        self.ledger.charge("b", Charge("U3", 5, "renew", 1200))
        m = self.ledger.metrics(0, 30, {"U1", "U2"}, {"U1"}, {"U1"})
        self.assertEqual(m["arpu"], 3)
        self.assertEqual(m["arppu"], 6)
        self.assertEqual(m["arpu"], m["payer_share"] * m["arppu"])

    def test_zero_denominators(self):
        m = self.ledger.metrics(0, 30, set(), set(), set())
        self.assertTrue(all(v is None for v in m.values()))

    def test_no_visits(self):
        self.assertEqual(self.ledger.report(0, 30, set(), set(), set())[0], (0, 0, 0, 0, 0))

    def test_walkthrough(self):
        out = StringIO()
        with redirect_stdout(out):
            run()
        self.assertEqual(out.getvalue().splitlines(), [
            "gems before refund 20", "S2 renew, day33, day34 False True False",
            "rewards 2", "users (10, 6, 4, 2, 3)", "payments (4, 3600, 600, 3000)",
            "ads (4, 80000)", "metrics 1/3 3/10 18/5 12 20"])
