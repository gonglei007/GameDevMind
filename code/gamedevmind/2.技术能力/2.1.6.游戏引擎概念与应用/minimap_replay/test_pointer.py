import unittest
from runtime import Gesture
from demo import VIEW


class PointerTests(unittest.TestCase):
    def test_modal(self):
        g = Gesture(VIEW)
        g.down(1, (50, 100))
        g.dialog(True)
        g.dialog(False)
        self.assertIsNone(g.up(1, (250, 100)))

    def test_second_pointer(self):
        g = Gesture(VIEW)
        g.down(1, (50, 100))
        g.down(2, (50, 100))
        self.assertIsNone(g.up(2, (250, 100)))
        self.assertEqual(g.up(1, (250, 100)), (2, 0))
        self.assertIsNone(g.up(1, (250, 100)))

    def test_margins(self):
        g = Gesture(VIEW)
        g.down(1, (0, 0))
        self.assertIsNone(g.up(1, (50, 100)))
        g.down(1, (50, 100))
        self.assertIsNone(g.up(1, (0, 0)))

    def test_cancelled(self):
        g = Gesture(VIEW)
        g.dialog(True)
        g.down(1, (50, 100))
        g.dialog(False)
        self.assertIsNone(g.up(1, (50, 100)))
        g.down(1, (50, 100))
        g.cancel()
        self.assertIsNone(g.up(1, (50, 100)))
