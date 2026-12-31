from contextlib import closing
from dataclasses import replace
from itertools import combinations, product
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from inventory_gate import (
    MATRIX, PAIRWISE, SMOOTH, SPIKE, assess, check, fixture, ledger, metrics, migrate, replay,
)


class MigrationTests(unittest.TestCase):
    def test_boundaries_and_second_login(self):
        for old, expected in [(0, (0, 0)), (79, (79, 0)), (80, (80, 0)),
                              (81, (80, 1)), (100, (80, 20))]:
            with self.subTest(old=old), closing(sqlite3.connect(":memory:")) as db:
                fixture(db, old)
                for _ in range(2):
                    migrate(db)
                    self.assertEqual(ledger(db), expected)
                    rows = db.execute("SELECT COUNT(*) FROM pending").fetchone()[0]
                    self.assertEqual(rows, int(old > 80))

    def test_invalid_prior_data(self):
        for qty in (-1, 101, True, 1.2):
            with self.subTest(qty=qty), closing(sqlite3.connect(":memory:")) as db:
                with self.assertRaises(ValueError):
                    fixture(db, qty)

    def test_interrupt_reopen_and_retry(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "bag.db"
            with closing(sqlite3.connect(path)) as db:
                fixture(db, 81)
                with self.assertRaisesRegex(RuntimeError, "interrupted"):
                    migrate(db, interrupt=True)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(ledger(db), (81, 0))
                migrate(db)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(ledger(db), (80, 1))


class MatrixTests(unittest.TestCase):
    def test_pairwise_is_complete_but_misses_failure(self):
        self.assertEqual(len(MATRIX), 8)
        self.assertEqual(len(PAIRWISE), 4)
        for i, j in combinations(range(3), 2):
            self.assertEqual({(s[i], s[j]) for s in PAIRWISE}, set(product("01", repeat=2)))
        rows = replay("rc1", stale_cache=True)
        subset = [r for r in rows if r.path in PAIRWISE]
        self.assertEqual(len(subset), 4)
        self.assertTrue(all(not check(r) for r in subset))
        self.assertIn("missing:111", assess("rc1", subset, []))
        self.assertEqual(assess("rc1", rows, ["UI-17"]), ["display:111", "blockers"])

    def test_bad_ledger_even_when_display_matches(self):
        row = replay("test")[0]
        for pair in ((80, 0), (80, 2), (79, 2)):
            with self.subTest(pair=pair):
                self.assertEqual(check(replace(row, balance=pair, visible=pair)), ["ledger"])

    def test_single_spike(self):
        self.assertEqual(metrics(SPIKE), (14.5, 14, 64))
        self.assertEqual(assess("rc2", replay("rc2", spike=True), []), ["frame:111"])

    def test_thresholds_and_rank(self):
        row = replay("test")[0]
        self.assertEqual(check(replace(row, frames=(1000 / 60,) * 99 + (50,))), [])
        self.assertEqual(check(replace(row, frames=(17,) * 2 + SMOOTH[:98])), ["frame"])

    def test_bad_samples(self):
        row = replay("test")[0]
        invalid = (0, -1, True, "14", float("nan"), float("inf"))
        windows = [(), SMOOTH[:-1], SMOOTH + (10,)]
        windows.extend(SMOOTH[:-1] + (x,) for x in invalid)
        for frames in windows:
            self.assertEqual(check(replace(row, frames=frames)), ["window"])

    def test_different_build_cannot_fill_gap(self):
        rows = replay("rc3")
        rows[-1] = replay("rc2")[-1]
        self.assertEqual(assess("rc3", rows, []), ["wrong-build:111", "missing:111"])

    def test_duplicate_cannot_hide_missing_path(self):
        rows = replay("rc3")
        rows[-1] = rows[0]
        self.assertEqual(assess("rc3", rows, []), ["unexpected:000", "missing:111"])

    def test_extra_results(self):
        rows = replay("rc3")
        self.assertEqual(assess("rc3", rows + [replace(rows[0], path="xyz")], []),
                         ["unexpected:xyz"])

    def test_missing_build(self):
        with self.assertRaises(ValueError):
            assess("", [], [])

    def test_review_requires_explicit_blocker_list(self):
        rows = replay("rc3")
        for blockers in (None, "", ["UI-17"]):
            self.assertEqual(assess("rc3", rows, blockers), ["blockers"])
        self.assertEqual(assess("rc3", rows, []), [])


if __name__ == "__main__":
    unittest.main()
