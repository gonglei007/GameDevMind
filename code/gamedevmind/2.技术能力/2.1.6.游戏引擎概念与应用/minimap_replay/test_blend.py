import unittest
from media import over
from demo import BLACK


class BlendTests(unittest.TestCase):
    def test_double_alpha(self):
        red = over((1, 0, 0), .5, BLACK, premultiplied=False)
        self.assertEqual(red, (.5, 0, 0))
        self.assertEqual(over(red, .5, BLACK, premultiplied=True), red)
        self.assertEqual(over(red, .5, BLACK, premultiplied=False), (.25, 0, 0))

    def test_background(self):
        self.assertEqual(over((0, 1, 0), .5, (1, 0, 0), premultiplied=False), (.5, .5, 0))

    def test_extremes(self):
        for a in (0, 1):
            self.assertEqual(over((1, 1, 1), a, BLACK, premultiplied=False), (a, a, a))

    def test_invalid(self):
        for c in ((1, 0, 0), (-1, 0, 0), (0, 0)):
            with self.assertRaises(ValueError):
                over(c, .25, BLACK, premultiplied=True)
