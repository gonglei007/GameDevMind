import unittest
from datetime import timedelta
from demo import ASSETS, END
from operations import inventory


class AssetTests(unittest.TestCase):
    def test_indirect_expiry(self):
        self.assertEqual(inventory(ASSETS, "event", END), [("domain", "expiry")])

    def test_boundary_and_owner(self):
        rows = dict(ASSETS, domain=(" ", END, []))
        self.assertEqual(inventory(rows, "event", END), [("domain", "expiry"), ("domain", "owner")])

    def test_missing(self):
        rows = dict(ASSETS)
        del rows["cdn"]
        self.assertEqual(inventory(rows, "event", END), [("cdn", "missing")])

    def test_shared_and_cyclic_dependencies(self):
        rows = dict(ASSETS, domain=("ops", END + timedelta(days=2), ["event", "cdn"]))
        self.assertEqual(inventory(rows, "event", END), [])
