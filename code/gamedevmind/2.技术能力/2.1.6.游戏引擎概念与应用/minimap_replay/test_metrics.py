import unittest
from navigation import evaluate
from demo import SAMPLES


class MetricsTests(unittest.TestCase):
    def test_confusion(self):
        self.assertEqual(evaluate({"a"}, SAMPLES), dict(tp=1, fp=1, fn=1, tn=1))

    def test_threshold(self):
        self.assertEqual(evaluate({"a"}, SAMPLES, .4), dict(tp=2, fp=1, fn=0, tn=1))

    def test_overlap(self):
        with self.assertRaises(ValueError):
            evaluate({"b"}, SAMPLES)
        with self.assertRaises(ValueError):
            evaluate(set(), SAMPLES*2)

    def test_invalid(self):
        for rows in ([], [("c", 1, True, float("nan"))], [("d", 1, 1, .5)]):
            with self.assertRaises(ValueError):
                evaluate(set(), rows)
