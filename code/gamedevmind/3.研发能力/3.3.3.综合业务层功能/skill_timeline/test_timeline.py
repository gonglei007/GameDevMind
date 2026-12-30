from contextlib import redirect_stdout
from dataclasses import replace
from io import StringIO
from itertools import permutations
import unittest

from timeline import Client, Effect, Input, Server, State, advance, run, sweep


CAST = Input(7, ("cast",))


class SkillTests(unittest.TestCase):
    def test_complete_replay(self):
        output = StringIO()
        with redirect_stdout(output):
            authoritative, client = run()
        self.assertEqual(output.getvalue().splitlines()[:5], [
            "predicted 0 3 (10, 6)",
            "corrected 1 6 (10, 10)",
            "104 windup B B 6",
            "105 windup A B 6",
            "106 recovery A None 3",
        ])
        self.assertEqual(authoritative, client.confirmed)
        self.assertEqual(authoritative, client.predicted)
        self.assertFalse(client.pending)
        self.assertEqual(client.shown, [(11, "B")])
        self.assertEqual((authoritative.mana, authoritative.hp), (3, (10, 6)))
        self.assertEqual(len(authoritative.hits), 1)
        self.assertEqual(output.getvalue().splitlines()[-1], "confirmed 1 effect 1 1")

    def test_same_step_priority(self):
        for buttons in permutations(("cast", "move")):
            start = advance(State(), Input(7, buttons))
            self.assertEqual((start.phase, start.mana, start.x), ("windup", 6, 0))
            stop = advance(State(), Input(7, buttons), hurt=True)
            self.assertEqual(stop, State(tick=100, ack=7, aim="B"))

    def test_unaffordable_falls_back_to_move(self):
        s = advance(State(mana=2), Input(7, ("cast", "move")))
        self.assertEqual((s.phase, s.x, s.mana), ("ready", 1, 2))

    def test_interrupt_before_or_on_commit(self):
        for seq in (8, 9):
            s = advance(State(), CAST)
            for i in (8, 9):
                s = advance(s, Input(i), hurt=i == seq)
            self.assertEqual((s.phase, s.locked, s.mana, s.hits), ("ready", None, 6, ()))

    def test_recovery_boundary(self):
        s = advance(advance(advance(State(), CAST), Input(8)), Input(9))
        after = advance(s, Input(10, ("move",)), hurt=True)
        self.assertEqual((after.hp, after.x, after.mana), ((10, 6), 0, 3))
        self.assertEqual(advance(after, Input(11, ("move",))).x, 1)

    def test_switch_does_not_redirect(self):
        s = advance(State(tick=103, ack=10, x=1), Input(11, ("cast",)))
        s = advance(s, Input(12))
        self.assertEqual((s.aim, s.locked), ("A", "B"))
        s = advance(s, Input(13))
        self.assertEqual((s.hp, s.mana), ((10, 6), 3))
        self.assertEqual(s.hits[0][:2], (11, "B"))
        self.assertAlmostEqual(s.hits[0][2], 5 / 12)

    def test_target_loss_aborts_without_redirect(self):
        s = advance(State(), CAST)
        s = advance(s, Input(8), costs={"A": 1, "B": None})
        self.assertEqual((s.aim, s.phase, s.mana, s.hits), ("A", "ready", 6, ()))

    def test_paid_miss(self):
        s = advance(State(), CAST, costs={"A": 1})
        s = advance(advance(s, Input(8)), Input(9))
        self.assertEqual((s.phase, s.mana, s.hits), ("recovery", 3, ()))

    def test_relative_motion(self):
        self.assertAlmostEqual(sweep(1, 7, 7), 0.5)
        self.assertIsNone(sweep(1, 7, 17))
        self.assertEqual(sweep(1, 2, 12), 0)
        self.assertEqual(sweep(1, 12, 12), 1)

    def test_command_conflict_gap_and_retry(self):
        server = Server()
        server.submit(CAST)
        for invalid in (Input(7, ("move",)), Input(9), Input(8, ("hurt",))):
            with self.assertRaises(ValueError):
                server.submit(invalid)
        server.submit(Input(8))
        s = server.submit(Input(9))
        self.assertEqual(server.submit(Input(9)), s)
        self.assertEqual(server.submit(CAST), s)
        self.assertEqual((s.mana, len(s.hits)), (3, 1))

    def test_correction_replays_only_unacknowledged_input(self):
        client, server = Client(), Server()
        for cmd in (CAST, Input(8), Input(9)):
            client.send(cmd)
            snap = server.submit(cmd, hurt=cmd.seq == 9)
        move = Input(10, ("move",))
        client.send(move)
        self.assertEqual((client.predicted.x, client.predicted.hp), (0, (10, 6)))
        client.receive(snap)
        self.assertEqual(client.pending, [move])
        self.assertEqual(client.predicted, server.submit(move))
        self.assertEqual((client.predicted.x, client.predicted.mana), (1, 6))
        self.assertEqual(client.shown, [])
        client.receive(server.state)
        client.receive(snap)
        self.assertFalse(client.pending)
        self.assertEqual(client.confirmed, server.state)

    def test_duplicate_and_newer_snapshot_show_same_hit_once(self):
        client, server = Client(), Server()
        for cmd in (CAST, Input(8), Input(9), Input(10)):
            client.send(cmd)
            snap = server.submit(cmd)
            client.receive(snap)
            client.receive(snap)
        self.assertEqual(client.shown, [(7, "B")])
        with self.assertRaises(ValueError):
            client.receive(replace(snap, tick=104, ack=14))

    def test_late_animation_and_duplicate_marker(self):
        effect = Effect()
        old = effect.play()
        effect.sample(old, 3)
        effect.cancel()
        new = effect.play()
        effect.sample(old, 6)
        self.assertFalse(effect.active)
        for frame in (3, 6, 6):
            effect.sample(new, frame)
        effect.cancel()
        self.assertEqual((effect.starts, effect.stops), (1, 1))
