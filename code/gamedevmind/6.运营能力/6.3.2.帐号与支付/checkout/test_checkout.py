from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from checkout import Device, Shop, example


class CheckoutTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "checkout.db"
        self.bill = {}
        self.device = Device()
        self.shop = self.open_shop()
        self.addCleanup(self.shop.close)
        self.a = self.login("ticket-1", "A")

    def open_shop(self):
        return Shop(self.path, self.bill.get, self.device)

    def login(self, ticket, region):
        return self.device.complete(self.device.begin(), ticket, region)

    def paid(self):
        purchase = replace(example(), order_id=self.shop.order(self.a, "click-7"))
        self.bill[purchase.key] = purchase
        return purchase

    def wallets(self):
        return self.shop.db.execute("SELECT * FROM wallets").fetchall()

    def test_old_login_cannot_complete_new_attempt(self):
        first, second = self.device.begin(), self.device.begin()
        self.assertIsNone(self.device.complete(first, "ticket-1", "A"))
        b = self.device.complete(second, "ticket-2", "B")
        self.assertIsNone(self.device.complete(second, "ticket-1", "A"))
        self.assertEqual(self.device.current.user, "U2")
        self.assertTrue(self.device.active(b))

    def test_unverified_ticket_and_wrong_region(self):
        for ticket, region in (("unknown", "A"), ("ticket-1", "B")):
            self.assertIsNone(self.login(ticket, region))
            with self.assertRaises(PermissionError):
                self.shop.order(None, "click-7")

    def test_switch_back_same_identity_new_session(self):
        oid = self.shop.order(self.a, "click-7")
        b = self.login("ticket-2", "B")
        self.assertNotEqual(self.shop.order(b, "click-7"), oid)
        with self.assertRaises(PermissionError):
            self.shop.status(b, oid)
        current = self.login("ticket-1", "A")
        with self.assertRaises(PermissionError):
            self.shop.order(self.a, "click-7")
        self.assertEqual(self.shop.order(current, "click-7"), oid)
        self.assertNotEqual(self.shop.order(current, "click-8"), oid)

    def test_same_intent_different_character(self):
        oid = self.shop.order(self.a, "click-7")
        other = self.login("ticket-1", "C")
        with self.assertRaises(ValueError):
            self.shop.order(other, "click-7")
        with self.assertRaises(PermissionError):
            self.shop.status(other, oid)

    def test_failed_creation_rolls_back_intent(self):
        self.shop.db.execute("""CREATE TRIGGER fail BEFORE INSERT ON orders
            BEGIN SELECT RAISE(ABORT,'fault'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.shop.order(self.a, "click-7")
        self.assertEqual(self.shop.db.execute("SELECT * FROM requests").fetchall(), [])

    def both(self, operation):
        barrier = Barrier(2, timeout=15)

        def once(_):
            with closing(self.open_shop()) as worker:
                barrier.wait()
                return operation(worker)

        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(once, range(2)))

    def test_creation_race_and_reopen(self):
        ids = self.both(lambda worker: worker.order(self.a, "click-7"))
        with closing(self.open_shop()) as reopened:
            self.assertEqual(ids, [reopened.order(self.a, "click-7")] * 2)
            self.assertEqual(reopened.db.execute("SELECT count(*) FROM orders").fetchone(), (1,))

    def test_support_and_notification_after_switch(self):
        p = self.paid()
        self.login("ticket-2", "B")
        self.assertFalse(self.device.active(self.a))
        self.assertEqual(self.shop.reconcile([p])[0], {p.key})
        self.assertEqual(self.both(lambda worker: worker.handle_callback(p.key)), ["delivered"] * 2)
        self.assertEqual(self.wallets(), [("A", "R1", 10)])
        self.assertEqual(self.shop.db.execute("SELECT count(*) FROM grants").fetchone(), (1,))
        self.assertFalse(any(self.shop.reconcile([p])))
        current = self.login("ticket-1", "A")
        self.assertEqual(self.shop.status(current, p.order_id), "delivered")

    def test_pending_then_late_review(self):
        p = self.paid()
        self.bill[p.key] = replace(p, status="pending")
        self.assertEqual(self.shop.handle_callback(p.key), "pending")
        self.shop.close_order(p.order_id)
        self.bill[p.key] = p
        self.assertEqual(self.shop.handle_callback(p.key), "late")
        self.assertEqual(self.shop.db.execute("SELECT reason FROM review").fetchall(), [("late",)])
        self.assertFalse(self.wallets())

    def test_second_charge_same_order_stays_visible(self):
        p = self.paid()
        other = replace(p, transaction="T8")
        self.bill[other.key] = other
        self.assertEqual(self.shop.handle_callback(p.key), "delivered")
        self.assertEqual(self.shop.handle_callback(other.key), "conflict")
        self.assertEqual(self.shop.reconcile([p, other])[0], {other.key})
        self.assertEqual(self.wallets(), [("A", "R1", 10)])

    def test_wrong_recipient_is_invisible_to_bill_totals(self):
        p = self.paid()
        self.shop.handle_callback(p.key)
        with self.shop.db:
            self.shop.db.execute("UPDATE wallets SET region='B',role='R2'")
        self.assertFalse(any(self.shop.reconcile([p])))
        with self.assertRaisesRegex(ValueError, "角色库存"):
            self.shop.check_recipients()

    def test_recipient_and_amount_per_grant(self):
        p = self.paid()
        self.shop.handle_callback(p.key)
        self.shop.check_recipients()
        with self.shop.db:
            self.shop.db.execute("UPDATE grants SET units=100")
        with self.assertRaisesRegex(ValueError, "发放明细"):
            self.shop.check_recipients()
