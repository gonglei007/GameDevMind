import unittest
from acceptance import verify_ui, walk
from build import compile_pack
from demo import sample


class StateTests(unittest.TestCase):
    def setUp(self):
        self.doc = sample()
        self.edges = self.doc["transitions"]

    def test_timeout_then_success(self):
        verify_ui(self.edges)
        self.assertEqual(walk(self.edges, ["timeout", "retry", "done"]),
                         ["loading", "error", "loading", "ready"])

    def test_empty_is_not_error(self):
        self.assertEqual(walk(self.edges, ["none", "refresh"]), ["loading", "empty", "loading"])
        self.edges["loading"]["none"] = "error"
        with self.assertRaises(ValueError):
            verify_ui(self.edges)

    def test_retry_self_loop(self):
        self.edges["error"]["retry"] = "error"
        with self.assertRaises(ValueError):
            compile_pack(self.doc)

    def test_missing_and_unexpected(self):
        del self.edges["error"]["retry"]
        with self.assertRaisesRegex(ValueError, "error/retry"):
            verify_ui(self.edges)
        self.edges["error"] = {"retry": "loading", "skip": "ready"}
        with self.assertRaisesRegex(ValueError, "unexpected"):
            verify_ui(self.edges)
