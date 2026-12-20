import unittest
from navigation import route
from demo import COSTS


class PathTests(unittest.TestCase):
    def test_detour(self):
        self.assertEqual(route(COSTS, (0, 0), (2, 0)),
                         (4, [(0, 0), (0, 1), (1, 1), (2, 1), (2, 0)]))

    def test_unreachable(self):
        self.assertIsNone(route({(0, 0): 1, (2, 0): 1}, (0, 0), (2, 0)))
        self.assertIsNone(route(COSTS, (0, 0), (4, 0)))

    def test_zero(self):
        self.assertEqual(route(COSTS, (1, 0), (1, 0)), (0, [(1, 0)]))
        self.assertEqual(route(dict.fromkeys(COSTS, 0), (0, 0), (2, 0))[0], 0)

    def test_negative(self):
        with self.assertRaises(ValueError):
            route({(0, 0): -1}, (0, 0), (0, 0))
