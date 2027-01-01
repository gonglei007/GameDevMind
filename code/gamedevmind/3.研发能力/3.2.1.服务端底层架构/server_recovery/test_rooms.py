from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from arena import Arena
from drills import room_run


class RoomTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "arena.db"

    def test_fixed_load_slow_storage_and_reopen(self):
        for rooms, slow, busy, remaining, p99 in ((2, False, 0, 0, 0), (3, False, 0, 0, 0),
                                             (5, False, 13, 3, 1), (3, True, 5, 3, 3)):
            with self.subTest(rooms=rooms, slow=slow):
                stats = room_run(self.path.with_name(f"{rooms}-{slow}.db"), rooms, slow)
                self.assertEqual(stats["accepted"] + stats["busy"], rooms * 8)
                self.assertEqual((stats["busy"], stats["before_reopen"]), (busy, remaining))
                self.assertLessEqual(stats["peak"], 6)
                self.assertEqual(stats["pending"], 0)
                self.assertEqual(stats["p99"], p99)

    def test_full_queue_recognizes_retry_and_preserves_busy_work_upstream(self):
        with closing(Arena(self.path, 1)) as a:
            self.assertEqual(a.admit("M", "R", 5, 10, 1), "queued")
            self.assertEqual(a.admit("M", "R", 5, 10, 2), "queued")
            self.assertEqual(a.admit("N", "R", 5, 10, 2), "busy")
            self.assertEqual(a.settle(3, 1), ["M"])
            self.assertEqual(a.admit("M", "R", 5, 10, 4), "settled")
            self.assertEqual(a.admit("N", "R", 5, 10, 4), "queued")
            self.assertEqual(a.settle(5, 1), ["N"])

    def test_conflicting_replay_and_invalid_inputs(self):
        with closing(Arena(self.path)) as a:
            a.admit("M", "R", 1, 5, 2)
            for args in [("M", "X", 1, 5), ("M", "R", 2, 5), ("M", "R", 1, 7),
                         ("N", "R", 0, 5), ("N", "R", 1, True)]:
                with self.assertRaises(ValueError):
                    a.admit(*args, 2)
            with self.assertRaises(ValueError):
                a.settle(1, 1)
            self.assertEqual(a.backlog(), 1)

    def test_outbox_write_failure_rolls_back_score_and_mail(self):
        with closing(Arena(self.path)) as a:
            a.admit("M", "R", 1, 5, 0)
            a.db.execute("""CREATE TRIGGER fail BEFORE INSERT ON outbox
                BEGIN SELECT RAISE(ABORT,'fault'); END""")
            with self.assertRaises(sqlite3.IntegrityError):
                a.settle(1, 1)
            for table in ("scores", "mail", "outbox"):
                self.assertEqual(a.db.execute(f"SELECT count(*) FROM {table}").fetchone()[0], 0)
            self.assertEqual(a.backlog(), 1)
            a.db.execute("DROP TRIGGER fail")
            self.assertEqual(a.settle(3, 1), ["M"])
