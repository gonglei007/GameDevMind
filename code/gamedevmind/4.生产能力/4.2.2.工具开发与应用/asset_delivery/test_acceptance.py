import unittest
from acceptance import accept
from build import compile_pack
from demo import sample


class AcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.doc = sample()
        self.rows = self.doc["records"]

    def test_required_set(self):
        accept("s1", self.rows, 3)
        with self.assertRaisesRegex(ValueError, "missing cases"):
            accept("s1", self.rows[:1], 3)

    def test_duplicate_cannot_fill_gap(self):
        self.rows[2] = self.rows[1]
        with self.assertRaisesRegex(ValueError, "invalid case"):
            compile_pack(self.doc)

    def test_wrong_version_or_owner(self):
        for key, value in (("version", "s0"), ("owner", "")):
            rows = sample()["records"]
            rows[2][key] = value
            with self.assertRaisesRegex(ValueError, "stale"):
                accept("s1", rows, 3)

    def test_wrong_input_and_charge(self):
        for key, value in (("hit", 1), ("mana", 2), ("left", 3), ("state", "cast")):
            rows = sample()["records"]
            rows[2][key] = value
            with self.assertRaises(ValueError):
                accept("s1", rows, 3)

    def test_cost_change_invalidates_previous_results(self):
        skill = next(row for row in self.doc["assets"] if row["id"] == "skill")
        skill["data"] = "cost=4"
        with self.assertRaisesRegex(ValueError, "mismatch: cast"):
            compile_pack(self.doc)
        self.rows[0]["left"] = 2
        self.assertIn(b"cost=4", compile_pack(self.doc))
        skill["data"] = "cost=2"
        with self.assertRaisesRegex(ValueError, "matrix no longer covers cost"):
            compile_pack(self.doc)
