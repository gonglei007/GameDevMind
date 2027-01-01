import unittest
from navigation import View
from demo import VIEW


class ProjectionTests(unittest.TestCase):
    def test_center(self):
        self.assertEqual(VIEW.center((2, 0)), (250, 100))
        self.assertEqual(VIEW.pick((250, 100)), (2, 0))

    def test_edges(self):
        for p in [(0, 49), (300, 50), (0, 250), (-1, 100)]:
            self.assertIsNone(VIEW.pick(p))
        self.assertEqual(VIEW.pick((0, 50)), (0, 0))

    def test_roundtrip(self):
        for w, h in [(320, 211), (99, 300), (390, 190)]:
            v = View(7, 5, w, h)
            for x in range(7):
                for y in range(5):
                    self.assertEqual(v.pick(v.center((x, y))), (x, y))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            View(0, 1, 2, 3)
        with self.assertRaises(ValueError):
            VIEW.center((3, 1))
