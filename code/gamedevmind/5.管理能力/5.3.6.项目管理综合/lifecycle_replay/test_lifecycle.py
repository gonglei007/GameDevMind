"""从样本不全、版本错配到停服后仍有争议。"""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from lifecycle import Sunset, forecast, launch, prototype, replay, round_trip, scope


class ProductTest(unittest.TestCase):
    def test_pairs_not_winners(self):
        self.assertFalse(prototype("RRRFFFFF")["slice_trial"])
        self.assertTrue(prototype("RRRRXXXX")["slice_trial"])

    def test_missing_observations(self):
        for records in ("RRRR", "RRRRRRR?"):
            with self.assertRaises(ValueError):
                prototype(records)

    def test_capacity(self):
        self.assertEqual(scope(16, 6, 4, 3), dict(requested_days=18, levels=2, days_left=2))
        self.assertEqual(scope(5, 6, 4, 3)["levels"], 0)
        with self.assertRaises(ValueError):
            scope(10, 6, 0, 3)

    def test_version_region_and_isolation(self):
        checks = {("B2", "B", k): True for k in ("play", "resume", "settle", "fallback")}
        checks["B1", "B", "upgrade"] = True
        checks["B2", "A", "upgrade"] = True
        for outcome in (None, False, "pass"):
            checks["B2", "B", "upgrade"] = outcome
            self.assertEqual(launch("B2", "B", checks, True), ["upgrade"])
        checks["B2", "B", "upgrade"] = True
        self.assertEqual(launch("B2", "B", checks, False), ["isolation"])
        self.assertEqual(launch("B2", "B", checks, True), [])

    def test_ship_only_available_levels(self):
        self.assertEqual([w["short"] for w in forecast(3, [1]*4, 2)], [0, 0, 0, 1])
        self.assertEqual(forecast(0, [0, 1], 1)[0]["shipped"], 0)
        self.assertEqual(forecast(3, [1]*4, 1)[-1]["stock"], 3)

    def test_preserve_unknown_field(self):
        self.assertFalse(round_trip(False))
        self.assertTrue(round_trip(True))

    def test_full_replay(self):
        result = replay()
        self.assertEqual(result["blocked"], {"A": [], "B": ["upgrade"]})
        self.assertEqual(result["sunset"], dict(new_order="rejected", retry="duplicate",
                                                 checks=["pending", "mismatch", "review"]))


class SunsetTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "copy.json"
        self.game = Sunset()
        self.game.accept("O1")
        self.game.accept("O2")
        self.game.record("O1", "V1")

    def verify(self, **overrides):
        args = dict(complete=True, support=True, disputes=[])
        args.update(overrides)
        return self.game.review(self.path, **args)

    def stop(self):
        self.game.stop_sales(notice=True, renewal_checked=True)
        self.game.offline(support=True, owner="ops")

    def test_must_review_before_stop(self):
        for notice, renewal in ((False, True), (True, False)):
            with self.assertRaises(ValueError):
                self.game.stop_sales(notice=notice, renewal_checked=renewal)
        self.assertTrue(self.game.sales)

    def test_cannot_drop_support(self):
        with self.assertRaises(ValueError):
            self.game.offline(support=True, owner="ops")
        self.game.stop_sales(notice=True, renewal_checked=True)
        for support, owner in ((False, "ops"), (True, " ")):
            with self.assertRaises(ValueError):
                self.game.offline(support=support, owner=owner)
        self.assertTrue(self.game.online)

    def test_stop_only_new_orders(self):
        self.stop()
        self.assertEqual(self.game.accept("O1"), "known")
        self.assertEqual(self.game.accept("O3"), "rejected")
        self.assertNotIn("O3", self.game.orders)
        self.assertEqual(self.verify(), "pending")

    def test_late_completion_and_retry(self):
        self.stop()
        self.assertEqual(self.game.record("O2", "V2"), "recorded")
        self.assertEqual(self.game.record("O2", "V2"), "duplicate")
        self.path.write_text(json.dumps(self.game.orders), encoding="utf-8")
        self.assertEqual(self.verify(), "review")

    def test_conflict_blocks_review(self):
        self.stop()
        self.game.record("O2", "V2")
        self.path.write_text(json.dumps(self.game.orders), encoding="utf-8")
        with self.assertRaises(ValueError):
            self.game.record("O2", "V3")
        self.assertEqual(self.game.orders["O2"], "V2")
        self.assertEqual(self.verify(), "hold")

    def test_wrong_order_or_receipt(self):
        for order, receipt in (("O3", "V3"), ("O2", "V1"), ("O2", " ")):
            with self.assertRaises(ValueError):
                self.game.record(order, receipt)
        self.assertIsNone(self.game.orders["O2"])

    def test_external_checks_required(self):
        self.assertEqual(self.verify(), "hold")
        self.stop()
        self.game.record("O2", "V2")
        for args in (dict(complete=False), dict(support=False), dict(disputes=["O1"])):
            self.assertEqual(self.verify(**args), "hold")

    def test_same_count_wrong_mapping(self):
        self.stop()
        self.game.record("O2", "V2")
        for rows in ({"O1": "V1"}, {"O1": "V2", "O2": "V1"}):
            self.path.write_text(json.dumps(rows), encoding="utf-8")
            self.assertEqual(self.verify(), "mismatch")


if __name__ == "__main__":
    unittest.main()
