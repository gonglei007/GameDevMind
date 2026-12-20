import unittest
from itertools import product
from navigation import compact, expand


class CompactTests(unittest.TestCase):
    def test_reverse(self):
        self.assertEqual(compact([(0, 0), (1, 0), (2, 0), (1, 0)]), [(0, 0), (2, 0), (1, 0)])

    def test_exhaustive(self):
        for seq in product([(1, 0), (-1, 0), (0, 1), (0, -1)], repeat=5):
            path = [(0, 0)]
            for dx, dy in seq:
                x, y = path[-1]
                path.append((x+dx, y+dy))
            self.assertEqual(expand(compact(path)), path)

    def test_empty(self):
        for path in ([], [(1, 1)]):
            self.assertEqual(expand(compact(path)), path)

    def test_malformed(self):
        for path in ([(0, 0), (0, 2)], [(0, 0), (1, 1)], [(0, 0), (0, 0)]):
            with self.assertRaises(ValueError):
                compact(path)
        with self.assertRaises(ValueError):
            expand([(0, 0), (1, 1)])
