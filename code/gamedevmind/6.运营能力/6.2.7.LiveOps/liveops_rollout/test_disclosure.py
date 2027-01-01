import unittest
from checks import disclosure
from demo import BEGIN, END, MID, FLOWS, RECORDS, SCOPE


class DisclosureTests(unittest.TestCase):
    def test_new_purpose(self):
        self.assertEqual(disclosure(SCOPE, FLOWS, RECORDS, MID), [FLOWS[1]])

    def test_complete_inventory(self):
        complete = RECORDS + [(SCOPE, FLOWS[1], "reviewer", "review-19", BEGIN, END)]
        self.assertEqual(disclosure(SCOPE, FLOWS, complete, BEGIN), [])

    def test_out_of_scope(self):
        for scope in (("market-B", "build-2"), ("market-A", "build-1")):
            with self.assertRaises(ValueError):
                disclosure(scope, FLOWS, RECORDS, MID)
        with self.assertRaises(ValueError):
            disclosure(SCOPE, [("stats-v3", "region", "metrics")], RECORDS, MID)

    def test_expiry_duplicates_and_missing_material(self):
        with self.assertRaises(ValueError):
            disclosure(SCOPE, FLOWS, RECORDS, END)
        for rows in (RECORDS * 2, [(SCOPE, FLOWS[0], "reviewer", "", BEGIN, END)]):
            with self.assertRaises(ValueError):
                disclosure(SCOPE, FLOWS, rows, MID)
