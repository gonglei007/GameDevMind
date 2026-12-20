import unittest
from contextlib import closing
from event import balance, claim, connect, replay


class ReviewTests(unittest.TestCase):
    def test_negative_control_and_fix(self):
        self.assertEqual(replay("request"), ("granted", "granted", 20))
        self.assertEqual(replay("once"), ("granted", "receipt", 10))

    def test_request_retry_alone_hides_defect(self):
        with closing(connect(":memory:")) as db:
            for _ in range(2):
                claim(db, "spring", "R", "a", mode="request")
            self.assertEqual(balance(db, "R"), 10)

    def test_scope_is_role_and_event(self):
        with closing(connect(":memory:")) as db:
            for role, event in (("R", "spring"), ("R", "summer"), ("S", "spring")):
                claim(db, event, role, "a")
            self.assertEqual((balance(db, "R"), balance(db, "S")), (20, 10))

    def test_previous_record_survives_change(self):
        with closing(connect(":memory:")) as db:
            claim(db, "spring", "R", "a", mode="request")
            self.assertEqual(claim(db, "spring", "R", "b"), ("receipt", 10))
            self.assertEqual(balance(db, "R"), 10)

    def test_existing_duplicate_requires_review(self):
        with closing(connect(":memory:")) as db:
            for token in ("a", "b"):
                claim(db, "spring", "R", token, mode="request")
            self.assertEqual(claim(db, "spring", "R", "c"), ("review", 0))
            self.assertEqual(balance(db, "R"), 20)
