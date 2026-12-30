"""Reject stale approvals, partial rollouts, leaked metadata and mixed Unity runs."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import evidence
import boot_evidence as probe
import candidate_evidence

ROOT = Path(__file__).resolve().parents[2]


class BootEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, = [r for r in json.loads((ROOT / evidence.REGISTRY).read_bytes())
                     if r.get("kind") == "ci" and r["repository"] == evidence.DEMO]
        cls.after = json.loads((ROOT / candidate_evidence.RAW).read_bytes())["finishedUtc"]
        cls.before = json.loads((ROOT / evidence.ANDROID_REPORT).read_bytes())["finishedUtc"]
        cls.data = json.loads((ROOT / probe.RAW).read_bytes())

    def test_live_owner_survives_stale_result(self):
        rows = probe.verify(ROOT, self.info, self.after, self.before)
        self.assertEqual(rows[4]["responses"], rows[5]["responses"])
        self.assertEqual(rows[5]["responses"], "4.session,4.lobby")
        self.assertEqual(rows[6]["objects"], rows[8]["objects"])
        self.assertEqual(rows[8]["listeners"], 0)

    def test_wrong_owner_or_cleanup_order(self):
        for i, changes in (
            (0, dict(entered="config,session")), (1, dict(released="2.session,2.lobby,2.config")),
            (2, dict(completed=True)), (3, dict(listeners=1)), (4, dict(transfers=2)),
            (5, dict(responses="3.session,4.lobby")), (5, dict(staleRejected=0)),
            (6, dict(released="4.session,4.lobby")), (7, dict(ownersDestroyed=0)),
            (8, dict(cancellations=1)), (8, dict(objects=1)), (8, dict(unexpected="stuff"))
        ):
            data = deepcopy(self.data)
            data["samples"][i].update(changes)
            with self.subTest(index=i, fields=list(changes)), self.assertRaises(ValueError):
                probe.replay(data)

    def test_mixed_history(self):
        for field, value in dict(samples=self.data["samples"][:-1], graphics="Null",
                                 run="unknown", rawNote="private").items():
            with self.subTest(field=field), self.assertRaises(ValueError):
                probe.replay(dict(self.data, **{field: value}))

    def test_unrelated_job_or_revision(self):
        for key, value in dict(jobs=[1], stage="other", scope="other", step=candidate_evidence.STEP).items():
            info = deepcopy(self.info)
            info["topics"]["3.1.1"][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "作业步骤"):
                probe.verify(ROOT, info, self.after, self.before)
        for fields, start, end in [({"revision": "bad"}, self.after, self.before),
                                   ({"boot_sha256": ""}, self.after, self.before),
                                   ({}, self.before, self.before), ({}, self.after, self.after)]:
            with self.assertRaises(ValueError):
                probe.verify(ROOT, {**self.info, **fields}, start, end)

    def test_published_table_and_links(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for path in (probe.RAW, probe.GUIDE, probe.RAW.with_name("Unity-Demo.json")):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_bytes((ROOT / path).read_bytes())
            guide = (root / probe.GUIDE).read_text(encoding="utf-8")
            for token in ("| 5 · 销毁后返回 |", "ClientBootRecoveryPlayer.cs", str(self.info["run_id"]), self.info["revision"]):
                (root / probe.GUIDE).write_bytes(guide.replace(token, "stale").encode())
                with self.subTest(token=token), self.assertRaisesRegex(ValueError, "专题"):
                    probe.verify(root, self.info, self.after, self.before)
