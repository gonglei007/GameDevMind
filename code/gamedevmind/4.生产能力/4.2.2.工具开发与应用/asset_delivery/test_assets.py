import unittest
from assets import ordered
from demo import sample


class AssetTests(unittest.TestCase):
    def setUp(self):
        self.rows = sample()["assets"]

    def test_dependencies_first_and_stable(self):
        order = [r["id"] for r in ordered(self.rows)]
        self.assertLess(order.index("rig"), order.index("clip"))
        self.assertLess(order.index("fx"), order.index("skill"))
        self.assertEqual(ordered(self.rows), ordered(self.rows[::-1]))

    def test_missing(self):
        with self.assertRaisesRegex(ValueError, "clip -> rig"):
            ordered(self.rows[1:])

    def test_cycle(self):
        self.rows[0]["deps"] = ["fx"]
        with self.assertRaisesRegex(ValueError, "cycle"):
            ordered(self.rows)

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, "duplicate id"):
            ordered(self.rows * 2)
