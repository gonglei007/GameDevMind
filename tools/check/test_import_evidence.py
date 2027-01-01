"""Negative controls for imported assets, post-write recovery and Editor restart."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import evidence
import import_evidence as probe
import middleware_evidence

ROOT = Path(__file__).resolve().parents[2]


class ImportEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, = [r for r in json.loads((ROOT / evidence.REGISTRY).read_bytes())
                     if r.get("kind") == "ci" and r["repository"] == evidence.DEMO]
        cls.after = json.loads((ROOT / middleware_evidence.RAW).read_bytes())["finishedUtc"]
        cls.before = json.loads((ROOT / evidence.ANDROID_REPORT).read_bytes())["finishedUtc"]
        cls.data = json.loads((ROOT / probe.RAW).read_bytes())

    def test_full_editor_trace(self):
        rows = probe.verify(ROOT, self.info, self.after, self.before)
        self.assertEqual([0, 1, 3, 4], [i for i, row in enumerate(rows) if row["sha256"] == rows[0]["sha256"]])

    def test_reject_unchanged_or_stale_content(self):
        for i in range(6):
            other = self.data["samples"][0 if i in (2, 5) else 2]
            for key, value in dict(sha256=other["sha256"], pixel=other["pixel"], linked=1, width=8, height=8,
                                   guid=self.data["folderGuid"], stage="unknown").items():
                data = deepcopy(self.data)
                data["samples"][i][key] = value
                with self.subTest(i=i, key=key), self.assertRaises(ValueError):
                    probe.replay(data)

    def test_missing_or_invalid_recovery(self):
        for key, value in dict(restores=True, writes=1, cleaned=False, rejectedWidth=4, rejectedHeight=8,
                               samples=self.data["samples"][:4], folderGuid=self.data["run"]).items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                probe.replay({**self.data, key: value})

    def test_unrelated_job_or_revision(self):
        for key, value in dict(jobs=[1], stage="other", scope="other", step=middleware_evidence.STEP).items():
            info = deepcopy(self.info)
            info["topics"]["4.2.2"][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "作业步骤"):
                probe.verify(ROOT, info, self.after, self.before)
        for fields, start, end in [({"revision": "bad"}, self.after, self.before),
                                   ({"import_sha256": ""}, self.after, self.before),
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
            for token in ("| 重开后 |", "ImportRecovery.cs", str(self.info["run_id"]), self.info["revision"]):
                (root / probe.GUIDE).write_bytes(guide.replace(token, "stale").encode())
                with self.subTest(token=token), self.assertRaisesRegex(ValueError, "专题"):
                    probe.verify(root, self.info, self.after, self.before)
