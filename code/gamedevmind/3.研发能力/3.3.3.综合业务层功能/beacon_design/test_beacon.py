import io
import unittest
from contextlib import redirect_stdout
from dataclasses import replace

from beacon import BAY, MAPS, WEST, Route, play, replay, solve, trial, tuned, voyage


class BeaconTest(unittest.TestCase):
    def test_decision_changes_next_reserve(self):
        result = voyage(BAY, "L")
        self.assertEqual(result["steps"], [dict(stop="西堤", action="L", oil=3, bank=2, reserve=2)])
        self.assertEqual(result["score"], 0)

    def test_zero_at_port(self):
        result = voyage(BAY, "LDL")
        self.assertEqual((result["status"], result["fuel"], result["score"]), ("home", 0, 5))

    def test_zero_before_port(self):
        result = voyage(BAY, "LL")
        self.assertEqual((result["status"], result["bank"], result["score"]), ("sunk", 6, 0))

    def test_overdraft_and_terminal(self):
        for keys in ("LLD", "DDDD", "DX"):
            with self.assertRaises(ValueError):
                voyage(BAY, keys)
        with self.assertRaises(ValueError):
            voyage(MAPS["cape"], "LDL")

    def test_all_home_routes(self):
        self.assertEqual(solve(BAY)["scores"], {"DDD": 0, "DDL": 3, "DLD": 4, "LDD": 2, "LDL": 5})

    def test_tuning_and_ties(self):
        self.assertEqual(solve(tuned(4))["winners"], ["LDL"])
        self.assertEqual(set(solve(tuned(5))["winners"]), {"DLD", "LDL"})
        self.assertEqual(solve(tuned(6))["winners"], ["DLD"])

    def test_transfer(self):
        self.assertEqual(solve(MAPS["dock"])["winners"], ["DL"])
        self.assertEqual(solve(MAPS["cape"])["winners"], ["DLL"])

    def test_goal_unreachable(self):
        self.assertFalse(solve(replace(BAY, goal=6))["reachable"])
        self.assertTrue(solve(replace(BAY, fuel=6, goal=6))["reachable"])

    def test_invalid_data(self):
        for route in ((1, (WEST, WEST), 1), (3, (WEST, WEST), 2), (1, (), 2),
                      (2, (("a", 1, 2),), 1), (2, (("a", 2, True),), 2),
                      (2, (("a", 2, 1),), 0), (2, (("a", 2, 1), WEST, ("b", 2, 1)), 1)):
            with self.assertRaises(ValueError):
                Route(*route)

    def test_no_free_decision(self):
        self.assertEqual(solve(replace(BAY, fuel=3))["scores"], {"DDD": 0})
        self.assertEqual(len(solve(replace(BAY, fuel=7))["scores"]), 8)

    def test_explicit_exit_in_denominator(self):
        self.assertEqual(trial([("x", "quit", "quit")]), dict(players=1, bay_home=0, cape_goal=0))

    def test_missing_or_duplicate(self):
        row = ("x", "DDD", "DDD")
        for rows in ([], [row, row], [("x", "L", "DDD")], [("x", "DDD", None)]):
            with self.assertRaises(ValueError):
                trial(rows)

    def test_trials(self):
        self.assertEqual(replay()["trials"], {"A": dict(players=6, bay_home=3, cape_goal=2),
                                               "B": dict(players=6, bay_home=5, cape_goal=2)})

    def session(self, name, keys, hint=False):
        stream = io.StringIO()
        with redirect_stdout(stream):
            result = play(MAPS[name], hint, lambda _: next(keys))
        return result, stream.getvalue()

    def test_hint_does_not_choose(self):
        normal, plain = self.session("bay", iter("LL"))
        assisted, output = self.session("bay", iter("LL"), True)
        self.assertNotIn("后续至少需要", plain)
        self.assertIn("点灯后余油 0 后续至少需要 1", output)
        self.assertEqual(assisted, normal)

    def test_invalid_input_and_retry(self):
        result, output = self.session("cape", iter("xLDLD"))
        self.assertEqual(output.count("本段未前进"), 2)
        self.assertEqual(result, voyage(MAPS["cape"], "LDD"))

    def test_quit(self):
        self.assertIsNone(self.session("bay", iter("Q"))[0])


if __name__ == "__main__":
    unittest.main()
