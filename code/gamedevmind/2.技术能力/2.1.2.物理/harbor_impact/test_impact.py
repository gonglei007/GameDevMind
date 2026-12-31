import csv
import json
import unittest
from check_impact import ROOT, report, verify


class PierTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((ROOT/"trials.json").read_text(encoding="utf-8"))["trials"]
        with (ROOT/"results.csv").open(encoding="utf-8-sig") as f:
            self.rows = list(csv.reader(f))[1:]
        self.final = verify(self.plan, self.rows)["final"]

    def test_capture(self):
        self.assertEqual(report(ROOT/"results.csv")["samples"], 47)
        self.assertEqual(len(self.final), 10)

    def test_tunneling(self):
        self.assertGreater(self.final["discrete"]["x"], 1.3)
        for name in ("continuous", "substeps"):
            self.assertAlmostEqual(self.final[name]["x"], .8, places=4)
            self.assertAlmostEqual(self.final[name]["vx"], 0, places=4)

    def test_contact_before_rest(self):
        rows = [r for r in self.rows if r[0] == "substeps"]
        self.assertEqual([float(r[5]) for r in rows[3:5]], [100, 0])
        self.assertEqual(rows[3][3], rows[4][3])

    def test_oblique_response(self):
        for name, vx in (("bounce", -2), ("slide", 0)):
            self.assertAlmostEqual(self.final[name]["vx"], vx, places=4)
            self.assertAlmostEqual(self.final[name]["vz"], 3, places=4)

    def test_impulse(self):
        self.assertAlmostEqual(self.final["light"]["vx"], 2*self.final["heavy"]["vx"], places=4)

    def test_integrator(self):
        coarse, fine = self.final["push"], self.final["fine"]
        self.assertEqual(coarse["vx"], fine["vx"])
        self.assertAlmostEqual(coarse["x"]-.2, 2*(fine["x"]-.2), places=4)

    def test_controller(self):
        c = self.final["controller"]
        self.assertEqual(c["side"], 1)
        self.assertLess(c["x"], .8)
        self.assertAlmostEqual(c["z"], 1, places=4)

    def test_missing_sample(self):
        with self.assertRaisesRegex(ValueError, "count"):
            verify(self.plan, self.rows[:-1])

    def test_reordered_rows(self):
        with self.assertRaisesRegex(ValueError, "order"):
            verify(self.plan, self.rows[::-1])

    def test_wrong_timing(self):
        self.plan[0]["ms"] = 10
        with self.assertRaisesRegex(ValueError, "time step"):
            verify(self.plan, self.rows)

    def test_duplicate_trial(self):
        self.plan[1] = self.plan[0]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            verify(self.plan, self.rows)

    def test_corrupt_data(self):
        for field in range(3, 9):
            for value in ("nan", "inf", "123"):
                with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, "mismatch"):
                    sample = self.rows[1].copy()
                    sample[field] = value
                    verify(self.plan, [self.rows[0], sample]+self.rows[2:])
