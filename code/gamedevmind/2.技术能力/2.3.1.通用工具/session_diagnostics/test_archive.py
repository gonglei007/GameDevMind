import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from diagnostics import archive


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a, self.b = Path(tmp.name) / "a", Path(tmp.name) / "b"
        self.a.mkdir()
        self.b.mkdir()

    def test_repeat(self):
        (self.a / "1").write_bytes(b"8")
        plan = {"1": "room.txt"}
        self.assertEqual(archive(self.a, self.b, plan), ["room.txt"])
        self.assertFalse(list(self.b.iterdir()))
        self.assertEqual(archive(self.a, self.b, plan, apply=True), ["room.txt"])
        self.assertFalse(archive(self.a, self.b, plan, apply=True))
        self.assertEqual((self.a / "1").read_bytes(), (self.b / "room.txt").read_bytes())

    def test_conflict(self):
        for n in ["1", "2"]:
            (self.a / n).touch()
        for plan in [{"1": "A", "2": "a"}, {"1": "x"}, {"1": "é", "2": "e\u0301"}]:
            with self.assertRaises(ValueError):
                archive(self.a, self.b, plan, apply=True)
        self.assertFalse(list(self.b.iterdir()))

    def test_no_partial(self):
        (self.a / "1").touch()
        (self.a / "2").touch()
        (self.b / "y").write_bytes(b"keep")
        with self.assertRaises(FileExistsError):
            archive(self.a, self.b, {"1": "x", "2": "y"}, apply=True)
        self.assertFalse((self.b / "x").exists())
        self.assertEqual((self.b / "y").read_bytes(), b"keep")

    def test_invalid(self):
        (self.a / "1").touch()
        for name in ("../bad", "..", "dir/file", "a:b"):
            with self.assertRaises(ValueError):
                archive(self.a, self.b, {"1": name}, apply=True)
