from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from drill import GAP, Settlement, audit, prepare, rehearse


class ReconcileTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.candidate = prepare(self.root)
        self.service = Settlement(self.candidate)
        self.addCleanup(self.service.close)

    def change(self, region, sql):
        with closing(self.service.shard(region)) as shard, shard:
            shard.executescript(sql)

    def test_acknowledged_but_missing(self):
        self.assertEqual(self.service.pending(), [])
        self.assertEqual(audit(self.service), {GAP})
        self.assertEqual(rehearse(self.candidate), 1)
        self.assertEqual(rehearse(self.candidate), 0)
        self.assertEqual(audit(self.service), set())
        with closing(Settlement(self.root / "live")) as source:
            self.assertFalse(audit(source))

    def test_correct_total_wrong_matches(self):
        self.change("B", "UPDATE receipts SET amount=13-amount;")
        with self.assertRaisesRegex(ValueError, "冲突回执"):
            rehearse(self.candidate)
        with closing(self.service.shard("A")) as shard:
            self.assertEqual(shard.execute("SELECT amount FROM inventory").fetchall(), [(10,)])

    def test_inventory_already_contains_reward(self):
        self.change("A", "UPDATE inventory SET amount=13;")
        with self.assertRaisesRegex(ValueError, "库存"):
            rehearse(self.candidate)

    def test_missing_outbox_even_if_no_pending(self):
        with self.service.db:
            self.service.db.execute("DELETE FROM outbox WHERE match='M2' AND region='A'")
        self.assertFalse(self.service.pending())
        with self.assertRaisesRegex(ValueError, "中心记录"):
            rehearse(self.candidate)

    def test_unexpected_gap(self):
        self.change("B", "DELETE FROM receipts WHERE match='M2'; UPDATE inventory SET amount=3;")
        with self.assertRaisesRegex(ValueError, "备份范围"):
            rehearse(self.candidate)

    def test_extra_recipient(self):
        self.change("B", "UPDATE receipts SET role='R3'; UPDATE inventory SET role='R3';")
        with self.assertRaisesRegex(ValueError, "额外"):
            rehearse(self.candidate)

    def test_reopen_detects_incomplete_repair(self):
        self.change("A", """CREATE TRIGGER skip BEFORE INSERT ON receipts
                            BEGIN SELECT RAISE(IGNORE); END;""")
        with self.assertRaisesRegex(ValueError, "库存"):
            rehearse(self.candidate)
