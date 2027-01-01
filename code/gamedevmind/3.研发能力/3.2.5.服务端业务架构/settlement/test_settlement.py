from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from settlement import Settlement


class SettlementTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.s = Settlement(self.root)
        self.addCleanup(self.s.close)
        self.players = {"A": "R1", "B": "R2"}
        self.s.finish("M1", 1, "A", self.players)

    def inventory(self, region):
        with closing(self.s.shard(region)) as db:
            return db.execute("SELECT * FROM inventory").fetchall()

    def test_lost_ack_offline_and_changed_session(self):
        self.s.deliver("M1", "A", lose_ack=True)
        self.s.deliver("M1", "B", offline=True)
        self.assertEqual(len(self.s.pending()), 2)
        self.assertEqual(self.inventory("A"), [("R1", "gold", 10)])
        self.assertFalse(self.inventory("B"))
        self.players["B"] = "R3"
        self.s.close()
        with closing(Settlement(self.root)) as worker:
            for event in reversed(worker.pending()):
                worker.deliver(*event)
                worker.deliver(*event)
            self.assertFalse(worker.pending())
            self.assertEqual(worker.standings(), [("A", "R1", 1)])
        self.assertEqual(self.inventory("A"), [("R1", "gold", 10)])
        self.assertEqual(self.inventory("B"), [("R2", "gold", 3)])

    def test_same_match_cannot_change_version_award_or_role(self):
        self.s.finish("M1", 1, "A", self.players)
        for args in [(2, "A", self.players), (1, "B", self.players), (1, "A", {}),
                     (1, "A", {"A": "R1", "B": "R3"})]:
            with self.assertRaises(ValueError):
                self.s.finish("M1", *args)
        self.assertEqual(len(self.s.pending()), 2)

    def test_order_independent_rank_and_awards(self):
        self.s.finish("M2", 1, "B", self.players)
        for event in reversed(self.s.pending()):
            self.s.deliver(*event)
        self.assertEqual(self.s.standings(), [("A", "R1", 1), ("B", "R2", 1)])
        for region, role in self.players.items():
            self.assertEqual(self.inventory(region), [(role, "gold", 13)])

    def test_center_rollback_on_partial_outbox(self):
        self.s.db.execute("""CREATE TRIGGER fail BEFORE INSERT ON outbox
            WHEN NEW.region='B' BEGIN SELECT RAISE(ABORT,'fault'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.s.finish("M2", 1, "A", self.players)
        self.assertEqual(self.s.standings(), [("A", "R1", 1)])
        self.assertEqual(len(self.s.pending()), 2)

    def test_shard_failure_does_not_acknowledge(self):
        with closing(self.s.shard("A")) as db:
            db.execute("""CREATE TRIGGER fail BEFORE INSERT ON inventory
                BEGIN SELECT RAISE(ABORT,'fault'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.s.deliver("M1", "A")
        self.assertEqual(len(self.s.pending()), 2)
        with closing(self.s.shard("A")) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM receipts").fetchone()[0], 0)
            db.execute("DROP TRIGGER fail")
        self.s.deliver("M1", "A")
        self.assertEqual(self.inventory("A"), [("R1", "gold", 10)])
