"""Negative controls for content dependencies and delivery acceptance."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import evidence
import delivery_evidence as probe
import rename_evidence

ROOT = Path(__file__).resolve().parents[2]


class DeliveryEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, = [r for r in json.loads((ROOT / evidence.REGISTRY).read_bytes())
                     if r.get("kind") == "ci" and r["repository"] == evidence.DEMO]
        cls.after = json.loads((ROOT / rename_evidence.RAW).read_bytes())["finishedUtc"]
        cls.before = json.loads((ROOT / evidence.ANDROID_REPORT).read_bytes())["finishedUtc"]
        cls.data = json.loads((ROOT / probe.RAW).read_bytes())

    def test_two_processes(self):
        rows = probe.verify(ROOT, self.info, self.after, self.before)
        self.assertEqual(["ABC", "", "A", "AB", "AB", "", "B", "B", ""], [r["changed"] for r in rows])

    def test_no_false_acceptance(self):
        for i in range(9):
            for key, value in dict(stage="other", verdict="other", missing="other", changed="other",
                                   pixel="", paths=["A.mat"]*3, slots=["0"]*3, live="",
                                   fingerprints=["a"*64]*3, versions=[-1]*9).items():
                data = deepcopy(self.data)
                data["samples"][i][key] = value
                with self.subTest(i=i, key=key), self.assertRaises(ValueError):
                    probe.replay(data)

    def test_wrong_version_or_importer(self):
        for key in ("name", "guid", "meta", "source"):
            data = deepcopy(self.data)
            row = data["samples"][4]
            stamp = data["stamps"][row["versions"][6]]
            stamp[key] = "1"*len(stamp[key])
            with self.subTest(key=key), self.assertRaises(ValueError):
                probe.replay(data)

    def test_rejected_candidate_must_not_publish(self):
        for i in (5, 6):
            data = deepcopy(self.data)
            data["samples"][i]["live"] = data["samples"][-1]["live"]
            with self.assertRaisesRegex(ValueError, "已验收清单"):
                probe.replay(data)

    def test_missing_or_invalid_trace(self):
        for key, value in dict(cleaned=1, samples=self.data["samples"][:-1], folderGuid=self.data["run"],
                               stamps=self.data["stamps"] + [{}]).items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                probe.replay({**self.data, key: value})

    def test_unrelated_job_or_revision(self):
        for key, value in dict(jobs=[1], stage="other", scope="other", step=rename_evidence.STEP).items():
            info = deepcopy(self.info)
            info["topics"]["4.1.1"][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "作业步骤"):
                probe.verify(ROOT, info, self.after, self.before)
        for fields, start, end in [({"revision": "bad"}, self.after, self.before),
                                   ({"delivery_sha256": ""}, self.after, self.before),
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
            for token in ("| 重开 |", "DeliveryProbe.cs", str(self.info["run_id"]), self.info["revision"]):
                (root / probe.GUIDE).write_bytes(guide.replace(token, "stale").encode())
                with self.subTest(token=token), self.assertRaisesRegex(ValueError, "专题"):
                    probe.verify(root, self.info, self.after, self.before)
