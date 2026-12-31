import shutil
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import check_light as light
from capture import capture


class LightTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.frames = Path(tmp.name)/"frames"
        shutil.copytree(light.ROOT/"frames", self.frames)

    def substitute(self, a, b, message):
        shutil.copyfile(self.frames/(a+".png"), self.frames/(b+".png"))
        with self.assertRaisesRegex(ValueError, message):
            light.report(self.frames)

    def test_controls(self):
        result = light.report(self.frames)
        self.assertEqual(result["controls"]["ground"]["sunVsAdjusted"], 498)
        self.assertEqual(result["controls"]["tower"]["fixedVsAdjusted"], 184)
        self.assertEqual(result["samples"]["mapped"][1], [106, 104, 101])

    def test_removed_shadow(self):
        self.substitute("sun", "shadow", "ground")

    def test_removed_fault(self):
        self.substitute("shadow", "stripe", "tower")

    def test_fault_retained(self):
        self.substitute("stripe", "shadow", "tower")

    def test_bad_normals(self):
        self.substitute("base", "normals", "normals")

    def test_tint_lit_twice(self):
        self.substitute("sun", "base", "base")

    def test_missing_mapping(self):
        self.substitute("shadow", "mapped", "mapped")

    def test_wrong_resolution(self):
        self.substitute("mapped", "half", "resolution")

    def test_missing(self):
        (self.frames/"base.png").unlink()
        with self.assertRaises(FileNotFoundError):
            light.report(self.frames)

    def test_corrupt(self):
        (self.frames/"base.png").write_bytes(b"invalid")
        with self.assertRaises(OSError):
            light.report(self.frames)

    def test_stale_inputs(self):
        with patch.object(light, "sources", return_value={}):
            with self.assertRaisesRegex(ValueError, "inputs"):
                light.report(self.frames)

    def test_refuse_project_reuse(self):
        with self.assertRaises(FileExistsError):
            capture("unused", self.frames)
