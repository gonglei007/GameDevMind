import unittest
from assets import isolate, ordered
from demo import fault, sample


class SupportTests(unittest.TestCase):
    def test_same_failure_and_repair(self):
        rows = sample()["assets"]
        broken = rows[1:]
        reduced = isolate(broken, "skill")
        self.assertEqual((len(broken), len(reduced)), (5, 4))
        self.assertEqual(fault(lambda: ordered(broken)), fault(lambda: ordered(reduced)))
        self.assertEqual(len(ordered(reduced + [rows[0]])), 5)

    def test_cycle_terminates(self):
        rows = sample()["assets"]
        rows[0]["deps"] = ["clip"]
        reduced = isolate(rows, "clip")
        self.assertEqual(len(reduced), 2)
        with self.assertRaisesRegex(ValueError, "cycle"):
            ordered(reduced)

    def test_isolated_copy(self):
        rows = sample()["assets"]
        isolate(rows, "clip")[0]["deps"].clear()
        self.assertEqual(rows, sample()["assets"])

    def test_wrong_root(self):
        with self.assertRaisesRegex(ValueError, "unknown root"):
            isolate(sample()["assets"], "missing")
