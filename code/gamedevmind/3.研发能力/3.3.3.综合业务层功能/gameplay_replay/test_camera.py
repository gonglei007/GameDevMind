import unittest
from world import Camera


class CameraTests(unittest.TestCase):
    def test_shorten_immediately(self):
        c = Camera()
        self.assertEqual(c.step(2, 0.01), 1.75)
        self.assertEqual(c.step(0.1, 0.01), 0)

    def test_one_clear_frame_does_not_bounce(self):
        c = Camera()
        for hit in (2, None, 2, None, None):
            self.assertAlmostEqual(c.step(hit, 0.05), 1.75)
        self.assertAlmostEqual(c.step(None, 0.05), 1.95)

    def test_same_elapsed_time_and_clamp(self):
        for hz in (30, 60, 120):
            c = Camera()
            c.step(2, 0.05)
            for _ in range(hz // 2):
                c.step(None, 1 / hz)
            self.assertAlmostEqual(c.distance, 3.35)
            self.assertEqual(c.step(3, 0.01), 2.75)
            self.assertEqual(c.step(None, 8), 5)

    def test_invalid_sample(self):
        for hit, dt in ((-1, 1), (None, 0), (float("nan"), 1)):
            with self.assertRaises(ValueError):
                Camera().step(hit, dt)
