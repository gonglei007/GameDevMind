from dataclasses import replace
import unittest

from publishing import Click, attribute, economics, fixture, holdout, replay, report


class PublishingTests(unittest.TestCase):
    def setUp(self):
        self.data = fixture()

    def test_funnel(self):
        a, b, other = report(self.data, 72)["groups"].values()
        self.assertEqual((a["ctr"], b["ctr"]), (0.04, 0.02))
        self.assertEqual((a["open_rate"], b["open_rate"]), (0.10, 0.25))
        self.assertEqual((a["opens"], b["opens"], other["opens"]), (40, 50, 1))
        self.assertEqual((a["wins"], b["wins"]), (10, 25))
        self.assertEqual((a["cpo"], b["cpo"]), (15, 12))
        self.assertEqual((a["cpw"], b["cpw"]), (60, 24))

    def test_late_reallocation(self):
        a, b = report(self.data, 55), report(self.data, 56)
        self.assertEqual([r["owners"]["i41"] for r in [a, b]], ["A", "B"])
        self.assertEqual([r["groups"]["B"]["balance"] for r in [a, b]], [-38, 60])
        for key in ("opens", "wins", "gross", "refund", "fee", "service"):
            self.assertEqual(sum(g[key] for g in a["groups"].values()),
                             sum(g[key] for g in b["groups"].values()))

    def test_short_window_keeps_unassigned_value(self):
        early = report(self.data, 55, window=7)
        self.assertEqual(early["owners"]["i41"], "unknown")
        self.assertEqual(early["groups"]["unknown"]["gross"], 120)
        for row in replay()["checks"]["routes"]:
            self.assertEqual(sum(row["opens"]), 91)
            self.assertEqual(sum(row["balances"]) + row["other"], -300)
        self.assertEqual(report(self.data, 55, window=8)["owners"]["i41"], "A")
        self.assertEqual(report(self.data, 56, window=2)["owners"]["i41"], "B")

    def test_cost_and_control_thresholds(self):
        rows = replay()["checks"]
        self.assertEqual([c["balance"] for c in rows["costs"]], [-360, 0, 60, 0])
        self.assertEqual([c["incremental_roi"] for c in rows["trials"]], [-.125, -.125, 0, 0])

    def test_click_boundaries(self):
        for hour, expected in [(5, "unknown"), (6, "A"), (29, "A"), (30, "unknown"), (31, "unknown")]:
            with self.subTest(hour=hour):
                click = Click("k", "u", "A", hour, 35)
                self.assertEqual(attribute({"u": 30}, [click], 48)["u"], expected)

    def test_retries_preserve_results(self):
        before = report(self.data, 72)
        self.data["clicks"] = list(reversed(self.data["clicks"] * 2))
        self.data["wins"] *= 2
        self.assertEqual(report(self.data, 72), before)

    def test_conflicting_retry(self):
        self.data["clicks"].append(replace(self.data["clicks"][0], creative="B"))
        with self.assertRaisesRegex(ValueError, "invalid click"):
            report(self.data, 72)

    def test_tied_creatives(self):
        self.data["clicks"].append(Click("new", "i41", "A", 28, 39))
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            report(self.data, 72)

    def test_unmatched_is_not_a_campaign(self):
        self.assertEqual(report(self.data, 72)["owners"]["x"], "unknown")
        self.data["clicks"].append(Click("new", "x", "C", 29, 39))
        with self.assertRaisesRegex(ValueError, "creative"):
            report(self.data, 72)

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            report(self.data, 30)
        with self.assertRaises(ValueError):
            report(self.data, 72, observed_days=6)

    def test_one_statement_per_install(self):
        item = self.data["ledger"].pop()
        with self.assertRaisesRegex(ValueError, "statement"):
            report(self.data, 72)
        self.data["ledger"].extend([item, item])
        with self.assertRaisesRegex(ValueError, "statement"):
            report(self.data, 72)

    def test_over_refund_before_summing(self):
        self.data["ledger"][0]["refund"] = 121
        with self.assertRaisesRegex(ValueError, "statement"):
            report(self.data, 72)

    def test_inconsistent_counts(self):
        self.data["media"]["A"]["clicks"] = 39
        with self.assertRaisesRegex(ValueError, "media"):
            report(self.data, 72)

    def test_missing_denominator(self):
        self.data["wins"].clear()
        self.assertIsNone(report(self.data, 72)["groups"]["A"]["cpw"])
        empty = economics(0, 0, 0, 0, 0, 0)
        self.assertIsNone(empty["gross_roas"])
        self.assertIsNone(empty["roi"])

    def test_costs_and_break_even(self):
        a, b, _ = replay()["revised"]["groups"].values()
        self.assertEqual((a["gross_roas"], b["gross_roas"]), (1.2, 1.8))
        self.assertEqual((a["contribution"], b["contribution"]), (360, 780))
        self.assertEqual(a["roi"], -0.5)
        self.assertAlmostEqual(b["roi"], 1 / 12)
        self.assertEqual(a["balance"] + b["balance"], -300)
        self.assertEqual(economics(660, 120, 1080, 120, 120, 60)["roi"], 0)

    def test_control_denominator(self):
        trial = replay()["separate_trial"]
        self.assertEqual((trial["baseline"], trial["lift"], trial["incremental_roi"]),
                         (450, 630, -0.125))
        self.assertEqual(holdout(1000, 1080, 1000, 450, 720)["lift"], 630)

    def test_no_control_or_cost(self):
        for n, cost in [(0, 720), (500, 0)]:
            with self.assertRaises(ValueError):
                holdout(1000, 1080, n, 225, cost)


if __name__ == "__main__":
    unittest.main()
