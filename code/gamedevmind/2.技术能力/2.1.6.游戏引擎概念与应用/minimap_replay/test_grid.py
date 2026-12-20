import unittest
from navigation import Grid
from random import Random


class GridTests(unittest.TestCase):
    def test_cross_cell(self):
        g = Grid()
        g.move("a", (-1, 0))
        self.assertIn((-1, 0), g.cells)
        g.move("a", (4, 0))
        self.assertEqual(dict(g.cells), {(1, 0): {"a"}})
        self.assertFalse(g.nearby(-1, 0, 1))

    def test_radius(self):
        g = Grid()
        for key in "ab":
            g.move(key, (3, 4))
        g.move("c", (4, 4))
        self.assertEqual(g.nearby(0, 0, 5), {"a", "b"})
        g.remove("a")
        g.remove("a")
        self.assertEqual(g.nearby(3, 4, 0), {"b"})

    def test_random_reference(self):
        g, rng, ref = Grid(), Random(7), {}
        for _ in range(200):
            key, point = rng.randrange(12), (rng.randint(-8, 8), rng.randint(-8, 8))
            g.move(key, point)
            ref[key] = point
            x, y, r = rng.randint(-4, 4), rng.randint(-4, 4), rng.randrange(8)
            expected = {k for k, (u, v) in ref.items() if (x-u)**2+(y-v)**2 <= r*r}
            self.assertEqual(g.nearby(x, y, r), expected)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            Grid(0)
        with self.assertRaises(ValueError):
            Grid().nearby(0, 0, -1)
