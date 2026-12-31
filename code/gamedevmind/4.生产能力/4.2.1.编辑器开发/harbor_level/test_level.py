import csv
import json
import unittest

from check_level import ROOT, report, solve, verify


class TideTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "level.json").read_text(encoding="utf-8"))
        with (ROOT / "results.csv").open(encoding="utf-8-sig", newline="") as f:
            self.rows = list(csv.DictReader(f))
        self.result = solve(self.data)

    def test_capture(self):
        self.assertEqual(report(ROOT / "results.csv")["profiles"], self.result)

    def test_open(self):
        self.assertEqual(self.result["open"], dict(first=5, second=7, steps=12, routes=2,
                                                  visible=1, passable=1))

    def test_narrow(self):
        self.assertEqual(self.result["narrow"], dict(first=11, second=7, steps=18, routes=1,
                                                    visible=1, passable=0))

    def test_paired_sightline(self):
        for a, b in (("open","screen"), ("narrow","both")):
            self.assertEqual(dict(self.result[a], visible=0), self.result[b])

    def test_no_alternate(self):
        self.data["grid"][2] = "####X######"
        with self.assertRaisesRegex(ValueError, "unreachable"):
            solve(self.data)

    def test_empty_border(self):
        self.data["grid"][0] = "#.........#"
        with self.assertRaisesRegex(ValueError, "border"):
            solve(self.data)

    def test_extra_lamp(self):
        self.data["grid"][1] = "####BB..###"
        with self.assertRaisesRegex(ValueError, "duplicate"):
            solve(self.data)

    def test_shifted_landmark(self):
        self.data["grid"][1] = "####.B..###"
        with self.assertRaisesRegex(ValueError, "landmarks"):
            solve(self.data)

    def test_profile_drift(self):
        self.data["profiles"][0]["gap"] = .72
        with self.assertRaisesRegex(ValueError, "settings"):
            solve(self.data)

    def test_missing_capture(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            verify(self.result, self.rows[:-1])

    def test_duplicate_capture(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            verify(self.result, self.rows + self.rows[:1])

    def test_bad_readings(self):
        for column in ("visible","pass","steps"):
            with self.assertRaisesRegex(ValueError, "mismatch"):
                verify(self.result, [dict(self.rows[0], **{column: "0"})])
