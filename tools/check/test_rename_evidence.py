"""Negative controls for rename conflicts, GUID bindings and Editor restarts."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import evidence
import rename_evidence as probe
import scope_evidence

ROOT = Path(__file__).resolve().parents[2]


class RenameEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, = [r for r in json.loads((ROOT / evidence.REGISTRY).read_bytes())
                     if r.get("kind") == "ci" and r["repository"] == evidence.DEMO]
        cls.after = json.loads((ROOT / scope_evidence.RAW).read_bytes())["finishedUtc"]
        cls.before = json.loads((ROOT / evidence.ANDROID_REPORT).read_bytes())["finishedUtc"]
        cls.data = json.loads((ROOT / probe.RAW).read_bytes())

    def test_full_editor_trace(self):
        rows = probe.verify(ROOT, self.info, self.after, self.before)
        self.assertEqual([0, 0, 0, 3, 6, 6, 10, 10], [r["moves"] for r in rows])
        self.assertEqual("B.mat", rows[-1]["first"])

    def test_slot_order_conflict_and_restart(self):
        for i in range(8):
            for key, value in dict(first="unknown", second="A", slot0=self.data["right"],
                                   slot1=self.data["left"], occupied=self.data["folderGuid"],
                                   stage="unknown", moves=False).items():
                data = deepcopy(self.data)
                data["samples"][i][key] = value
                with self.subTest(i=i, key=key), self.assertRaises(ValueError):
                    probe.replay(data)

    def test_wrong_move_or_skipped_compensation(self):
        for i in range(10):
            data = deepcopy(self.data)
            data["steps"][i] = "A>Held"
            with self.subTest(i=i), self.assertRaises(ValueError):
                probe.replay(data)

    def test_missing_or_invalid_recovery(self):
        for key, value in dict(cleaned=1, steps=self.data["steps"][:-1], samples=self.data["samples"][:7],
                               prefabGuid=self.data["run"], folderGuid="0"*32).items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                probe.replay({**self.data, key: value})

    def test_unrelated_job_or_revision(self):
        for key, value in dict(jobs=[1], stage="other", scope="other", step=scope_evidence.STEP).items():
            info = deepcopy(self.info)
            info["topics"]["4.2.1"][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "作业步骤"):
                probe.verify(ROOT, info, self.after, self.before)
        for fields, start, end in [({"revision": "bad"}, self.after, self.before),
                                   ({"rename_sha256": ""}, self.after, self.before),
                                   ({}, self.before, self.before), ({}, self.after, self.after)]:
            with self.assertRaises(ValueError):
                probe.verify(ROOT, {**self.info, **fields}, start, end)

    def test_published_table_and_links(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for path in (probe.RAW, probe.GUIDE):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_bytes((ROOT / path).read_bytes())
            guide = (root / probe.GUIDE).read_text(encoding="utf-8")
            for token in ("| 再开 |", "RenameProbe.cs", str(self.info["run_id"]), self.info["revision"]):
                (root / probe.GUIDE).write_bytes(guide.replace(token, "stale").encode())
                with self.subTest(token=token), self.assertRaisesRegex(ValueError, "专题"):
                    probe.verify(root, self.info, self.after, self.before)
