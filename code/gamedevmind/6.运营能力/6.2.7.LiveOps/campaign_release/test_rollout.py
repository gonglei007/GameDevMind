from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, redirect_stdout
import io
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from rollout import claim, connect, pilot, publish, record, report, route, run, visible


class CampaignTests(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.path = Path(root.name) / "weekend.db"
        self.db = connect(self.path)
        self.addCleanup(self.db.close)

    def test_reject_wrong_allocation(self):
        publish(self.db, 0, "baseline", 0)
        for percent in (0, 11, 100, 10.0, True):
            with self.assertRaises(ValueError):
                publish(self.db, 1, "pilot", 5, percent)
        self.assertEqual(route(self.db, "R00", 5), (1, "v1"))

    def test_only_approved_path(self):
        pilot(self.db)
        with self.assertRaises(ValueError):
            publish(self.db, 2, "restored", 10)
        with self.assertRaises(ValueError):
            publish(self.db, 2, "paused", 5)
        self.assertEqual(route(self.db, "R09", 10), (2, "v2"))

    def test_stale_operator(self):
        pilot(self.db)
        publish(self.db, 2, "paused", 11)
        with self.assertRaisesRegex(ValueError, "stale"):
            publish(self.db, 2, "paused", 12)
        self.assertEqual(route(self.db, "R09", 13), (3, "closed"))

    def test_stable_assignment_and_window(self):
        pilot(self.db)
        self.assertEqual(route(self.db, "R09", 4), (1, "v1"))
        self.assertEqual(route(self.db, "R09", 5), (2, "v2"))
        self.assertEqual(route(self.db, "R10", 5), (2, "v1"))
        self.assertEqual(route(self.db, "R20", 5), (2, "v1"))
        self.assertEqual(claim(self.db, "R99", 2, 59), ("granted", 10))
        self.assertEqual(claim(self.db, "R98", 2, 60), ("closed", 0))
        self.assertEqual(claim(self.db, "R99", 2, 60), ("receipt", 10))

    def test_unknown_role(self):
        pilot(self.db)
        self.assertEqual(claim(self.db, "R100", 2, 10), ("closed", 0))

    def test_baseline_grant_survives_pilot(self):
        publish(self.db, 0, "baseline", 0)
        claim(self.db, "R00", 1, 1)
        publish(self.db, 1, "pilot", 5, 10)
        self.assertEqual(claim(self.db, "R00", 2, 7), ("receipt", 10))
        self.assertEqual(report(self.db, 4), [])
        self.assertEqual(report(self.db, 10)[1], ("v2", 9, 0, 0, 0))

    def test_stop_blocks_new_grants_but_allows_receipts(self):
        pilot(self.db)
        publish(self.db, 2, "paused", 11)
        self.assertEqual(claim(self.db, "R00", 2, 11), ("receipt", 10))
        for role in ("R06", "R18", "R50"):
            self.assertEqual(claim(self.db, role, 3, 11), ("closed", 0))
        self.assertNotEqual(claim(self.db, "R06", 2, 10)[0], "granted")

    def test_reopen_and_force_refresh(self):
        pilot(self.db)
        publish(self.db, 2, "paused", 11)
        publish(self.db, 3, "restored", 14)
        with closing(connect(self.path)) as db:
            self.assertEqual(route(db, "R06", 14), (4, "v1"))
            for rev in (1, 2, 3):
                self.assertEqual(claim(db, "R06", rev, 15), ("refresh", 0))
            self.assertEqual(claim(db, "R06", 4, 16), ("granted", 10))
            self.assertEqual(claim(db, "R06", 4, 17), ("receipt", 10))
            self.assertEqual(claim(db, "R00", 4, 17), ("receipt", 10))
            self.assertEqual(report(db, 20)[1][3], 5)

    def test_failed_pause_does_not_publish(self):
        pilot(self.db)
        self.db.execute("""CREATE TRIGGER fail BEFORE INSERT ON releases
                          BEGIN SELECT RAISE(ABORT,'injected'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "injected"):
            publish(self.db, 2, "paused", 11)
        self.assertEqual(route(self.db, "R06", 12), (2, "v2"))

    def race(self, operation):
        gate = Barrier(2, timeout=8)

        def worker(_):
            with closing(connect(self.path)) as db:
                gate.wait()
                return operation(db)

        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(worker, range(2)))

    def test_concurrent_first_claim(self):
        pilot(self.db)
        self.assertCountEqual(self.race(lambda db: claim(db, "R06", 2, 10)),
                              [("granted", 10), ("receipt", 10)])

    def test_concurrent_publish(self):
        pilot(self.db)

        def pause(db):
            try:
                return publish(db, 2, "paused", 11)
            except ValueError as error:
                return str(error)

        self.assertCountEqual(self.race(pause), [3, "stale revision"])

    def test_late_event_and_repeat(self):
        pilot(self.db)
        before = report(self.db, 10)
        publish(self.db, 2, "paused", 11)
        record(self.db, "late", "R05", 2, 6, 19)
        record(self.db, "late", "R05", 2, 6, 21)
        record(self.db, "other", "R05", 2, 7, 20)
        self.assertEqual(report(self.db, 10), before)
        self.assertEqual(report(self.db, 19)[1], ("v2", 10, 6, 5, 5))
        self.assertEqual(report(self.db, 21)[1], ("v2", 10, 6, 5, 5))

    def test_conflicting_or_stale_exposure(self):
        pilot(self.db)
        for event, rev, happened, arrived in (("R00", 2, 6, 9), ("x", 1, 6, 9), ("y", 2, 7, 6)):
            with self.assertRaises(ValueError):
                record(self.db, event, "R01", rev, happened, arrived)

    def test_grant_without_telemetry(self):
        pilot(self.db)
        claim(self.db, "R09", 2, 10)
        self.assertEqual(report(self.db, 10)[1], ("v2", 10, 5, 6, 5))

    def test_as_of_and_outside_control(self):
        pilot(self.db)
        claim(self.db, "R20", 2, 9)
        self.assertEqual(report(self.db, 7)[0], ("v1", 10, 10, 0, 0))
        self.assertEqual(report(self.db, 10)[0], ("v1", 10, 10, 8, 8))

    def test_build_matrix(self):
        pilot(self.db)
        self.assertTrue(visible("v1", 7))
        self.assertTrue(visible("v2", 8))
        self.assertFalse(visible(route(self.db, "R06", 6)[1], 7))
        publish(self.db, 2, "paused", 11)
        publish(self.db, 3, "restored", 14)
        self.assertTrue(visible(route(self.db, "R06", 15)[1], 7))

    def test_walkthrough(self):
        output = io.StringIO()
        with redirect_stdout(output):
            run()
        self.assertEqual(output.getvalue().splitlines(), [
            "t10 [('v1', 10, 10, 8, 8), ('v2', 10, 5, 5, 5)]",
            "build7 True False",
            "paused ('receipt', 10) ('closed', 0)",
            "restored (4, 'v1') ('refresh', 0)",
            "retry ('granted', 10) ('receipt', 10)",
            "t20 [('v1', 10, 10, 8, 8), ('v2', 10, 6, 5, 5)]",
            "total (14, 140)"])
