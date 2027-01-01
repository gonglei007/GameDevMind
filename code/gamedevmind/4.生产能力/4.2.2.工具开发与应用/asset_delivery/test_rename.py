import unittest
from assets import index, preview
from demo import sample


class RenameTests(unittest.TestCase):
    def setUp(self):
        self.rows = sample()["assets"]

    def test_swap_then_undo(self):
        changed, undo = preview(self.rows, {"rig": "Flash", "fx": "HeroRig"})
        self.assertEqual(index(changed)["rig"]["name"], "Flash")
        self.assertEqual(preview(changed, undo)[0], self.rows)

    def test_case_collision_leaves_input(self):
        with self.assertRaisesRegex(ValueError, "conflict"):
            preview(self.rows, {"rig": "Bones", "clip": "flash"})
        self.assertEqual(self.rows, sample()["assets"])

    def test_unknown_and_invalid(self):
        for change in ({"missing": "Name"}, {"rig": "bad/path"}):
            with self.assertRaises(ValueError):
                preview(self.rows, change)

    def test_references_use_ids(self):
        changed, _ = preview(self.rows, {"rig": "Bones"})
        self.assertEqual(index(changed)["clip"]["deps"], ["rig"])
        self.assertEqual(index(self.rows)["rig"]["name"], "HeroRig")
