"""Mutate intermediate observations without changing either final position."""
from copy import deepcopy
from hashlib import sha256
import math
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import evidence
import motion_evidence as motion
import pursuit_evidence as pursuit

ROOT = Path(__file__).resolve().parents[2]


class PursuitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_info, = [r for r in json.loads((ROOT / evidence.REGISTRY).read_bytes())
                         if r.get("kind") == "ci" and r["repository"] == evidence.DEMO]
        cls.before = json.loads((ROOT / evidence.ANDROID_REPORT).read_bytes())["finishedUtc"]
        cls.after = json.loads((ROOT / motion.RAW).read_bytes())["finishedUtc"]
        cls.data = json.loads((ROOT / pursuit.RAW).read_bytes())

    def test_two_directions(self):
        trials = pursuit.verify(ROOT, self.run_info, self.after, self.before)
        self.assertEqual([t["back"]["goalX"] for t in trials], [-6, 6])

    def test_intermediate_failures(self):
        for phase, key, value in [("detour", "length", 10), ("around", "blocked", False),
                                  ("lost", "active", True), ("idle", "target", 1),
                                  ("idle", "stopped", False), ("idle", "x", -4.1),
                                  ("reacquired", "goalX", -6), ("return", "blocked", True),
                                  ("return", "bound", False), ("approach", "x", float("nan"))]:
            with self.subTest(phase=phase, key=key), self.assertRaises(ValueError):
                data = deepcopy(self.data)
                row = next(r for r in data["samples"] if r["round"] == 2 and r["phase"] == phase)
                row[key] = value
                pursuit.replay(data)

    def test_reject_local_coasting_despite_arrival(self):
        raw = (ROOT / pursuit.RAW.with_name("Unity-Pursuit-Rejected.json")).read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "563b97ed13724f930d68897f3553f732ebc0ea7b1f4d616d03e3d582a366e67c")
        data = json.loads(raw)
        for number in (1, 2):
            rows = [r for r in data["samples"] if r["round"] == number]
            lost, idle = [next(r for r in rows if r["phase"] == p) for p in ("lost", "reacquired")]
            self.assertFalse(lost["active"])
            self.assertFalse(lost["stopped"])
            self.assertAlmostEqual(math.hypot(lost["x"]-idle["x"], lost["z"]-idle["z"]), .3, places=3)
            self.assertEqual(rows[-1]["phase"], "arrived")
        with self.assertRaises(ValueError):
            pursuit.replay(data)

    def test_archive_instructions_point_at_current_artifact(self):
        guide = (ROOT / "docs/工程专题/Unity客户端与服务端结算联调.md").read_text(encoding="utf-8-sig")
        artifact = self.run_info["artifact"]["id"]
        self.assertIn(f"repos/{evidence.DEMO}/actions/artifacts/{artifact}/zip", guide)

    def test_wrong_job_and_missing_cleanup(self):
        for key, value in [("jobs", [1]), ("step", "skip"), ("stage", "motion-actor")]:
            info = deepcopy(self.run_info)
            info["topics"]["3.3.4"][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "作业"):
                pursuit.verify(ROOT, info, self.after, self.before)
        with self.assertRaisesRegex(ValueError, "时间"):
            pursuit.verify(ROOT, self.run_info, self.before, self.before)
        with self.assertRaisesRegex(ValueError, "清场"):
            pursuit.replay(dict(self.data, cleanups=1))

    def test_stale_graph_or_table(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for path in (pursuit.RAW, pursuit.GUIDE, pursuit.CHART):
                (root/path).parent.mkdir(parents=True, exist_ok=True)
                (root/path).write_bytes((ROOT/path).read_bytes())
            for path in (pursuit.RAW, pursuit.GUIDE, pursuit.CHART):
                original = (root/path).read_bytes()
                (root/path).write_bytes(b"stale")
                with self.subTest(path=path), self.assertRaises(ValueError):
                    pursuit.verify(root, self.run_info, self.after, self.before)
                (root/path).write_bytes(original)
