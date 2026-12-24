from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from controls import EXPECTED, exercise, reconnect, verify


class FailureControls(unittest.TestCase):
    def test_actual_replay(self):
        self.assertEqual(exercise(), EXPECTED)

    def test_same_timeout_on_opposite_sides_of_commit(self):
        for fault, balance in (("before_commit", 0), ("after_commit", 10)):
            with self.subTest(fault=fault), TemporaryDirectory() as tmp:
                self.assertEqual(reconnect(Path(tmp), True, fault),
                                 dict(reply="timeout", committed=balance, balance=10, receipts=["M"]))

    def test_not_triggered_or_wrong_reason(self):
        for name in EXPECTED:
            for mutation in ("no_fault", "unrelated", "relapse"):
                trace = deepcopy(EXPECTED)
                pair = trace[name]
                if mutation == "no_fault":
                    pair["broken"] = pair["repaired"]
                elif mutation == "unrelated":
                    pair["broken"] = {"timeout": True}
                else:
                    pair["repaired"] = pair["broken"]
                with self.subTest(case=name, mutation=mutation), self.assertRaises(ValueError):
                    verify(trace)
