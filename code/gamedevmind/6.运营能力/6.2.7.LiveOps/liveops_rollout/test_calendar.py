import unittest
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from campaign import claim, connect
from demo import AFTER, BEFORE, BEGIN, END, MID


class DailyTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "event.db"
        self.db = connect(self.path)
        self.addCleanup(self.db.close)

    def get(self, key, day, now, db=None):
        return claim(db or self.db, "R", key, day.date().isoformat(), now, BEGIN, END)

    def test_midnight_replay(self):
        self.assertEqual(self.get("a", BEGIN, BEFORE), "granted")
        self.assertEqual(self.get("a", BEGIN, AFTER), "receipt")
        self.assertEqual(self.get("a", MID, AFTER), "conflict")
        self.assertEqual(self.get("b", MID, AFTER), "granted")
        self.assertEqual(self.db.execute("SELECT SUM(amount) FROM grants").fetchone()[0], 20)

    def test_start_end_and_missed_day(self):
        self.assertEqual(self.get("x", BEGIN, MID), "closed")
        self.assertEqual(self.get("x", END, END), "closed")
        self.assertEqual(self.get("y", BEGIN, BEGIN), "granted")
        self.assertEqual(self.get("y", BEGIN, END), "receipt")

    def test_multiple_connections(self):
        def attempt(i):
            with closing(connect(self.path)) as db:
                return self.get(str(i), BEGIN, BEFORE, db)
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertCountEqual(pool.map(attempt, range(4)), ["granted"] + ["receipt"] * 3)

    def test_request_failure_rolls_back(self):
        import sqlite3
        self.db.execute("""CREATE TRIGGER fault BEFORE INSERT ON requests
                         BEGIN SELECT RAISE(ABORT, 'injected'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.get("a", BEGIN, BEFORE)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM grants").fetchone()[0], 0)

    def test_other_role_is_independent(self):
        self.get("a", BEGIN, BEFORE)
        self.assertEqual(claim(self.db, "S", "a", BEGIN.date().isoformat(), BEFORE, BEGIN, END), "granted")
