import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from build import compile_pack, load, publish
from demo import SAMPLE, sample


class LoaderTests(unittest.TestCase):
    def test_file_and_memory(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "pack.json"
            publish(SAMPLE, out)
            memory = load(lambda: compile_pack(sample()), "s1")
            self.assertEqual(memory["skill"], "cost=3")
            self.assertEqual(load(out.read_bytes, "s1"), memory)

    def test_wrong_version(self):
        with self.assertRaisesRegex(ValueError, "wrong version"):
            load(lambda: compile_pack(sample()), "s2")

    def test_unknown_format(self):
        with self.assertRaisesRegex(ValueError, "unsupported format"):
            load(lambda: b'{"format":true}', "s1")

    def test_broken_reference(self):
        data = compile_pack(sample()).replace(b'["rig"]', b'["removed"]')
        with self.assertRaisesRegex(ValueError, "clip -> removed"):
            load(lambda: data, "s1")
