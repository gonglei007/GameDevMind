import unittest
from runtime import Lifecycle


class ResumeTests(unittest.TestCase):
    def test_order(self):
        for a, b in [("focused", "visible"), ("visible", "focused")]:
            app = Lifecycle()
            app.send(a)
            self.assertFalse(app.running)
            app.send(b)
            app.send(b)
            self.assertEqual(app.actions, ["start"])

    def test_resume(self):
        app = Lifecycle()
        for k in ["visible", "focused"]:
            app.send(k)
        app.send("visible", False)
        app.send("focused", False)
        app.send("focused")
        self.assertFalse(app.running)
        app.send("visible")
        self.assertEqual(app.actions, ["start", "stop", "start"])

    def test_exit(self):
        app = Lifecycle()
        for event in ("visible", "focused", "exit", "exit", "visible", "focused"):
            app.send(event)
        self.assertFalse(app.running)
        self.assertEqual(app.actions, ["start", "stop"])

    def test_invalid(self):
        app = Lifecycle()
        with self.assertRaises(ValueError):
            app.send("other")
        with self.assertRaises(ValueError):
            app.send("visible", 1)
