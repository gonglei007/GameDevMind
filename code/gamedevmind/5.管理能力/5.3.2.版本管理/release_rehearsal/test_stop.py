import unittest
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from event import claim, connect, shutdown_replay, stop


class StopTests(unittest.TestCase):
    def test_reopen_and_old_client(self):
        with TemporaryDirectory() as tmp:
            result = shutdown_replay(Path(tmp) / "events.db")
            self.assertEqual(result, ((0, "closed"), ("closed", 0), ("receipt", 10), 10, 0))

    def test_other_event_remains_available(self):
        with closing(connect(":memory:")) as db:
            stop(db, "spring")
            stop(db, "spring")
            self.assertEqual(claim(db, "summer", "R2", "a"), ("granted", 10))

    def test_notice_failure_rolls_back(self):
        with closing(connect(":memory:")) as db:
            db.execute("""CREATE TRIGGER fail BEFORE UPDATE OF notice ON events
                          BEGIN SELECT RAISE(ABORT, 'injected'); END""")
            with self.assertRaises(sqlite3.IntegrityError):
                stop(db, "spring")
            self.assertEqual(db.execute("SELECT active,notice FROM events WHERE id='spring'").fetchone(),
                             (1, "open"))

    def test_unknown_event(self):
        with closing(connect(":memory:")) as db:
            with self.assertRaises(ValueError):
                stop(db, "unknown")
            with self.assertRaises(ValueError):
                claim(db, "unknown", "R1", "a")
