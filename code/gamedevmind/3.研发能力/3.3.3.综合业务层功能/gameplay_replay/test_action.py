import unittest
from itertools import permutations
from combat import resolve


class ActionTests(unittest.TestCase):
    def test_hit_wins_every_order(self):
        for sequence in permutations(("move", "cast", "hit")):
            self.assertEqual(resolve(sequence, 6), ("hit", 6, 0))

    def test_dead_wins(self):
        self.assertEqual(resolve(["cast", "hit", "dead"], 9), ("dead", 9, 0))

    def test_cost_once(self):
        self.assertEqual(resolve(["move", "cast", "cast"], 3), ("cast", 0, 0))

    def test_insufficient_and_unknown(self):
        self.assertEqual(resolve(["move", "cast"], 2), ("move", 2, 1))
        self.assertEqual(resolve(["cast"], 2), ("idle", 2, 0))
        with self.assertRaises(ValueError):
            resolve(["unknown"], 4)
