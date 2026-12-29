"""Reject stale approvals, partial rollouts, leaked metadata and mixed Unity runs."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import evidence
import candidate_evidence as probe
import delivery_evidence

ROOT = Path(__file__).resolve().parents[2]


class CandidateEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, = [r for r in json.loads((ROOT / evidence.REGISTRY).read_bytes())
                     if r.get("kind") == "ci" and r["repository"] == evidence.DEMO]
        cls.after = json.loads((ROOT / delivery_evidence.RAW).read_bytes())["finishedUtc"]
        cls.before = json.loads((ROOT / evidence.ANDROID_REPORT).read_bytes())["finishedUtc"]
        cls.data = json.loads((ROOT / probe.RAW).read_bytes())

    def test_two_distinct_boundaries(self):
        rows = probe.verify(ROOT, self.info, self.after, self.before)
        self.assertEqual(rows[1]["live"], rows[7]["live"])
        self.assertNotEqual(rows[1]["imported"], rows[7]["imported"])
        self.assertEqual(rows[7]["imported"], rows[9]["imported"])
        self.assertEqual([0, 1, 0, 0, 0, 0, 0, 2, 1, 1], [len(r["entries"]) for r in rows])

    def test_simulated_bypass(self):
        for i, changes in (
            (0, dict(imported=probe.PNG["a"])), (1, dict(live="")), (2, dict(reviewContent=probe.PNG["b"])),
            (3, dict(reviewOrigin=probe.ORIGIN["b"])), (4, dict(origin=probe.ORIGIN["a"])),
            (5, dict(reviewer=True)), (6, dict(state="approved")), (7, dict(result="published")),
            (7, dict(live=self.data["samples"][8]["live"])), (8, dict(entries=self.data["samples"][7]["entries"])),
            (9, dict(pixels=probe.RGBA["a"])), (9, dict(guid="f"*32)), (9, dict(reviewerName="private"))
        ):
            data = deepcopy(self.data)
            data["samples"][i].update(changes)
            with self.subTest(stage=i, fields=list(changes)), self.assertRaises(ValueError):
                probe.replay(data)

    def test_mixed_history(self):
        for field, value in dict(samples=self.data["samples"][:-1], cleaned=1,
                                 folderGuid=self.data["run"], rawNote="private").items():
            with self.subTest(field=field), self.assertRaises(ValueError):
                probe.replay(dict(self.data, **{field: value}))

    def test_unrelated_job_or_revision(self):
        for key, value in dict(jobs=[1], stage="other", scope="other", step=delivery_evidence.STEP).items():
            info = deepcopy(self.info)
            info["topics"]["4.1.2"][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "作业步骤"):
                probe.verify(ROOT, info, self.after, self.before)
        for fields, start, end in [({"revision": "bad"}, self.after, self.before),
                                   ({"candidate_sha256": ""}, self.after, self.before),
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
            for token in ("| 重开工程 |", "CandidateArtReviewProbe.cs", str(self.info["run_id"]), self.info["revision"]):
                (root / probe.GUIDE).write_bytes(guide.replace(token, "stale").encode())
                with self.subTest(token=token), self.assertRaisesRegex(ValueError, "专题"):
                    probe.verify(root, self.info, self.after, self.before)
