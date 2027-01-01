import unittest
from systems import scan


class LayoutTests(unittest.TestCase):
    def test_stride(self):
        self.assertEqual(scan(range(16), 64), (120, 16))
        self.assertEqual(scan(range(16), 4), (120, 1))

    def test_cross_boundary(self):
        self.assertEqual(scan([8], 4, offset=62), (8, 2))

    def test_empty_and_max(self):
        self.assertEqual(scan([], 4), (0, 0))
        self.assertEqual(scan([2**32-1], 4), (2**32-1, 1))

    def test_invalid(self):
        for args in [(3, 64), (4, 0)]:
            with self.assertRaises(ValueError):
                scan([8], *args)
