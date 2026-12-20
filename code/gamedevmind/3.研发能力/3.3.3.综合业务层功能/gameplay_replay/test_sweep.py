import unittest
from combat import contact, first_hit


class SweepTests(unittest.TestCase):
    def test_high_speed_and_slow_endpoint(self):
        for x in (4, 10, 100):
            self.assertAlmostEqual(contact((0, 0), (x, 0), (5, 0), 1), 4 / x)

    def test_graze_and_miss(self):
        self.assertEqual(contact((0, 1), (10, 1), (5, 0), 1), 0.5)
        self.assertIsNone(contact((0, 1.01), (10, 1.01), (5, 0), 1))
        self.assertIsNone(contact((0, 0), (3, 0), (5, 0), 1))
        self.assertIsNone(contact((0, 0), (-10, 0), (5, 0), 1))

    def test_stationary_or_inside(self):
        self.assertEqual(contact((0, 0), (0, 0), (0, 0), 1), 0)
        self.assertIsNone(contact((0, 0), (0, 0), (5, 0), 1))
        with self.assertRaises(ValueError):
            contact((0, 0), (1, 0), (0, 0), -1)

    def test_nearest_with_stable_tie(self):
        targets = {"C": ((8, 0), 1), "B": ((5, 0), 1), "A": ((5, 0), 1)}
        self.assertEqual(first_hit((0, 0), (10, 0), targets), (0.4, "A"))
        self.assertIsNone(first_hit((0, 0), (10, 0), {}))
