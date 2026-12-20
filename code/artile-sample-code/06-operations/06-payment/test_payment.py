from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from threading import Barrier
import unittest

from payment_verify import PaymentSystem, example


class PaymentTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "shop.db"
        self.p = example()
        self.channel = {self.p.key: self.p}
        self.shop = PaymentSystem(self.path, self.channel.get)
        self.addCleanup(self.shop.close)
        self.shop.create_order("O7", "A", "R1")

    def send(self, **changes):
        p = replace(self.p, **changes)
        self.channel[p.key] = p
        return self.shop.handle_callback(p.key)

    def rows(self, table):
        return self.shop.db.execute(f"SELECT * FROM {table}").fetchall()

    def test_concurrent_purchase(self):
        start = Barrier(6, timeout=15)

        def callback(_):
            with closing(PaymentSystem(self.path, self.channel.get)) as shop:
                start.wait()
                return shop.handle_callback(self.p.key)

        with ThreadPoolExecutor(max_workers=6) as pool:
            self.assertEqual(list(pool.map(callback, range(6))), ["delivered"] * 6)
        self.assertEqual(self.rows("wallets"), [("A", "R1", 10)])
        self.assertEqual(len(self.rows("grants")), 1)

    def test_lost_response_reopen_and_account_switch(self):
        self.send()
        self.shop.close()
        with closing(PaymentSystem(self.path, self.channel.get)) as other:
            other.create_order("O8", "B", "R2")
            self.assertEqual(other.handle_callback(self.p.key), "delivered")
            self.assertEqual(other.db.execute("SELECT * FROM wallets").fetchall(), [("A", "R1", 10)])

    def test_process_exits_after_commit_before_reply(self):
        script = """
from payment_verify import PaymentSystem, example
import os, sys
p = example()
worker = PaymentSystem(sys.argv[1], {p.key: p}.get)
if worker.handle_callback(p.key) == 'delivered':
    os._exit(23)  # after commit: no close, flush or application-level response
"""
        child = subprocess.run([sys.executable, "-B", "-c", script, str(self.path)],
                               cwd=Path(__file__).resolve().parent, timeout=30)
        self.assertEqual(child.returncode, 23)
        self.assertEqual(self.rows("wallets"), [("A", "R1", 10)])
        self.assertEqual(self.send(), "delivered")
        self.assertEqual(len(self.rows("grants")), 1)
        self.assertEqual(self.rows("wallets"), [("A", "R1", 10)])

    def test_pending_unknown_and_wrong_purchase(self):
        self.assertEqual(self.shop.handle_callback(("demo", "game", "test", "other")), "pending")
        self.assertEqual(self.send(status="pending"), "pending")
        for field, value in [("cents", 1), ("cents", 600.0), ("currency", "USD"), ("product", "other"),
                             ("app", "x"), ("environment", "other"), ("channel", "store")]:
            self.assertEqual(self.send(**{field: value}), "mismatch")
        self.assertEqual(self.send(order_id="missing"), "missing_order")
        self.assertFalse(self.rows("grants"))
        self.assertEqual(self.send(), "delivered")
        self.assertEqual(self.send(status="refunded"), "check_status")
        self.assertEqual(self.send(cents=999), "mismatch")

    def test_order_and_transaction_are_unique_in_scope(self):
        self.shop.create_order("O8", "B", "R2")
        self.assertEqual(self.send(), "delivered")
        self.assertEqual(self.send(order_id="O8"), "conflict")
        self.assertEqual(self.send(transaction="T8"), "conflict")
        self.shop.create_order("O9", "B", "R2", "test2")
        self.assertEqual(self.send(order_id="O9", environment="test2"), "delivered")
        self.assertEqual(len(self.rows("grants")), 2)

    def test_late_and_reassigned_trade_stay_in_review(self):
        self.shop.close_order("O7")
        self.assertEqual(self.send(), "late")
        self.assertEqual(self.send(), "late")
        self.shop.create_order("O8", "B", "R2")
        self.assertEqual(self.send(order_id="O8"), "conflict")
        self.assertEqual(len(self.rows("review")), 2)
        self.assertFalse(self.rows("wallets"))

    def test_commit_failure_is_retryable(self):
        self.shop.db.execute("""CREATE TRIGGER stop BEFORE UPDATE ON orders
            BEGIN SELECT RAISE(ABORT,'fault'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.send()
        for table in ("claims", "grants", "wallets"):
            self.assertFalse(self.rows(table))
        self.shop.db.execute("DROP TRIGGER stop")
        self.assertEqual(self.send(), "delivered")

    def test_bidirectional_reconciliation(self):
        self.send()
        other = replace(self.p, transaction="T8")
        self.assertEqual(self.shop.reconcile([other]), ({other.key}, {self.p.key}, set()))
        self.assertEqual(self.shop.reconcile([replace(self.p, cents=1)])[2], {self.p.key})
        with self.assertRaises(ValueError):
            self.shop.reconcile([self.p, replace(self.p, order_id="different")])
        self.assertEqual(self.shop.reconcile([self.p, self.p]), (set(), set(), set()))
