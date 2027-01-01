from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from recovery import apply, balance, fixture, restore


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.backup, self.events = fixture(self.root)
        self.target = self.root / "candidate.db"

    def replay(self, events):
        return restore(self.backup, self.target, events, last_seq=3, bad_id="B",
                       confirmed=[(3, "C", 30)])

    def test_offline_restore_and_repeated_compensation(self):
        self.assertEqual(self.replay(self.events), (120, 150))
        with closing(sqlite3.connect(self.target)) as db, db:
            apply(db, (3, "C", 30))
            self.assertEqual(balance(db), 150)
            self.assertEqual(db.execute("SELECT * FROM journal ORDER BY seq").fetchall(),
                             [(1, "A", 20), (3, "C", 30)])
            with self.assertRaises(ValueError):
                apply(db, (3, "C", 300))
        for path in (self.backup, self.root / "incident.db"):
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(balance(db), 100)

    def test_missing_segment_tail_or_reordered(self):
        for events in [self.events[::2], self.events[:-1], self.events[::-1]]:
            with self.assertRaisesRegex(ValueError, "缺段或乱序"):
                self.replay(events)
            self.assertFalse(self.target.exists())

    def test_unconfirmed_payment_or_ambiguous_event(self):
        for key in ("A", "C"):
            with self.assertRaises(ValueError):
                self.replay(self.events[:2] + [(3, key, 40)])
            self.assertFalse(self.target.exists())

    def test_refuse_existing_target_or_damage(self):
        self.target.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):
            self.replay(self.events)
        self.assertEqual(self.target.read_bytes(), b"existing")
        self.backup.write_bytes(b"invalid sqlite data")
        with self.assertRaises(sqlite3.DatabaseError):
            self.replay(self.events)

    def test_wrong_baseline_cannot_qualify(self):
        with closing(sqlite3.connect(self.backup)) as db, db:
            db.execute("UPDATE wallet SET coins=999")
        with self.assertRaisesRegex(ValueError, "起始位点"):
            self.replay(self.events)
        self.assertFalse(self.target.exists())

    def test_failed_replay_leaves_baseline(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.replay([(1, "A", -120)] + self.events[1:])
        with closing(sqlite3.connect(self.target)) as db:
            self.assertEqual(balance(db), 100)
            self.assertEqual(db.execute("SELECT count(*) FROM journal").fetchone()[0], 0)
