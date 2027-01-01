import unittest

from measure import direction, interpolate, p95
from run import Authority, Predictor


class Protocol(unittest.TestCase):
    def test_no_ack_through_gap_or_double_execution(self):
        s = Authority()
        self.assertEqual(s.receive([1, [[2, 5]]])[2:], [0, 0])
        self.assertEqual(s.receive([1, [[1, 5], [2, 5]]])[2:], [2, 10])
        s.receive([1, [[2, 5]]])
        self.assertEqual(s.executed, [[1, 5], [2, 10]])
        self.assertEqual(s.duplicates, 2)

    def test_replay_only_unconfirmed_suffix(self):
        c = Predictor()
        for seq in range(1, 13):
            c.move(seq)
        self.assertEqual(c.apply([1, 2, 10, 38]), -12)
        self.assertEqual(c.position, 48)
        self.assertEqual(c.pending, [[11, 5], [12, 5]])
        self.assertEqual(c.apply([1, 3, 10, 38]), 0)
        self.assertIsNone(c.apply([1, 1, 9, 45]))
        self.assertIsNone(c.apply([1, 3, 10, 99]))
        for ack in (9, 13):
            with self.assertRaises(ValueError):
                c.apply([1, 4, ack, 0])
        self.assertEqual(c.position, 48)

    def test_late_packet_after_resume(self):
        s, c = Authority(), Predictor()
        c.move(1)
        late = s.receive([1, c.pending])
        c.generation = 2
        c.move(2)
        self.assertIsNone(c.apply(late))
        self.assertEqual(c.apply(s.receive([2, c.pending])), 0)
        self.assertIsNone(s.receive([1, [[3, direction(3)]]]))
        self.assertIsNone(c.apply([1, 500, 2, 500]))
        self.assertEqual((s.position, c.position, c.pending), (10, 10, []))

    def test_buffer_must_bracket_target(self):
        history = [(0, 2), (40, 6)]
        self.assertIsNone(interpolate(history, 60))
        self.assertIsNone(interpolate(history, -10))
        self.assertEqual(interpolate(history, 20), 4)
        self.assertEqual(p95([0] * 38 + [8, 12]), 0)
