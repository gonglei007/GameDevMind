import unittest
from diagnostics import frame_delta


class CaptureTests(unittest.TestCase):
    def test_paired(self):
        off = [(1, 10), (2, 12), (3, 11), (4, 13)]
        on = [(4, 21), (3, 12), (2, 13), (1, 11)]
        self.assertEqual(frame_delta(off, on), (1, 8))

    def test_negative(self):
        self.assertEqual(frame_delta([(1, 12)], [(1, 10)]), (-2, -2))

    def test_mismatched(self):
        for rows in ([], [(2, 9)], [(1, 3), (1, 7)]):
            with self.assertRaises(ValueError):
                frame_delta([(1, 2)], rows)

    def test_invalid(self):
        for n in (-1, float("nan")):
            with self.assertRaises(ValueError):
                frame_delta([(1, n)], [(1, 4)])
