import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from diagnostics import compare


class ManifestTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a, self.b = Path(tmp.name) / "a", Path(tmp.name) / "b"
        self.a.mkdir()
        self.b.mkdir()

    def test_newline(self):
        (self.a / "记录.txt").write_bytes(b"a\r\nb")
        (self.b / "记录.txt").write_bytes(b"a\nb")
        self.assertEqual(compare(self.a, self.b), ([], [], []))

    def test_changed(self):
        (self.a / "v").write_bytes(b"8")
        (self.b / "v").write_bytes(b"80")
        self.assertEqual(compare(self.a, self.b), ([], [], ["v"]))

    def test_missing(self):
        (self.a / "v1").touch()
        (self.b / "v2").touch()
        self.assertEqual(compare(self.a, self.b), (["v1"], ["v2"], []))

    def test_invalid_encoding(self):
        (self.a / "file").write_bytes(b"\xff")
        with self.assertRaises(UnicodeDecodeError):
            compare(self.a, self.b)
