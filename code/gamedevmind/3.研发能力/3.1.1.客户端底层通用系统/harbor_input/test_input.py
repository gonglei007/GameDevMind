import csv
import json
import unittest

from check_input import ROOT, report, verify, devices


def records(name):
    with (ROOT/"records"/name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


class InputReplay(unittest.TestCase):
    def setUp(self):
        self.rows = records("track.csv")

    def reject(self, index, **changes):
        self.rows[index].update(changes)
        with self.assertRaises(ValueError):
            verify(self.rows)

    def test_archive(self):
        data = json.loads((ROOT/"capture.json").read_text(encoding="utf-8"))
        self.assertEqual(report(ROOT/"records"), data["summary"])

    def test_counts(self):
        groups = verify(self.rows)
        self.assertEqual([(g["rise"], g["copies"], len(g["commands"])) for g in groups.values()],
                         [(5, 9, 8), (6, 4, 8), (7, 2, 8)])

    def test_truncated(self):
        with self.assertRaises(ValueError):
            verify(self.rows[:-1])

    def test_order(self):
        self.reject(1, frame="1")

    def test_short_tap(self):
        self.reject(3, pressed="")

    def test_same_tick_reorder(self):
        self.reject(12, assigned="413@21|404@21")

    def test_no_tick(self):
        self.reject(30+6, pending="0")

    def test_duplicate(self):
        self.reject(1, assigned="40@2|40@3")

    def test_exact_boundary(self):
        self.reject(23, assigned="800@41")

    def test_stale_binding(self):
        self.reject_device("Space", "1")

    def test_drift(self):
        self.reject_device("Drift", "0.1")

    def test_touch_duplicate(self):
        self.reject_device("Ended", "1")

    def test_nonfinite(self):
        self.reject_device("Half", "nan")

    def test_delta_reset(self):
        self.reject_device("Idle", "24")

    def reject_device(self, sample, value):
        rows = records("devices.csv")
        next(row for row in rows if row["sample"] == sample)["value"] = value
        with self.assertRaises(ValueError):
            devices(rows)
