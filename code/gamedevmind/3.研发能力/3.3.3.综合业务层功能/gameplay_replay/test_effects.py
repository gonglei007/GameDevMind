import unittest
from combat import Effect


class EffectTests(unittest.TestCase):
    def test_cross_marker_and_resample(self):
        fx = Effect()
        token = fx.play()
        for frame in (1, 3, 6, 6, 2, 4):
            fx.sample(token, frame)
        self.assertEqual((fx.starts, fx.active), (1, True))

    def test_cancel_before_marker(self):
        fx = Effect()
        token = fx.play()
        fx.sample(token, 3)
        fx.cancel()
        fx.sample(token, 4)
        self.assertEqual((fx.starts, fx.stops), (0, 0))

    def test_cancel_after_marker(self):
        fx = Effect()
        fx.sample(fx.play(), 4)
        fx.cancel()
        fx.cancel()
        self.assertEqual((fx.starts, fx.stops, fx.active), (1, 1, False))

    def test_replay_rejects_old_event(self):
        fx = Effect()
        old = fx.play()
        fx.sample(old, 5)
        current = fx.play()
        fx.sample(old, 7)
        self.assertFalse(fx.active)
        fx.sample(current, 4)
        self.assertEqual((fx.starts, fx.stops), (2, 1))
