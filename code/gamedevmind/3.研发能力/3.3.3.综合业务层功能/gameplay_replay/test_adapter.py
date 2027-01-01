import unittest
from world import Plugin


class PluginTests(unittest.TestCase):
    def test_missing_plugin_and_recovery(self):
        p = Plugin()
        self.assertIsNone(p.start(False))
        self.assertFalse(p.complete(None, True))
        self.assertEqual(p.state, "fallback")
        self.assertTrue(p.complete(p.start(), True))
        self.assertEqual(p.state, "ready")

    def test_stop_invalidates_callback(self):
        p = Plugin()
        token = p.start()
        p.stop()
        p.stop()
        self.assertFalse(p.complete(token, True))
        self.assertEqual(p.state, "off")

    def test_previous_generation(self):
        p = Plugin()
        prior, current = p.start(), p.start()
        self.assertFalse(p.complete(prior, True))
        self.assertEqual(p.state, "waiting")
        self.assertTrue(p.complete(current, True))

    def test_callback_only_once(self):
        p = Plugin()
        token = p.start()
        self.assertTrue(p.complete(token, False))
        self.assertFalse(p.complete(token, True))
        self.assertEqual(p.state, "fallback")
