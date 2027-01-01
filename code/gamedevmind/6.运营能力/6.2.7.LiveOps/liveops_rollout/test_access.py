import unittest
from demo import BEFORE, BEGIN, MID, PERMIT
from operations import authorize


class AccessTests(unittest.TestCase):
    def test_normal_and_unknown(self):
        self.assertEqual(authorize("ops-east", "east", "read", MID)[-1], "standard")
        self.assertEqual(authorize("unknown", "east", "read", MID)[-1], "deny")

    def test_start_and_expiry(self):
        for instant, decision in ((BEGIN, "temporary"), (BEFORE, "temporary"), (MID, "deny")):
            self.assertEqual(authorize("support", "east", "read", instant, PERMIT),
                             ("support", "east", "read", decision))

    def test_zone_and_action(self):
        for zone, action in (("west", "read"), ("east", "write")):
            self.assertEqual(authorize("support", zone, action, BEFORE, PERMIT)[-1], "deny")

    def test_missing_or_wrong_approval(self):
        for approval in (("", "duty-lead"), ("ticket-7", "self")):
            self.assertEqual(authorize("support", "east", "read", BEFORE, PERMIT[:4] + approval)[-1],
                             "deny")
