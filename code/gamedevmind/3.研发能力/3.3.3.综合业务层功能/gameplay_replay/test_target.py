import unittest
from combat import choose


class TargetTests(unittest.TestCase):
    def test_order_independent_tie(self):
        for keys in ("AB", "BA"):
            self.assertEqual(choose(None, dict.fromkeys(keys, 5)), "A")

    def test_switch_boundary(self):
        self.assertEqual(choose("A", {"A": 5, "B": 3}), "A")
        self.assertEqual(choose("A", {"A": 5, "B": 2}), "B")

    def test_lost_or_unreachable(self):
        self.assertEqual(choose("A", {"B": 10}), "B")
        self.assertIsNone(choose("A", {"A": None}))
        self.assertIsNone(choose("A", {}))

    def test_invalid_cost(self):
        with self.assertRaises(ValueError):
            choose(None, {"A": -1})
