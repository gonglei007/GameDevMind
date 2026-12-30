import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from growth import apply, cohort, clear_starter, init, stats


class GrowthTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "state.db"
        self.open_db()
        init(self.db)

    def open_db(self):
        self.db = sqlite3.connect(self.path)
        self.addCleanup(self.db.close)

    def do(self, action):
        return apply(self.db, "R", "Q2", action)

    def rows(self, table):
        return self.db.execute("SELECT * FROM " + table + " ORDER BY 1,2").fetchall()

    def equipped(self):
        clear_starter(self.db)
        self.assertEqual(self.do("grant"), "bag")
        self.do("equip")

    def test_same_total_different_affordability(self):
        self.assertEqual(cohort([0, 20, 80, 100], 50), (3, 20))
        self.assertEqual(cohort([20, 20, 20, 140], 50), (4, -40))

    def test_same_flow_different_blocked_player(self):
        self.assertEqual(cohort([20, 0, 80, 100], 50), (3, 20))
        self.assertEqual(cohort([20], 50), (1, -10))
        self.assertEqual(cohort([0], 50), (0, 50))

    def test_bigger_reward(self):
        self.assertEqual(cohort([0, 20, 80, 100], 80), (4, 80))

    def test_thresholds(self):
        for xp, level in [(0, 1), (99, 1), (100, 2), (249, 2), (250, 3), (450, 4), (900, 4)]:
            self.db.execute("UPDATE hero SET xp=?", (xp,))
            self.assertEqual(stats(self.db)[1], level)

    def test_whole_trip(self):
        self.assertEqual(stats(self.db), (90, 1, 20, 10))
        self.assertEqual(self.do("grant"), "mail")
        self.assertEqual(stats(self.db), (260, 3, 70, 14))
        clear_starter(self.db)
        self.db.close()
        self.open_db()
        self.assertEqual(self.do("grant"), "mail")
        self.do("collect")
        self.assertEqual(stats(self.db), (260, 3, 70, 14))
        self.do("equip")
        self.assertEqual(stats(self.db), (260, 3, 70, 18))
        self.do("upgrade1")
        self.db.close()
        self.open_db()
        for action in ("grant", "collect", "equip", "upgrade1"):
            self.do(action)
        self.assertEqual(stats(self.db), (260, 3, 10, 21))
        self.assertEqual(self.rows("sword"), [("Q2", "hand", 1)])
        rows = self.rows("ledger")
        self.assertEqual(len(rows), 4)
        self.assertEqual((sum(r[2] for r in rows), sum(r[3] for r in rows)), (170, -10))

    def test_full_then_collect(self):
        self.do("grant")
        with self.assertRaisesRegex(ValueError, "bag full"):
            self.do("collect")
        clear_starter(self.db)
        self.assertEqual(self.do("collect"), "bag")
        self.assertEqual(self.rows("sword"), [("Q2", "bag", 0)])

    def test_unfinished(self):
        with self.db:
            self.db.execute("UPDATE quest SET done=0")
        with self.assertRaises(ValueError):
            self.do("grant")
        self.assertFalse(self.rows("ledger"))

    def test_wrong_owner_on_retry(self):
        self.do("grant")
        with self.assertRaises(ValueError):
            apply(self.db, "X", "Q2", "grant")

    def test_future_version_has_distinct_instance(self):
        with self.db:
            self.db.execute("INSERT INTO quest VALUES('Q3','R','v2',170,80,1)")
        self.do("grant")
        self.do("grant")
        apply(self.db, "R", "Q3", "grant")
        self.assertEqual(stats(self.db)[:3], (430, 3, 150))
        self.assertEqual(len(self.rows("ledger")), 2)

    def test_no_remote_equip_or_upgrade(self):
        self.do("grant")
        for action in ("equip", "upgrade1"):
            with self.assertRaises(ValueError):
                self.do(action)
        self.assertEqual(len(self.rows("ledger")), 1)

    def test_insufficient_gold(self):
        with self.db:
            self.db.execute("UPDATE hero SET gold=9")
        self.equipped()
        with self.assertRaisesRegex(ValueError, "insufficient"):
            self.do("upgrade1")
        self.assertEqual(stats(self.db), (260, 3, 59, 18))

    def test_exact_cost(self):
        with self.db:
            self.db.execute("UPDATE hero SET gold=10")
        self.equipped()
        self.do("upgrade1")
        self.assertEqual(stats(self.db), (260, 3, 0, 21))

    def test_rollback_and_retry(self):
        self.equipped()
        self.db.execute("""CREATE TRIGGER fail BEFORE INSERT ON ledger
                           BEGIN SELECT RAISE(ABORT,'injected'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "injected"):
            self.do("upgrade1")
        self.assertEqual(stats(self.db), (260, 3, 70, 18))
        self.assertEqual(len(self.rows("ledger")), 2)
        self.db.execute("DROP TRIGGER fail")
        self.do("upgrade1")
        self.assertEqual(stats(self.db), (260, 3, 10, 21))

    def race(self, action):
        gate = Barrier(2, timeout=5)

        def request(_):
            db = sqlite3.connect(self.path)
            try:
                gate.wait()
                return apply(db, "R", "Q2", action)
            finally:
                db.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(request, range(2)))

    def test_concurrent_grant(self):
        self.assertEqual(self.race("grant"), ["mail", "mail"])
        self.assertEqual(stats(self.db), (260, 3, 70, 14))
        self.assertEqual(len(self.rows("ledger")), 1)

    def test_concurrent_upgrade_with_enough_for_two(self):
        with self.db:
            self.db.execute("UPDATE hero SET gold=100")
        self.equipped()
        self.assertEqual(self.race("upgrade1"), ["rank1", "rank1"])
        self.assertEqual(stats(self.db), (260, 3, 90, 21))
