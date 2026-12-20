from pathlib import Path
import tempfile
import unittest

from arena import Arena
from loopback import request


class LoopbackTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a = Arena(Path(tmp.name) / "arena.db")
        self.addCleanup(self.a.close)
        self.a.admit("M", "R", 5, 10, 0)
        self.a.settle(1, 1)

    def test_success(self):
        self.assertEqual(request(self.a, "R", "M"), ("ok", {"match": "M", "role": "R", "coins": 10}))

    def test_timeout_before_commit(self):
        self.assertEqual(request(self.a, "R", "M", "before_commit"), ("timeout", None))
        self.assertEqual(self.a.balance("R"), 0)
        self.assertEqual(request(self.a, "R", "M")[0], "ok")
        self.assertEqual(self.a.balance("R"), 10)

    def test_timeout_after_commit(self):
        self.assertEqual(request(self.a, "R", "M", "after_commit"), ("timeout", None))
        self.assertEqual(self.a.balance("R"), 10)
        self.assertEqual(request(self.a, "R", "M")[0], "ok")
        self.assertEqual(self.a.balance("R"), 10)

    def test_eof_without_application_reply(self):
        self.assertEqual(request(self.a, "R", "M", "lost_response"), ("eof", None))
        self.assertEqual(request(self.a, "R", "M")[0], "ok")
        self.assertEqual(self.a.balance("R"), 10)
