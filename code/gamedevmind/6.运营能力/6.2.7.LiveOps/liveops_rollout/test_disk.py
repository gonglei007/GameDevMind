import unittest
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from operations import log_probe


class LogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.folder = Path(cls.tmp.name)
        cls.result = log_probe(cls.folder)
        print("log_probe", cls.result)

    def test_platform_path(self):
        self.assertEqual(self.result[0], "open-rename" if sys.platform.startswith("linux") else "close-rename")
        self.assertTrue(self.result[1])

    def test_previous_file_grew(self):
        self.assertEqual(self.result[2:4], (4096, 5120))

    def test_new_file_after_reopen(self):
        self.assertEqual(self.result[4:], (0, 128))

    def test_existing_directory_not_overwritten(self):
        with self.assertRaises(FileExistsError):
            log_probe(self.folder)
