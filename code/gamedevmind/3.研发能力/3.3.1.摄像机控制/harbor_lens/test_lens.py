import csv
import json
import unittest

from check_lens import ROOT, report, verify


class LensTest(unittest.TestCase):
    def setUp(self):
        with (ROOT/"frames/track.csv").open(encoding="utf-8-sig", newline="") as stream:
            self.rows = list(csv.DictReader(stream))

    def reject(self, index, **changes):
        self.rows[index].update(changes)
        with self.assertRaises(ValueError):
            verify(self.rows)

    def test_archive(self):
        self.assertEqual(report(ROOT/"frames"), json.loads((ROOT/"capture.json").read_text())["summary"])

    def test_counterexamples(self):
        groups = verify(self.rows)
        self.assertEqual(groups["blend"]["hidden"], list(range(14, 20)))
        self.assertEqual(groups["ray"]["partial"], [12])
        self.assertEqual(groups["late"]["overlap"], [11, 27])
        self.assertTrue(all(not take["plane"] for take in groups.values()))

    def test_missing(self):
        with self.assertRaises(ValueError):
            verify(self.rows[:-1])

    def test_reorder(self):
        self.reject(18, frame="17")

    def test_missing_hit_sentinel(self):
        self.reject(61, ray="0")

    def test_unsafe_arm(self):
        self.reject(98+16, arm="5")

    def test_lost_shake(self):
        self.reject(147+27, x="1.848390")

    def test_cut_history(self):
        self.reject(40, focus=self.rows[39]["focus"])

    def test_misreported_volume(self):
        self.reject(147+27, overlap="0")

    def test_inverted_mask(self):
        self.reject(12, total="1")

    def test_slab_intersection(self):
        self.reject(98+27, plane="1")

    def test_nonfinite(self):
        self.reject(98+12, u="nan")
