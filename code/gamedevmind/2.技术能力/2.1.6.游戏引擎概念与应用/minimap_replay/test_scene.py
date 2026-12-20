import unittest
from runtime import Scene


class SceneTests(unittest.TestCase):
    def test_reentry(self):
        s = Scene()
        old, new = s.enter(), s.enter()
        self.assertFalse(s.loaded(old, "stale"))
        self.assertTrue(s.loaded(new, "pin"))
        self.assertEqual(s.marker, "pin")

    def test_exit(self):
        s = Scene()
        token = s.enter()
        s.exit()
        self.assertFalse(s.loaded(token, "pin"))
        self.assertIsNone(s.marker)

    def test_duplicate(self):
        s = Scene()
        token = s.enter()
        s.loaded(token, "pin")
        self.assertFalse(s.loaded(token, "duplicate"))
        self.assertEqual(s.marker, "pin")

    def test_unrelated(self):
        s = Scene()
        self.assertFalse(s.loaded(None, "bad"))
        self.assertFalse(s.loaded(Scene().enter(), "other"))
