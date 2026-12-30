import unittest

from review import CASES, load, percentile, summarize


class FrameReviewTests(unittest.TestCase):
    def setUp(self):
        self.data = load()
        self.ui = [b for b in self.data["blocks"] if b["scenario"] == "ui"]

    def test_archived_ui_tradeoff(self):
        a, b = summarize(self.ui, 6).values()
        self.assertEqual((a["work"], b["work"]), (0.3473, 0.0718))
        self.assertEqual((a["p95"], b["p95"]), (5.6905, 5.6552))
        self.assertEqual((a["p99"], b["p99"]), (5.7633, 5.834))
        self.assertEqual((a["over"], b["over"]), (3, 1))
        self.assertEqual(a["peak"], (7.9634, 3, 8, 0.3159))
        self.assertEqual(b["peak"], (6.101, 4, 74, 0.0731))

    def test_pair_by_round_not_file_order(self):
        report = summarize(list(reversed(self.ui)), 6)
        delta = [round(b - a, 4) for a, b in zip(report["A"]["rounds"], report["B"]["rounds"])]
        self.assertEqual(delta, [-0.031, 0.0501, -0.0884, -0.0312])

    def test_all_scenarios_and_exit_points(self):
        for name in CASES:
            samples = [b for b in self.data["blocks"] if b["scenario"] == name]
            self.assertEqual([row["over"] for row in summarize(samples, 1000 / 60).values()], [0, 0])
        for v, retained in (("A", 4), ("B", 0)):
            rooms = [b for b in self.data["transitions"] if b["variant"] == v]
            self.assertEqual(sorted(b["round"] for b in rooms), list(range(4)))
            self.assertEqual(sum(b["textureAfterExit"] for b in rooms), retained)
            self.assertTrue(all(b["liveAfterCleanup"] == 0 for b in rooms))

    def test_nearest_rank(self):
        self.assertEqual(percentile(list(range(400, 0, -1)), 99), 396)
        self.assertEqual(percentile([3, 1, 2], 95), 3)
        for p in (0, 101, -1):
            with self.assertRaises(ValueError):
                percentile([1], p)

    def test_threshold_is_strict(self):
        self.assertEqual(summarize(self.ui, 6.101)["B"]["over"], 0)
        for limit in (0, -1, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                summarize(self.ui, limit)

    def test_incomplete_or_repeated_round(self):
        for samples in (self.ui[:-1], self.ui + self.ui[:1]):
            with self.assertRaises(ValueError):
                summarize(samples, 6)

    def test_wrong_experiment(self):
        self.ui[0]["scenario"] = "pool"
        with self.assertRaises(ValueError):
            summarize(self.ui, 6)

    def test_missing_frame(self):
        self.ui[0]["cpuMs"].pop()
        with self.assertRaises(ValueError):
            summarize(self.ui, 6)

    def test_bad_clock_pair(self):
        for t in (-1, float("nan"), 0.0001):
            self.ui[0]["intervalMs"][0] = t
            with self.assertRaises(ValueError):
                summarize(self.ui, 6)
