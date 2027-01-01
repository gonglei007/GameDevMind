import unittest
from runtime import Walker
from demo import replay, VIEW, TONE


class FrameTests(unittest.TestCase):
    def test_full_replay(self):
        r = replay()
        self.assertEqual((r["stale"], r["cancelled"], r["cost"], r["goal"]), (False, None, 4, (2, 0)))
        expected = [(0, 1), (0, 1), (1, 1), (2, 1), (2, 0), (2, 0)]
        self.assertEqual(r["frames"], [(p, p, p == (2, 0)) for p in expected])
        self.assertEqual(r["sounds"], [(8000, TONE)])
        self.assertEqual((r["retained"], r["unloaded"]), (1, ["pin"]))
        self.assertEqual(r["actions"], ["start", "stop"] * 2)
        print("replay_check", r["cost"], len(r["frames"]), len(r["sounds"]), r["unloaded"])

    def test_repeated_tick(self):
        w = Walker(VIEW, [(0, 0), (0, 1), (1, 1)])
        a = w.advance(1, True)
        self.assertIs(w.advance(1, True), a)
        self.assertTrue(w.advance(2, True).arrived)
        self.assertEqual(a.actor, (0, 1))

    def test_stale_tick(self):
        w = Walker(VIEW, [(1, 1)])
        self.assertFalse(w.advance(2, True).arrived)
        with self.assertRaises(ValueError):
            w.advance(1, True)

    def test_invalid_path(self):
        with self.assertRaises(ValueError):
            Walker(VIEW, [])
        w = Walker(VIEW, [(0, 0), (4, 0)])
        with self.assertRaises(ValueError):
            w.advance(1, True)
        self.assertIsNone(w.last)
        self.assertEqual(w.index, 0)
