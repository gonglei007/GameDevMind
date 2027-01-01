import csv
from pathlib import Path
import tempfile
import unittest

import check_pose as pose


class PoseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"bad.csv"
        with (pose.ROOT/"poses.csv").open(encoding="utf-8") as f:
            self.rows = list(csv.reader(f))

    def reject(self, mode, frame, column, value, reason):
        self.rows[1+pose.MODES.index(mode)*61+frame][pose.HEADER.index(column)] = value
        with self.path.open("w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(self.rows)
        with self.assertRaisesRegex(ValueError, reason):
            pose.report(self.path)

    def test_contact(self):
        r = pose.report(pose.ROOT/"poses.csv")
        self.assertAlmostEqual(r["blend"]["maxMM"], 93.0418)
        self.assertLess(r["ik"]["maxMM"], .001)
        self.assertEqual(r["slow"]["over10mm"], 24)
        self.assertEqual(r["short"]["maxMM"], 80)
        self.assertEqual(r["cancel"]["endMarkers"], 0)

    def test_truncated(self):
        self.rows.pop()
        self.reject("ik", 4, "frame", "4", "sample count")

    def test_duplicate(self):
        self.reject("slow", 32, "frame", "31", "state")

    def test_no_cancel_cleanup(self):
        self.reject("cancel", 31, "solve", "1", "state")

    def test_late_end(self):
        self.reject("cancel", 45, "end", "1", "state")

    def test_extra_end(self):
        self.reject("ik", 46, "end", "1", "state")

    def test_bad_handle(self):
        self.reject("ik", 18, "tx", "0.55", "handle")

    def test_short_stretch(self):
        self.reject("short", 30, "wx", "0.56", "bone length")

    def test_wrong_marker(self):
        self.reject("ik", 30, "vy", "0.02", "skin")

    def test_nonfinite(self):
        self.reject("ik", 30, "fx", "nan", "invalid numbers")

    def test_mixer_drift(self):
        self.reject("blend", 30, "fx", "0.56", "mixer")

    def test_changed_unprobed_sample(self):
        self.reject("short", 2, "fx", "0.321", "poses.csv changed")
