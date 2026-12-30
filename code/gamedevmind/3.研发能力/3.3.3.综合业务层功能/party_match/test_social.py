import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from social import Arena, Lobby, PING, PLAYERS, RATINGS, ranking, run, setup


class SocialTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "board.db"
        self.arena = Arena(self.path, limit=1)
        self.addCleanup(self.arena.close)
        self.lobby = setup()
        self.a, self.b = PLAYERS[:2]
        self.g = self.lobby.enqueue("G", 0, RATINGS)
        self.h = self.lobby.enqueue("H", 0, RATINGS)

    def start(self, now=20, ping=PING):
        return self.lobby.start("M1", self.g, self.h, now, ping)

    def test_recipient_and_no_reuse(self):
        party = Lobby()
        party.move(self.a, "G")
        party.move(self.b, "G")
        with self.assertRaises(ValueError):
            party.invite(self.a, self.b)
        party.friends.add(frozenset((self.a, self.b)))
        token = party.invite(self.a, self.b)
        with self.assertRaises(ValueError):
            party.accept(token, self.a)
        party.accept(token, self.b)
        with self.assertRaises(ValueError):
            party.accept(token, self.b)
        self.assertEqual(party.parties["G"], ("A/7", "B/7"))

    def test_rejoin_invalidates_invitation_and_ticket(self):
        token = self.lobby.invite(self.a, self.b)
        self.lobby.move(self.b, None)
        self.lobby.move(self.b, "G")
        with self.assertRaisesRegex(ValueError, "expired"):
            self.lobby.accept(token, self.b)
        with self.assertRaisesRegex(ValueError, "stale"):
            self.start()
        self.assertEqual(self.lobby.queue, {"H": self.h})

    def test_block_before_accept_or_start(self):
        token = self.lobby.invite(self.a, self.b)
        self.lobby.blocks.add(frozenset((self.a, self.b)))
        with self.assertRaisesRegex(ValueError, "expired"):
            self.lobby.accept(token, self.b)
        with self.assertRaisesRegex(ValueError, "stale"):
            self.start()

    def test_chat_duplicate_and_conflict(self):
        key = self.lobby.send(self.a, "G", 7, "go")
        self.assertEqual(self.lobby.receive(key, self.b), "go")
        self.assertEqual(self.lobby.send(self.a, "G", 7, "go"), key)
        self.assertIsNone(self.lobby.receive(key, self.b))
        with self.assertRaises(ValueError):
            self.lobby.send(self.a, "G", 7, "stop")

    def test_chat_permissions(self):
        with self.assertRaises(ValueError):
            self.lobby.send(self.a, "H", 1, "go")
        key = self.lobby.send(self.a, "G", 1, "go")
        self.lobby.blocks.add(frozenset((self.a, self.b)))
        self.assertIsNone(self.lobby.receive(key, self.b))
        self.lobby.move("C/7", "G")
        self.assertIsNone(self.lobby.receive(key, "C/7"))

    def test_rejoin_does_not_reopen_history(self):
        key = self.lobby.send(self.a, "G", 1, "old")
        self.lobby.move(self.b, "K")
        self.lobby.move(self.b, "G")
        self.assertIsNone(self.lobby.receive(key, self.b))
        new = self.lobby.send(self.a, "G", 2, "new")
        self.assertEqual(self.lobby.receive(new, self.b), "new")

    def test_old_cancel_does_not_remove_new_ticket(self):
        self.assertTrue(self.lobby.cancel(self.g))
        new = self.lobby.enqueue("G", 0, RATINGS)
        self.assertFalse(self.lobby.cancel(self.g))
        self.assertEqual(self.lobby.queue["G"], new)
        with self.assertRaises(ValueError):
            self.start()

    def test_both_parties_must_wait(self):
        self.lobby.cancel(self.h)
        self.h = self.lobby.enqueue("H", 19, RATINGS)
        self.assertIsNone(self.start(38))
        self.assertEqual(self.start(39).region, "west")

    def test_no_region_cannot_split_team(self):
        self.assertIsNone(self.start(999, {"east": PING["east"]}))
        self.assertIsNone(self.start(999, {"partial": {self.a: 10}}))
        self.assertEqual(len(self.lobby.queue), 2)
        self.assertFalse(self.lobby.rooms)

    def test_least_worst_latency(self):
        self.assertEqual(self.start(ping={"slow": dict.fromkeys(PLAYERS, 80), **PING}).region, "west")

    def test_same_guild_cannot_play_itself(self):
        with self.assertRaises(ValueError):
            self.lobby.start("M1", self.g, self.g, 21, PING)

    def test_boundary_and_no_double_booking(self):
        self.assertIsNone(self.start(19))
        self.assertEqual(self.start(20, {"edge": dict.fromkeys(PLAYERS, 80)}).region, "edge")
        with self.assertRaises(ValueError):
            self.lobby.enqueue("G", 21, RATINGS)
        self.assertFalse(self.lobby.cancel(self.h))

    def test_busy_retry_and_frozen_winner(self):
        self.start()
        self.lobby.move(self.b, "K")
        self.assertEqual(self.lobby.rooms["M1"].sides[0].members, PLAYERS[:2])
        self.arena.admit("busy", "H", 10, 1, 21)
        self.assertEqual(self.lobby.finish(self.arena, "M1", "G", 21), "busy")
        with self.assertRaisesRegex(ValueError, "conflicting"):
            self.lobby.finish(self.arena, "M1", "H", 22)
        self.arena.settle(22, 1)
        with self.assertRaises(ValueError):
            self.lobby.finish(self.arena, "M1", "K", 23)
        self.assertEqual(self.lobby.finish(self.arena, "M1", "G", 23), "queued")
        self.arena.settle(24, 1)
        self.assertEqual(self.lobby.finish(self.arena, "M1", "G", 25), "settled")
        with self.assertRaises(ValueError):
            self.lobby.finish(self.arena, "M1", "H", 25)
        self.arena.consume(2)
        self.assertEqual(ranking(self.arena), [("G", 10), ("H", 10)])

    def test_transfer_does_not_free_a_room_slot(self):
        self.start()
        self.lobby.move(self.b, "K")
        self.lobby.move("B/9", "K")
        self.lobby.friends.add(frozenset((self.b, "B/9")))
        self.lobby.accept(self.lobby.invite(self.b, "B/9"), "B/9")
        with self.assertRaisesRegex(ValueError, "already playing"):
            self.lobby.enqueue("K", 30, {self.b: 1600, "B/9": 1500})

    def test_board_order(self):
        for match, guild, points in (("x", "H", 20), ("y", "G", 20), ("z", "K", 30)):
            self.arena.admit(match, guild, points, 1, 1)
            self.arena.settle(2, 1)
            self.arena.deliver(match)
        self.assertEqual(ranking(self.arena), [("K", 30), ("G", 20), ("H", 20)])

        # 与正文的复合游标对照，直接执行示例，防止文档与表结构分离。
        doc = Path(__file__).resolve().parents[5] / "mds/3.研发能力/3.2.3.服务端优化.md"
        section = doc.read_text(encoding="utf-8").split("### 同分公会怎样翻页", 1)[1]
        query = section.split("```sql", 1)[1].split("```", 1)[0]
        self.assertEqual(self.arena.db.execute(query).fetchall(), [("H", 20)])

    def test_walkthrough(self):
        output = io.StringIO()
        with redirect_stdout(output):
            run()
        self.assertEqual(output.getvalue().splitlines(), [
            "19s None", "20s west ('A/7', 'B/7')", "late chat None old cancel False",
            "winner queued", "board [('G', 20), ('H', 20)] pending 1",
            "reopen [('G', 20), ('H', 20)] pending 0"])
