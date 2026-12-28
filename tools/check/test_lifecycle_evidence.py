"""Reject contaminated checkpoints, broken ownership and misattributed traces."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import audio_evidence as audio
import evidence
import lifecycle_evidence as life

ROOT = Path(__file__).resolve().parents[2]


class LifecycleArchive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, = [r for r in json.loads((ROOT / evidence.REGISTRY).read_bytes())
                     if r.get("kind") == "ci" and r["repository"] == evidence.DEMO]
        cls.before = json.loads((ROOT / evidence.ANDROID_REPORT).read_bytes())["finishedUtc"]
        cls.after = json.loads((ROOT / audio.RAW).read_bytes())["finishedUtc"]
        cls.data = json.loads((ROOT / life.RAW).read_bytes())

    def test_restoration(self):
        visits = life.verify(ROOT, self.info, self.after, self.before)
        self.assertEqual([(v["key"], v["x"], v["hp"]) for v in visits if v["restored"]],
                         [("A", 1, 95), ("B", 4, 80)])

    def test_wrong_room_or_previous_round_even_with_consistent_damage(self):
        for n, x, hp in [(3, 2, 90), (4, 2, 90), (5, 4, 80), (6, 5, 75)]:
            data = deepcopy(self.data)
            data["visits"][n-1].update(restored=True, x=x, hp=hp, savedX=x+n, savedHp=hp-5*n)
            with self.subTest(n=n), self.assertRaisesRegex(ValueError, f"第 {n} 次"):
                life.replay(data)

    def test_incomplete_cleanup(self):
        for field, value in dict(actorEvents="AESDX"*6, listeners=1, pooled=1, hostActive=False,
                                 destroyed=False, created=2, visits=self.data["visits"][:-1]).items():
            with self.subTest(field=field), self.assertRaises(ValueError):
                life.replay({**self.data, field: value})

    def test_middle_visit_even_when_final_state_is_correct(self):
        for field, value in dict(key="B", round=1, ticket=2, events="LRUH", loaded=self.data["before"],
                                 after=self.data["before"]+1, rootGone=False, parked=False, sameInstance=False,
                                 idle=0, idleHits=1, hits=True, idleX=2, idleHp=90, idleBlocked=False,
                                 staleBlocked=False, savedX=0, savedHp=0).items():
            data = deepcopy(self.data)
            data["visits"][4][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                life.replay(data)

    def test_wrong_provenance(self):
        for field, value in dict(jobs=[1], step=audio.STEP, stage="editor-lifecycle", scope="other").items():
            info = deepcopy(self.info)
            info["topics"]["4.1.3"][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "登记"):
                life.verify(ROOT, info, self.after, self.before)
        for info, after, before in [({"revision": "a"*40}, self.after, self.before),
                                    ({"lifecycle_sha256": ""}, self.after, self.before),
                                    ({}, self.before, self.before), ({}, self.after, self.after)]:
            with self.assertRaises(ValueError):
                life.verify(ROOT, {**self.info, **info}, after, before)

    def test_stale_guide(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for path in (life.RAW, life.GUIDE):
                (root/path).parent.mkdir(parents=True, exist_ok=True)
                (root/path).write_bytes((ROOT/path).read_bytes())
            guide = (root / life.GUIDE).read_text(encoding="utf-8")
            for token in ["(1, 95)", self.info["revision"], "LifecycleActor.cs", str(self.info["run_id"])]:
                (root / life.GUIDE).write_bytes(guide.replace(token, "stale").encode())
                with self.subTest(token=token), self.assertRaisesRegex(ValueError, "专题"):
                    life.verify(root, self.info, self.after, self.before)
