import unittest

from service import audit, bulletin, connect, discussion, handle, intake, queue, replay


class PlayerServiceTests(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)
        self.contact = ("c1", "r1", "G7", "game", 0)
        self.ticket = intake(self.db, *self.contact)
        handle(self.db, self.ticket, 1, "assign", "support")

    def test_posts_are_not_cases(self):
        posts = [("p1", "p1"), ("p2", "p1"), ("p2", "p1")]
        self.assertEqual(discussion(posts[::-1]), dict(posts=2, originals=1, shares=1))
        with self.assertRaises(ValueError):
            discussion(posts + [("p2", "p2")])
        with self.assertRaises(ValueError):
            discussion([("p1", "missing")])

    def test_same_role_and_subject_only(self):
        self.assertEqual(intake(self.db, "c2", "r1", "G7", "web", 3), self.ticket)
        self.assertNotEqual(intake(self.db, "c3", "r2", "G7", "web", 4), self.ticket)
        self.assertNotEqual(intake(self.db, "c4", "r1", "P9", "game", 5), self.ticket)
        stats = queue(self.db, 5)
        self.assertEqual((stats["tickets"], stats["contacts"]), (3, 4))

    def test_conflicting_contact(self):
        with self.assertRaises(ValueError):
            intake(self.db, "c1", "r2", "G7", "game", 0)
        self.assertEqual(queue(self.db, 3)["tickets"], 1)

    def test_unverified_identity(self):
        with self.assertRaises(ValueError):
            intake(self.db, "c2", "", "G7", "game", 2)

    def test_handoff_keeps_original_clock(self):
        handle(self.db, self.ticket, 9, "assign", "engineering")
        self.assertEqual(queue(self.db, 10)["overdue"], 0)
        self.assertEqual(queue(self.db, 11)["overdue"], 1)
        handle(self.db, self.ticket, 12, "reply", "answer")
        self.assertEqual(queue(self.db, 12)["overdue"], 1)
        self.assertEqual(queue(self.db, 12)["waiting"], 0)

    def test_first_reply_inclusive(self):
        handle(self.db, self.ticket, 10, "reply", "initial")
        handle(self.db, self.ticket, 13, "reply", "follow-up")
        self.assertEqual(queue(self.db, 13)["on_time"], 1)
        with self.assertRaises(ValueError):
            queue(self.db, 8)

    def test_close_needs_reply_and_evidence(self):
        with self.assertRaises(ValueError):
            handle(self.db, self.ticket, 2, "close", "evidence")
        handle(self.db, self.ticket, 2, "reply", "answer")
        with self.assertRaises(ValueError):
            handle(self.db, self.ticket, 3, "close", " ")

    def test_retry_after_close_and_new_contact(self):
        handle(self.db, self.ticket, 2, "reply", "answer")
        handle(self.db, self.ticket, 5, "close", "receipt")
        intake(self.db, *self.contact)
        self.assertEqual(queue(self.db, 6)["open"], 0)
        for _ in range(2):
            intake(self.db, "new", "r1", "G7", "web", 7)
        self.assertEqual(queue(self.db, 7)["reopens"], 1)
        with self.assertRaises(ValueError):
            handle(self.db, self.ticket, 8, "close", "receipt")
        handle(self.db, self.ticket, 8, "reply", "second")
        handle(self.db, self.ticket, 10, "close", "verified")
        self.assertEqual(queue(self.db, 10)["open"], 0)
        intake(self.db, "same-minute", "r1", "G7", "game", 10)
        self.assertEqual(queue(self.db, 10)["reopens"], 2)
        intake(self.db, "extra", "r1", "G7", "game", 12)
        with self.assertRaises(ValueError):
            handle(self.db, self.ticket, 11, "reply", "out-of-order")

    def test_missing_excludes_other_subject(self):
        intake(self.db, "c2", "r2", "P9", "game", 1)
        diff = audit(self.db, {"r1": 10, "r2": 10}, {}, {}, True)
        self.assertEqual(diff["missing"], ["r1", "r2"])
        self.assertEqual(diff["silent"], ["r2"])

    def test_equal_sum_does_not_mean_recovery(self):
        diff = audit(self.db, {"r1": 10, "r2": 10}, {"r1": 5, "r2": 15},
                     {"r1": True, "r2": True}, True)
        self.assertEqual(diff["wrong"], ["r1", "r2"])
        self.assertEqual(diff["status"], "reconcile")

    def test_incomplete_input(self):
        for expected, complete in [({}, True), ({"r1": 10}, False)]:
            self.assertEqual(audit(self.db, expected, {}, {}, complete), {"status": "unknown"})
        with self.assertRaises(ValueError):
            audit(self.db, {"r1": 10}, {"r2": 10}, {}, True)

    def test_missing_view_is_not_success(self):
        for visible in ({}, {"r1": False}):
            self.assertEqual(audit(self.db, {"r1": 10}, {"r1": 10}, visible, True)["status"], "verify")
        with self.assertRaises(ValueError):
            audit(self.db, {"r1": 10}, {"r1": 10}, {"r1": "false"}, True)

    def test_public_whitelist(self):
        notice = bulletin({"status": "verify", "role": "r1", "body": "private"})
        self.assertEqual(notice, {"activity": "公会远征", "stage": "复查游戏内显示中"})

    def test_three_distinct_counts(self):
        result = replay()
        self.assertEqual(result["discussion"], dict(posts=8, originals=3, shares=5))
        self.assertEqual(result["at15"], dict(contacts=5, tickets=4, open=4, on_time=3,
                                               overdue=1, waiting=1, reopens=0))
        self.assertEqual(result["checkpoints"][0]["silent"], ["r4"])

    def test_reopen_after_restart(self):
        result = replay()
        self.assertEqual([step["status"] for step in result["checkpoints"]],
                         ["reconcile", "verify", "review"])
        self.assertEqual(result["at25"]["open"], 1)
        self.assertEqual(result["at30"]["open"], 2)
        self.assertEqual(result["at30"]["tickets"], 4)
        self.assertEqual(result["at30"]["reopens"], 1)
        self.assertEqual(result["open_subjects"], ["G7", "P9"])


if __name__ == "__main__":
    unittest.main()
