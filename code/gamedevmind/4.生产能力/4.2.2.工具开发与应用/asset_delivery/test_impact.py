import unittest
from assets import affected, index
from demo import sample


class ImpactTests(unittest.TestCase):
    def setUp(self):
        self.old = sample()["assets"]
        self.new = sample()["assets"]

    def test_rig_change_is_transitive(self):
        index(self.new)["rig"]["data"] = "bones-v2"
        self.assertEqual(affected(self.old, self.new), ["clip", "fx", "rig", "skill"])

    def test_deleted_dependency(self):
        self.new.pop(0)
        self.assertEqual(affected(self.old, self.new), ["clip", "fx", "rig", "skill"])

    def test_rewire_and_addition(self):
        index(self.new)["clip"]["deps"] = ["rig2"]
        self.new.append(dict(self.old[0], id="rig2", name="NewRig"))
        self.assertEqual(affected(self.old, self.new), ["clip", "fx", "rig2", "skill"])

    def test_reorder_and_isolated_change(self):
        self.assertEqual(affected(self.old, self.new[::-1]), [])
        index(self.new)["music"]["data"] = "track-v2"
        self.assertEqual(affected(self.old, self.new), ["music"])
