from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sqlite3
import tempfile
from threading import Barrier
import unittest

from gm_commands import GMSystem, Permission


def call(gm, actor, action, args=(), ticket="T-7", reason=""):
    return gm.execute(actor, gm.roles[actor], action, args, ticket=ticket, reason=reason)


class GrantTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "gm.db"
        self.gm = self.connect()

    def connect(self):
        gm = GMSystem(self.path)
        self.addCleanup(gm.close)
        return gm

    def player(self, gm=None):
        return call(gm or self.gm, "客服", "lookup_player", [1002], ticket="")["result"]

    def submit(self, actor="运营", cmd="add_gold", args=(1002, 10), reason="漏发"):
        return call(self.gm, actor, cmd, args, reason=reason)

    def approve(self):
        for actor, expected in [("甲", "pending"), ("乙", "approved")]:
            self.assertEqual(call(self.gm, actor, "approve")["result"], expected)

    def test_role_cannot_be_claimed_and_legacy_grant_is_closed(self):
        self.assertFalse(self.gm.execute("客服", Permission.ADMIN, "add_gold",
                                         [1002, 10], ticket="t", reason="x")["success"])
        for actor in ["客服", "开发"]:
            self.assertFalse(self.submit(actor)["success"])
        self.assertFalse(self.gm.execute("运营", Permission.GM, "add_gold", [1002, 10])["success"])
        self.assertEqual(self.player()["gold"], 3200)
        self.assertEqual(sum(not r["success"] for r in self.gm.get_recent_logs()), 4)

    def test_ticket_snapshot_and_conflicts(self):
        self.assertEqual(self.submit()["result"], "pending")
        self.assertEqual(self.submit()["result"], "pending")
        self.assertFalse(self.submit("甲")["success"])
        self.assertFalse(self.submit(reason="另一个原因")["success"])
        self.assertFalse(self.submit(cmd="add_item", args=(1002, 2001, 1))["success"])
        for args in [(1001, 10), (1002, 20)]:
            self.assertFalse(self.submit(args=args)["success"])
        self.assertEqual(call(self.gm, "甲", "inspect")["result"]["quantity"], 10)
        self.approve()
        self.assertFalse(call(self.gm, "运营", "deliver", [1002, 100])["success"])
        self.assertEqual(self.player()["gold"], 3200)

    def test_two_distinct_reviewers_and_role_recheck(self):
        self.submit("丙")
        for actor in ("丙", "客服", "运营"):
            self.assertFalse(call(self.gm, actor, "approve")["success"])
        self.assertTrue(call(self.gm, "甲", "approve")["success"])
        self.assertFalse(call(self.gm, "甲", "approve")["success"])
        self.assertFalse(call(self.gm, "丙", "deliver")["success"])
        self.assertTrue(call(self.gm, "乙", "approve")["success"])
        self.assertFalse(call(self.gm, "甲", "deliver")["success"])
        self.gm.roles["乙"] = Permission.MODERATOR
        self.assertFalse(call(self.gm, "丙", "deliver")["success"])
        self.assertEqual(self.player()["gold"], 3200)

    def test_rejected_ticket_stays_closed(self):
        self.submit()
        self.assertTrue(call(self.gm, "乙", "reject")["success"])
        self.assertEqual(self.submit()["result"], "rejected")
        self.assertFalse(call(self.gm, "甲", "approve")["success"])
        self.assertFalse(call(self.gm, "运营", "deliver")["success"])

    def test_invalid_players_items_and_amounts(self):
        for args in [(9999, 1), (1002, 0), (1002, -1), (1002, "1.5"), (1002, True)]:
            self.assertFalse(self.submit(args=args)["success"])
        self.assertFalse(self.submit(cmd="add_item", args=(1002, 2999, 1))["success"])
        self.assertFalse(self.submit(reason=" ")["success"])
        self.assertFalse(call(self.gm, "运营", "inspect")["success"])

    def test_item_delivery_survives_restart_and_lost_ack(self):
        self.submit(cmd="add_item", args=(1002, 2001, 2))
        self.approve()
        first = call(self.gm, "运营", "deliver")
        self.assertTrue(first["success"])
        self.gm.close()
        other = self.connect()
        self.assertEqual(first, call(other, "运营", "deliver"))
        self.assertEqual(self.player(other)["items"], {2001: 2})
        self.assertEqual(other.db.execute("SELECT count(*) FROM grants").fetchone()[0], 1)

    def test_concurrent_retries_share_one_receipt(self):
        self.submit()
        self.approve()
        peers = [self.connect() for _ in range(6)]
        start = Barrier(len(peers), timeout=10)

        def retry(peer):
            start.wait()
            return call(peer, "运营", "deliver")

        with ThreadPoolExecutor(max_workers=len(peers)) as pool:
            results = list(pool.map(retry, peers))
        self.assertTrue(results[0]["success"])
        self.assertTrue(all(r == results[0] for r in results))
        self.assertEqual(self.player()["gold"], 3210)
        self.assertEqual(self.gm.db.execute("SELECT count(*) FROM grants").fetchone()[0], 1)

    def test_failed_audit_rolls_back_balance_receipt_and_state(self):
        self.submit()
        self.approve()
        self.gm.db.execute("""CREATE TRIGGER stop BEFORE INSERT ON audit
            WHEN NEW.command='deliver' BEGIN SELECT RAISE(ABORT,'audit unavailable'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            call(self.gm, "运营", "deliver")
        self.assertEqual(self.player()["gold"], 3200)
        self.assertEqual(self.gm.db.execute("SELECT count(*) FROM grants").fetchone()[0], 0)
        self.assertEqual(call(self.gm, "甲", "inspect")["result"]["state"], "approved")
        self.gm.db.execute("DROP TRIGGER stop")
        self.assertTrue(call(self.gm, "运营", "deliver")["success"])
        self.assertEqual(self.player()["gold"], 3210)

    def test_other_commands(self):
        self.assertTrue(call(self.gm, "运营", "ban_player", [1002], ticket="")["success"])
        self.assertTrue(self.player()["banned"])
        self.assertTrue(call(self.gm, "甲", "unban_player", [1002], ticket="")["success"])
        self.assertFalse(self.player()["banned"])
        self.assertFalse(call(self.gm, "运营", "broadcast", ["通知"], ticket="")["success"])
        self.assertNotIn("deliver", call(self.gm, "客服", "list_commands", ticket="")["result"])


if __name__ == "__main__":
    unittest.main()
