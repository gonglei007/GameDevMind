from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
import sqlite3
import unittest

from regions import DAY, DE, JP, Receipt, bounds, calendar, claim, connect, place, quote, replay, settle


class RegionTests(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)
        place(self.db, "o1", "r1", "EU", DE, DE, "DE", "ja")
        self.paid = Receipt("o1", "tx1", "store-a", "DE", "pass.de", "EUR", 499, "paid")

    def test_ui_locale_never_selects_currency(self):
        for language in ("de", "ja", "en"):
            item = quote(DE, DE, "DE", language)
            self.assertEqual((item["sku"], item["currency"], item["minor"]), ("pass.de", "EUR", 499))
        self.assertEqual(quote(JP, JP, "JP", "ja")["minor"], 800)

    def test_missing_or_changed_template(self):
        for catalog in ({}, {"ja": "コイン"}, {"ja": "{amount}"}, {"ja": "{count}{count}"},
                        {"ja": "{count:03}"}, {"ja": "{count"}):
            with self.subTest(catalog=catalog), self.assertRaises(ValueError):
                quote(DE, DE, "DE", "ja", catalog)

    def test_recheck_changes(self):
        for field in ("market", "build", "channel", "package", "recipient", "sku", "currency", "minor"):
            changed = replace(DE, **{field: 500 if field == "minor" else "changed"})
            with self.subTest(field=field), self.assertRaises(ValueError):
                quote(changed, DE, changed.market, "de")

    def test_wrong_store_or_approval(self):
        for store, approval in [("JP", DE), ("DE", JP), ("DE", None)]:
            with self.assertRaises(ValueError):
                quote(DE, approval, store, "ja")

    def test_regional_pause(self):
        paused = replace(DE, sales=False)
        with self.assertRaises(ValueError):
            place(self.db, "o2", "r1", "EU", paused, paused, "DE", "de")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM orders").fetchone()[0], 1)
        self.assertEqual(quote(JP, JP, "JP", "ja")["currency"], "JPY")
        self.assertEqual(settle(self.db, self.paid), "granted")

    def test_pending_then_paid(self):
        waiting = replace(self.paid, state="pending")
        self.assertEqual(settle(self.db, waiting), "wait")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM grants").fetchone()[0], 0)
        self.assertEqual(settle(self.db, self.paid), "granted")
        self.assertEqual(settle(self.db, waiting), "repeat")
        self.assertEqual(settle(self.db, self.paid), "repeat")
        self.assertEqual(self.db.execute("SELECT * FROM grants").fetchall(), [("o1", "r1", "EU", 100)])

    def test_mismatch_before_delivery(self):
        for field, value in (("order", "bad"), ("channel", "store-b"), ("market", "JP"),
                             ("sku", "pass.jp"), ("currency", "JPY"), ("minor", 49900),
                             ("txn", ""), ("state", "refunded")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                settle(self.db, replace(self.paid, **{field: value}))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM grants").fetchone()[0], 0)

    def test_second_transaction_and_refund_need_review(self):
        settle(self.db, self.paid)
        with self.assertRaises(ValueError):
            settle(self.db, replace(self.paid, txn="tx2"))
        with self.assertRaises(ValueError):
            settle(self.db, replace(self.paid, state="refunded"))

    def test_transaction_cannot_move_to_another_order(self):
        settle(self.db, self.paid)
        place(self.db, "o2", "r2", "JP", DE, DE, "DE", "de")
        with self.assertRaises(sqlite3.IntegrityError):
            settle(self.db, replace(self.paid, order="o2"))
        self.assertIsNone(self.db.execute("SELECT txn FROM orders WHERE id='o2'").fetchone()[0])

    def test_atomic_on_grant_error(self):
        self.db.execute("""CREATE TRIGGER refuse BEFORE INSERT ON grants
                            BEGIN SELECT RAISE(ABORT,'test outage'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            settle(self.db, self.paid)
        self.assertIsNone(self.db.execute("SELECT txn FROM orders").fetchone()[0])
        self.db.execute("DROP TRIGGER refuse")
        self.assertEqual(settle(self.db, self.paid), "granted")

    def test_hours(self):
        self.assertEqual(calendar("EU", DAY)["hours"], 25)
        self.assertEqual(calendar("EU", date(2026, 3, 29))["hours"], 23)
        self.assertEqual(calendar("JP", DAY)["hours"], 24)

    def test_endpoints(self):
        for home in ("EU", "JP"):
            start, end = bounds(home, DAY)
            for i, (instant, result) in enumerate(((start - timedelta(seconds=1), "closed"),
                                                    (start, "claimed"),
                                                    (end - timedelta(seconds=1), "claimed"),
                                                    (end, "closed"))):
                self.assertEqual(claim(self.db, home + str(i), home, instant), result)

    def test_same_instant_different_regions(self):
        at = datetime(2026, 10, 25, 15, tzinfo=UTC)
        self.assertEqual(claim(self.db, "r1", "EU", at), "claimed")
        self.assertEqual(claim(self.db, "r2", "JP", at), "closed")
        with self.assertRaises(ValueError):
            claim(self.db, "r3", "JP", at.replace(tzinfo=None))

    def test_sample_slots_match_actual_claims(self):
        data = replay()["samples"]
        for home, samples in data[DAY.isoformat()].items():
            self.assertEqual(len(samples), 69)
            for i, sample in enumerate(samples):
                t = datetime(2026, 10, 25, tzinfo=UTC) + timedelta(minutes=30 * (i - 20))
                status = claim(self.db, f"{home}-{i}", home, t)
                self.assertEqual(status, "claimed" if sample.endswith(" 1") else "closed")
        spring = data["2026-03-29"]["EU"]
        self.assertEqual(sum(s.endswith(" 1") for s in spring), 46)
        self.assertFalse(any(s.startswith("2026-03-29T02:") for s in spring))

    def test_snapshot_counts_survive_conflict(self):
        self.assertEqual(replay()["steps"], [
            ["wait", 1, 0, 0], ["offer unavailable", 1, 0, 0], ["granted", 1, 1, 100],
            ["repeat", 1, 1, 100], ["review second transaction", 1, 1, 100],
        ])

    def test_restart_and_repeated_hour(self):
        data = replay()
        self.assertEqual(data["berlin_local"], ["2026-10-25T02:30:00+02:00", "2026-10-25T02:30:00+01:00"])
        self.assertEqual((data["first"], data["second"], data["claims"]), ("claimed", "repeat", 1))
        self.assertEqual(data["grants"], [["o1", "r1", "EU", 100]])
        self.assertEqual((data["pending"], data["paid"], data["retry"]), ("wait", "granted", "repeat"))
        self.assertEqual(data["new_order"], "offer unavailable")


if __name__ == "__main__":
    unittest.main()
