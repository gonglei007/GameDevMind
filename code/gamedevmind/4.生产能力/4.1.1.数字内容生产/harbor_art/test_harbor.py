import json
import unittest
from unittest.mock import patch

from verify import ROOT, inspect, read_frames, verify


class HarborTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = ROOT / "frames"
        cls.frames = read_frames(cls.folder)
        cls.baseline = json.loads((ROOT / "capture.json").read_text(encoding="utf-8"))

    def test_recorded_run(self):
        counts = verify(self.folder, self.baseline)
        self.assertEqual(counts["lit"]["lamp"], counts["busy"]["lamp"])
        self.assertGreater(counts["low"]["lamp"], 0)

    def test_windows_are_a_positive_control(self):
        with self.assertRaisesRegex(ValueError, "missing busy"):
            inspect(dict(self.frames, busy=self.frames["lit"]))

    def test_village_cannot_stay_bright(self):
        with self.assertRaisesRegex(ValueError, "unexpected bright"):
            inspect(dict(self.frames, lit=self.frames["busy"]))

    def test_failed_ignition(self):
        with self.assertRaisesRegex(ValueError, "missing lamp"):
            inspect(dict(self.frames, lit=self.frames["unlit"]))

    def test_already_lit(self):
        with self.assertRaisesRegex(ValueError, "unlit lamp"):
            inspect(dict(self.frames, unlit=self.frames["lit"]))

    def test_wrong_resolution(self):
        with self.assertRaisesRegex(ValueError, "invalid frame"):
            inspect(dict(self.frames, low=self.frames["lit"]))

    def test_wrong_control_regions(self):
        with patch("verify.VILLAGE", (70, 140, 440, 215)):
            with self.assertRaisesRegex(ValueError, "outside control"):
                inspect(self.frames)

    def test_missing_water_difference(self):
        with patch("verify.WATER", (0, 0, 10, 10)):
            with self.assertRaisesRegex(ValueError, "missing difference"):
                inspect(self.frames)

    def test_stale_source(self):
        changed = dict(self.baseline["sha256"], **{"HarborCapture.cs": "stale"})
        with self.assertRaisesRegex(ValueError, "source or frame"):
            verify(self.folder, dict(self.baseline, sha256=changed))

    def test_wrong_counts(self):
        with self.assertRaisesRegex(ValueError, "pixel counts"):
            verify(self.folder, dict(self.baseline, counts={}))


if __name__ == "__main__":
    unittest.main()
