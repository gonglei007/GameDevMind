from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, redirect_stdout
from dataclasses import replace
from datetime import timedelta, timezone
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from review import NOW, Profile, admission, missing, open_book, reserve, resolve, review_scores, run, seed, usage


class SafetyTests(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.path = Path(root.name) / "lab.db"
        self.db = open_book(self.path)
        self.addCleanup(self.db.close)
        self.p = Profile("P", 15)

    def test_service_boundaries(self):
        for h, m, expected in [(19, 59, "closed"), (20, 0, "allow"),
                               (20, 59, "allow"), (21, 0, "closed")]:
            when = NOW.replace(hour=h, minute=m).astimezone(timezone.utc)
            self.assertEqual(admission(self.p, when), expected)

    def test_unknown_calendar_and_missing_zone(self):
        self.assertEqual(admission(self.p, NOW.replace(day=17)), "closed")
        self.assertEqual(admission(self.p, NOW.replace(day=19)), "calendar")
        with self.assertRaises(ValueError):
            admission(self.p, NOW.replace(tzinfo=None))

    def test_unknown_status(self):
        for p in [replace(self.p, verified=False), Profile("P", -1), Profile("", 18)]:
            self.assertEqual(reserve(self.db, p, "A", 10, NOW), "verify")

    def test_guardian_threshold(self):
        self.assertEqual(admission(Profile("P", 13), NOW), "guardian")
        self.assertEqual(admission(Profile("P", 13, guardian=True), NOW), "allow")
        self.assertEqual(admission(Profile("P", 14), NOW), "allow")

    def test_recharge_age_boundaries(self):
        for age, amount, expected in [(7, 1, "no_purchase"), (8, 5000, "held"),
                                      (15, 5001, "single_limit"), (16, 5001, "held"),
                                      (17, 10001, "single_limit"), (18, 1, "adult_policy")]:
            user = Profile(str(age), age, guardian=True)
            self.assertEqual(reserve(self.db, user, str(age), amount, NOW), expected)

    def test_demo_daily_limit(self):
        p = Profile("P", 16)
        self.assertEqual(reserve(self.db, p, "A", 6000, NOW), "held")
        self.assertEqual(reserve(self.db, p, "B", 1, NOW), "day_limit")

    def test_month_boundary(self):
        seed(self.db)
        self.assertEqual(reserve(self.db, self.p, "a", 4000, NOW), "held")
        self.assertEqual(usage(self.db, "P", "2026-12-18"), (6000, 20000))
        self.assertEqual(usage(self.db, "P", "2027-01-01"), (0, 0))

    def test_month_alone(self):
        seed(self.db)
        with self.db:
            self.db.execute("INSERT INTO charges VALUES('older','P','2026-12-12',1000,'paid')")
        self.assertEqual(reserve(self.db, self.p, "a", 3001, NOW), "month_limit")

    def test_bad_amounts(self):
        for cents in (0, -1, True, 10.5):
            with self.assertRaises(ValueError):
                reserve(self.db, self.p, "a", cents, NOW)

    def test_two_connections(self):
        seed(self.db)
        barrier = Barrier(2, timeout=8)

        def attempt(oid):
            with closing(open_book(self.path)) as db:
                barrier.wait()
                return reserve(db, self.p, oid, 3000, NOW)

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(attempt, ["a", "b"]), ["held", "day_limit"])
        self.assertEqual(usage(self.db, "P", "2026-12-18"), (5000, 19000))

    def test_retry_and_conflict(self):
        for _ in range(2):
            self.assertEqual(reserve(self.db, self.p, "a", 3000, NOW), "held")
        with self.assertRaises(ValueError):
            reserve(self.db, self.p, "a", 50, NOW)
        with self.assertRaises(ValueError):
            reserve(self.db, Profile("Q", 16), "a", 3000, NOW)
        self.assertEqual(usage(self.db, "P", "2026-12-18"), (3000, 3000))

    def test_unknown_holds_until_confirmed_void(self):
        seed(self.db)
        reserve(self.db, self.p, "a", 3000, NOW)
        self.assertEqual(resolve(self.db, "a", "unknown"), "held")
        self.assertEqual(reserve(self.db, self.p, "b", 3000, NOW), "day_limit")
        self.assertEqual(resolve(self.db, "a", "void"), "void")
        self.assertEqual(reserve(self.db, self.p, "b", 3000, NOW), "held")
        self.assertEqual(resolve(self.db, "a", "paid"), "review")

    def test_paid_and_void_conflict(self):
        reserve(self.db, self.p, "a", 3000, NOW)
        self.assertEqual(resolve(self.db, "a", "paid"), "paid")
        self.assertEqual(resolve(self.db, "a", "void"), "review")
        self.assertEqual(resolve(self.db, "missing", "paid"), "review")
        self.assertEqual(usage(self.db, "P", "2026-12-18"), (3000, 3000))

    def test_score_isolated_from_orders(self):
        self.assertEqual(review_scores(self.db), ["credited", "repeat", "review"])
        self.assertEqual(self.db.execute("SELECT SUM(points) FROM scores").fetchone()[0], 8)
        self.assertEqual(usage(self.db, "P", "2026-12-18"), (0, 0))

    def test_walkthrough(self):
        out = StringIO()
        with redirect_stdout(out):
            run()
        self.assertEqual(out.getvalue().splitlines(), [
            "entry allow closed", "score credited repeat review", "orders held day_limit held",
            "reopen paid paid (5000, 19000)", "pending [('partner', 'stats-v2', 'region', 'metrics')]"])


class PrivacyTests(unittest.TestCase):
    scope = ("demo-market", "build-7")
    flow = ("stats-v2", "region", "metrics")
    observed = {"ops": [flow], "partner": [flow]}

    def record(self, dest):
        return (self.scope, dest, self.flow, "team", "doc", NOW, NOW + timedelta(days=1))

    def test_new_recipient(self):
        records = [self.record("ops")]
        self.assertEqual(missing(self.scope, self.observed, records, NOW), [("partner", *self.flow)])
        records.append(self.record("partner"))
        self.assertEqual(missing(self.scope, self.observed, records, NOW), [])

    def test_empty_or_unknown_recipient(self):
        for observed in ({}, {"": [self.flow]}, {"partner": []}):
            with self.assertRaises(ValueError):
                missing(self.scope, observed, [], NOW)
        with self.assertRaises(ValueError):
            missing(self.scope, self.observed, [self.record("unknown")], NOW)

    def test_expiry_and_other_build(self):
        record = self.record("ops")
        for scope, when in [(self.scope, NOW + timedelta(days=1)), (("demo-market", "build-8"), NOW)]:
            with self.assertRaises(ValueError):
                missing(scope, self.observed, [record], when)
