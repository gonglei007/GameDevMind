import unittest
from diagnostics import spans


class SpansTests(unittest.TestCase):
    def test_overlap(self):
        self.assertEqual(spans(100, [(30, 80), (10, 60), (35, 45)]), (110, 70, 30))

    def test_adjacent(self):
        self.assertEqual(spans(10, [(0, 5), (5, 10)]), (10, 10, 0))

    def test_gaps(self):
        self.assertEqual(spans(10, []), (0, 0, 10))
        self.assertEqual(spans(10, [(1, 3), (6, 9)]), (5, 5, 5))

    def test_invalid(self):
        for pair in [(-1, 2), (2, 1), (1, 11)]:
            with self.assertRaises(ValueError):
                spans(10, [pair])
