import unittest
from datetime import timedelta, timezone
from campaign import retention
from demo import AFTER, BEFORE, BEGIN, END, EVENTS


class RetentionTests(unittest.TestCase):
    def test_arrival_and_duplicates(self):
        self.assertEqual(retention(EVENTS, BEGIN.date(), END), (1, 3))
        self.assertEqual(retention(EVENTS[::-1], BEGIN.date(), END + timedelta(hours=2)), (2, 3))

    def test_zone(self):
        self.assertEqual(retention(EVENTS, BEGIN.date(), END, timezone.utc), (0, 3))

    def test_first_registration(self):
        earlier = BEGIN - timedelta(hours=1)
        rows = EVENTS + [("old", "A", "new", earlier, BEFORE)]
        self.assertEqual(retention(rows, BEGIN.date(), END), (0, 2))
        self.assertEqual(retention([], BEGIN.date(), END), (0, 0))

    def test_conflict_and_missing_timezone(self):
        for event in (("a1", "B", "login", AFTER, AFTER),
                      ("bad", "B", "login", AFTER.replace(tzinfo=None), AFTER)):
            with self.assertRaises(ValueError):
                retention(EVENTS + [event], BEGIN.date(), END)
