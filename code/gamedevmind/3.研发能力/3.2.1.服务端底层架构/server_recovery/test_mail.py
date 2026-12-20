from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
from threading import Barrier
import unittest

from arena import Arena


class MailTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "arena.db"
        self.a = Arena(self.path)
        self.addCleanup(self.a.close)
        self.a.admit("M", "R", 5, 10, 0)
        self.a.settle(1, 1)

    def test_six_connections_one_reward(self):
        start = Barrier(6, timeout=20)

        def claim(_):
            with closing(Arena(self.path)) as worker:
                start.wait()
                return worker.claim("R", "M", 2)

        with ThreadPoolExecutor(max_workers=6) as pool:
            receipts = list(pool.map(claim, range(6)))
        self.assertEqual(receipts, [{"match": "M", "role": "R", "coins": 10}] * 6)
        self.assertEqual(self.a.balance("R"), 10)
        self.assertEqual(self.a.db.execute("SELECT * FROM receipts").fetchall(), [("M", "R", 10)])

    def test_changed_role_cannot_read_receipt_or_claim(self):
        for prior in (False, True):
            if prior:
                self.a.claim("R", "M", 2)
            with self.assertRaises(ValueError):
                self.a.claim("other", "M", 3)
            self.assertEqual(self.a.balance("other"), 0)

    def test_failed_mail_mark_rolls_back_receipt_and_wallet(self):
        self.a.db.execute("""CREATE TRIGGER fail BEFORE UPDATE ON mail
            BEGIN SELECT RAISE(ABORT,'fault'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.a.claim("R", "M", 2)
        self.assertEqual(self.a.balance("R"), 0)
        self.assertEqual(self.a.db.execute("SELECT count(*) FROM receipts").fetchone()[0], 0)
        self.a.db.execute("DROP TRIGGER fail")
        self.a.claim("R", "M", 3)
        self.assertEqual(self.a.balance("R"), 10)

    def test_missing_receipt_requires_review(self):
        self.a.claim("R", "M", 2)
        with self.a.db:
            self.a.db.execute("DELETE FROM receipts")
        with self.assertRaises(ValueError):
            self.a.claim("R", "M", 3)
        self.assertEqual(self.a.balance("R"), 10)
