from dataclasses import replace
from pathlib import Path
import sqlite3
from contextlib import closing
import sys
import unittest

from growth import Event, account_rows, fixture, replay, standardized, summarize

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "artile-sample-code/06-operations/03-analytics"))
from game_analytics import DailyMetrics, GameAnalytics


class GrowthTests(unittest.TestCase):
    def setUp(self):
        self.roster, self.events = fixture()

    def rows(self, cutoff=72):
        return account_rows(self.roster, self.events, cutoff)

    def test_shared_weights_and_small_cell(self):
        a, b = replay()["revised"]["groups"].values()
        for weight in range(101):
            self.assertGreater(standardized(a, weight), standardized(b, weight))
        self.events.append(Event("what-if", "B9", "login", 26, 27))
        changed = summarize([r for r in self.rows() if r["arm"] == "B"])
        self.assertEqual(standardized(changed, 50), .6875)
        self.assertGreater(standardized(changed, 66), standardized(a, 66))
        self.assertLess(standardized(changed, 67), standardized(a, 67))
        self.assertIsNone(standardized(summarize(self.rows()[:1]), 50))
        for bad in (-1, 101, True):
            with self.assertRaises(ValueError):
                standardized(a, bad)

    def test_dashboard_slots(self):
        checks = replay()["checks"]
        self.assertEqual(checks["visible"], [.5, 1])
        self.assertEqual(checks["people"]["B7"], ["organic", False, True])
        self.assertEqual(len(checks["timeline"]), 25)
        for hour, back, gross, net, payers in checks["timeline"]:
            self.assertEqual(back, 6 if hour <= 51 else 7)
            self.assertEqual((gross, net, payers), (1800, 1800 if hour <= 53 else 900, 1))

    def test_mix_reversal(self):
        groups = replay()["revised"]["groups"]
        a, b = groups["A"], groups["B"]
        self.assertEqual((a["d1"], b["d1"]), (0.4, 0.7))
        self.assertEqual((a["equal_mix"], b["equal_mix"]), (0.625, 0.4375))
        for source in ("organic", "ad"):
            self.assertGreater(a["sources"][source]["rate"], b["sources"][source]["rate"])

    def test_coverage_is_not_assignment(self):
        groups = replay()["revised"]["groups"]
        self.assertEqual([(g["n"], g["seen"]) for g in groups.values()], [(10, 8), (10, 6)])
        b7 = next(r for r in self.rows() if r["user"] == "B7")
        self.assertFalse(b7["seen"])
        self.assertTrue(b7["d1"])

    def test_cutoff(self):
        self.assertEqual([summarize(self.rows(t))["back"] for t in (48, 51, 52, 72)], [10, 10, 11, 11])
        with self.assertRaises(ValueError):
            self.rows(47)

    def test_midnight(self):
        self.events = [Event(str(t), "A1", "login", t, t) for t in (23, 48)]
        self.assertEqual(summarize(self.rows())["back"], 0)
        self.events.append(Event("d1", "A1", "login", 24, 24))
        self.assertEqual(summarize(self.rows())["back"], 1)

    def test_retries_and_order(self):
        expected = self.rows()
        self.events = list(reversed(self.events * 2))
        self.assertEqual(self.rows(), expected)

    def test_changed_event(self):
        self.events.append(replace(self.events[0], user="B1"))
        with self.assertRaisesRegex(ValueError, "conflict"):
            self.rows()

    def test_changed_payment(self):
        self.events.append(Event("extra", "B1", "pay", 18, 23, 900, "o3"))
        with self.assertRaisesRegex(ValueError, "conflict"):
            self.rows()

    def test_refund_reverses_ranking(self):
        data = replay()
        a, b = data["revised"]["groups"].values()
        self.assertEqual((a["payers"], b["payers"]), (2, 1))
        self.assertEqual((a["gross"], b["gross"]), (1200, 1800))
        self.assertEqual(data["early"]["groups"]["B"]["net"], 1800)
        self.assertEqual((a["net_per_assigned"], b["net_per_assigned"]), (120, 90))

    def test_bad_refund(self):
        for user, amount, order in [("A1", 1, "o3"), ("B1", 301, "o3"), ("B1", 1, "missing")]:
            with self.subTest(user=user, amount=amount, order=order):
                event = Event("other", user, "refund", 41, 42, amount, order)
                with self.assertRaisesRegex(ValueError, "refund"):
                    account_rows(self.roster, self.events + [event], 72)

    def test_no_support(self):
        self.assertIsNone(summarize([])["d1"])
        self.assertIsNone(summarize(self.rows()[:1])["equal_mix"])

    def test_article_sql(self):
        article = Path(__file__).resolve().parents[5] / "mds/2.技术能力/2.2.2.数据库.md"
        section = article.read_text(encoding="utf-8").split("### 两次登录和两笔订单会连出几行", 1)[1]
        sql = section.split("```sql", 1)[1].split("```", 1)[0]
        rows = self.rows()
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE roster(uid TEXT PRIMARY KEY, arm TEXT);
                CREATE TABLE d1_login(uid TEXT);
                CREATE TABLE orders(uid TEXT, net_cents INTEGER);
            """)
            db.executemany("INSERT INTO roster VALUES (?,?)",
                           [(r["user"], r["arm"]) for r in rows])
            db.executemany("INSERT INTO d1_login VALUES (?)",
                           [(e.user,) for e in self.events if e.kind == "login" and 24 <= e.at < 48])
            db.executemany("INSERT INTO orders VALUES (?,?)",
                           [("A1", 600), ("A3", 600), ("B1", 300), ("B1", 600)])
            expected = []
            for arm in ("A", "B"):
                group = summarize([r for r in rows if r["arm"] == arm])
                expected.append((arm, group["n"], group["back"], group["net"]))
            self.assertEqual(sorted(db.execute(sql)), expected)

    def test_unknown_user(self):
        self.events.append(Event("x", "other", "login", 24, 24))
        with self.assertRaises(ValueError):
            self.rows()


class PeriodTests(unittest.TestCase):
    def setUp(self):
        self.game = g = GameAnalytics()
        a, b, c = "2025-01-01", "2025-01-02", "2025-01-03"
        g.daily_metrics = [DailyMetrics(d) for d in (a, b, c)]
        g.daily_logins.update({a: {1, 2}, b: {1, 3}, c: {1, 4}})
        g.user_registry.update({1: a, 2: a, 3: b, 4: c})
        g.payments.update({1: [(a, 6), (b, 6), (c, 12)], 4: [(c, 8)]})

    def test_unique_period(self):
        self.assertEqual(self.game.calculate_arpu_arppu(),
                         dict(total_revenue=32, arpu=8, arppu=16, pay_rate="50.0%"))

    def test_window_and_weighting(self):
        value = self.game.calculate_ltv(2)
        self.assertEqual(value["by_cohort"], {"2025-01-01": 6, "2025-01-02": 0})
        self.assertEqual(value["avg_ltv"], 4)
        self.assertEqual(value["latest_ltv"], 0)
        self.assertIsNone(self.game.calculate_ltv(4)["avg_ltv"])
        with self.assertRaises(ValueError):
            self.game.calculate_ltv(0)

    def test_missing_day(self):
        del self.game.daily_logins["2025-01-02"]
        self.assertFalse(self.game.calculate_ltv(3)["by_cohort"])

    def test_empty_and_zero(self):
        self.assertIsNone(GameAnalytics().calculate_arpu_arppu()["arpu"])
        self.game.payments.clear()
        self.assertIsNone(self.game.calculate_arpu_arppu()["arppu"])
        self.assertEqual(self.game.calculate_arpu_arppu()["arpu"], 0)
        self.assertIn("无样本", self.game.report())


if __name__ == "__main__":
    unittest.main()
