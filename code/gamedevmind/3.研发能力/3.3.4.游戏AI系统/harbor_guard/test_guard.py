import csv
import json
import unittest
from check_guard import ROOT, expected, report, route, verify


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.runs = json.loads((ROOT/"encounters.json").read_text(encoding="utf-8"))["runs"]
        with (ROOT/"results.csv").open(encoding="utf-8-sig") as f:
            self.rows = list(csv.reader(f))[1:]
        self.actions = verify(self.runs, self.rows)

    def test_capture(self):
        self.assertEqual(report(ROOT/"results.csv")["ticks"], 71)
        self.assertEqual(len(self.actions), 9)

    def test_delay(self):
        self.assertEqual(self.actions["normal"], ["move", "move", "aim", "hold", "hit"])
        self.assertEqual(self.actions["quick"], ["move", "move", "aim", "hit"])

    def test_last_possible_interrupt(self):
        for name in ("dodge", "last"):
            self.assertEqual(self.actions[name][4], "cancel")
            self.assertLess(self.actions[name].index("aim", 5), self.actions[name].index("hit"))

    def test_memory_expires(self):
        blind = [r for r in self.rows if r[0] == "blind"]
        self.assertEqual([r[6] for r in blind[:6]], list("222001"))
        self.assertEqual([r[7] for r in blind[:5]], ["track", "search", "search", "idle", "idle"])

    def test_hidden_input_is_not_a_sensor(self):
        def trace(keys):
            return [r[6:] for r in expected(dict(id="test", delay=2, keys=keys))]
        self.assertEqual(trace(".HU.."), trace(".HD.."))
        self.assertNotEqual(trace(".HU..H"), trace(".HD..H"))

    def test_no_prior_observation(self):
        self.assertEqual(self.actions["unseen"][:4], ["wait"]*4)

    def test_box(self):
        self.assertEqual(route((3, 2), 2, True), (3, 1))
        self.assertEqual(route((3, 2), 2, False), (4, 2))
        self.assertEqual(route((3, 1), 2, False), (4, 1))
        self.assertEqual(self.actions["detour"], self.actions["clear"])

    def test_occupied_cell(self):
        self.assertEqual(list(expected(dict(id="test", delay=2, keys="..B")))[2][4], "0")

    def test_missing_tick(self):
        with self.assertRaisesRegex(ValueError, "tick count"):
            verify(self.runs, self.rows[1:])

    def test_duplicate_scenario(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            verify(self.runs + self.runs[:1], self.rows)

    def test_incorrect_transition(self):
        for i in range(12):
            with self.subTest(i=i), self.assertRaisesRegex(ValueError, "mismatch"):
                row = self.rows[0].copy()
                row[i] = "wrong"
                verify(self.runs, [row]+self.rows[1:])

    def test_unknown_input(self):
        with self.assertRaisesRegex(ValueError, "input"):
            list(expected(dict(id="test", delay=2, keys="?")))
