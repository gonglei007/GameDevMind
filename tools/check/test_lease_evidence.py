"""Mutate individual observations from the archived Windows Player lease run."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import evidence
import lease_evidence as leases
import lifecycle_evidence as life

ROOT = Path(__file__).resolve().parents[2]


class LeaseArchive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, = [r for r in json.loads((ROOT / evidence.REGISTRY).read_bytes())
                     if r.get("kind") == "ci" and r["repository"] == evidence.DEMO]
        cls.after = json.loads((ROOT / life.RAW).read_bytes())["finishedUtc"]
        cls.before = json.loads((ROOT / evidence.ANDROID_REPORT).read_bytes())["finishedUtc"]
        cls.data = json.loads((ROOT / leases.RAW).read_bytes())

    def test_player(self):
        rows = leases.verify(ROOT, self.info, self.after, self.before)
        self.assertEqual(["map", "quest"], [row["first"] for row in rows])
        self.assertEqual(4, sum(row["reads"] for row in rows))

    def reject(self, **errors):
        for key, value in errors.items():
            data = deepcopy(self.data)
            data["trials"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                leases.replay(data)

    def test_cancellation_does_not_hide_late_delivery(self):
        self.reject(order="RCXLN", pending=False, cancelled=1, oldDone=1, obsolete=1, done=0,
                    map=True, quest=2, reads=3, current=False, oldGone=False)

    def test_premature_eviction_and_leaks(self):
        self.reject(shared=False, holds=3, remaining=0, survivor=False, finalHolds=False, entries=1,
                    copyGone=False, originalAlive=False, unloaded=False)

    def test_both_orders_required(self):
        self.reject(first="quest")
        with self.assertRaises(ValueError):
            leases.replay({"trials": self.data["trials"][:1]})

    def test_provenance(self):
        for field, value in dict(jobs=[1], step=life.STEP, stage="lifecycle-rooms", scope="other").items():
            info = deepcopy(self.info)
            info["topics"]["4.1.4"][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "作业"):
                leases.verify(ROOT, info, self.after, self.before)
        for info, after, before in [({"revision": "a"*40}, self.after, self.before),
                                    ({"leases_sha256": ""}, self.after, self.before),
                                    ({}, self.before, self.before), ({}, self.after, self.after)]:
            with self.assertRaises(ValueError):
                leases.verify(ROOT, {**self.info, **info}, after, before)

    def test_stale_publication(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for path in (leases.RAW, leases.GUIDE):
                (root/path).parent.mkdir(parents=True, exist_ok=True)
                (root/path).write_bytes((ROOT/path).read_bytes())
            guide = (root / leases.GUIDE).read_text(encoding="utf-8")
            for token in ["2 → 1 → 0", self.info["revision"], "LeasePlayer.cs", str(self.info["run_id"])]:
                (root / leases.GUIDE).write_bytes(guide.replace(token, "stale").encode())
                with self.subTest(token=token), self.assertRaisesRegex(ValueError, "专题"):
                    leases.verify(root, self.info, self.after, self.before)
