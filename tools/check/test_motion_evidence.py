"""Tamper with real samples, including the second run and intermediate frames."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import evidence
import motion_evidence as motion
import receipt_evidence as receipt

ROOT = Path(__file__).resolve().parents[2]


class MotionEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_info, = [r for r in json.loads((ROOT / evidence.REGISTRY).read_bytes())
                         if r.get("kind") == "ci" and r["repository"] == evidence.DEMO]
        cls.before = json.loads((ROOT / evidence.ANDROID_REPORT).read_bytes())["finishedUtc"]
        cls.after = json.loads((ROOT / receipt.RAW).read_bytes())["finishedUtc"]
        cls.sample = json.loads((ROOT / motion.RAW).read_bytes())

    def test_control_and_recovery(self):
        rows = motion.verify(ROOT, self.run_info, self.after, self.before)
        for start in (0, 60):
            self.assertEqual(rows[start+12]["rawBlue"], 0)
            self.assertGreater(rows[start+12]["blue"], 0)
            self.assertFalse(rows[start+26]["ray"])
            self.assertGreater(rows[start+26]["hit"], 0)
            self.assertAlmostEqual(rows[start+59]["arm"], 4)

    def test_reject_real_spawn_overlap_despite_matching_endpoints(self):
        raw = (ROOT / motion.RAW.with_name("Unity-Motion-Rejected.json")).read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "287c37ded7040c01ff6ceac9e99b13c499e98ef6fdf31dad27b9c30c4ae9687a")
        data = json.loads(raw)
        for start, x in ((0, 0), (60, .62)):
            self.assertTrue(data["samples"][start]["side"])
            self.assertAlmostEqual(data["samples"][start]["x"], x)
            self.assertAlmostEqual(data["samples"][start+59]["x"], 1.18, places=5)
        with self.assertRaisesRegex(ValueError, "第 1 轮第 1 步"):
            motion.replay(data)

    def test_mutated_frames(self):
        for tick, key, value in (
            (2, "x", 10), (3, "cameraX", .1), (12, "rawRed", 200),
            (13, "rawBlue", 800), (14, "ray", False), (19, "red", 70),
            (21, "side", False), (22, "x", 2.5), (24, "arm", 4),
            (27, "ray", True), (28, "hit", -1), (29, "rawRed", 0),
            (30, "blue", 0), (31, "side", True), (32, "arm", 1.8),
            (33, "x", True), (61, "tick", 2), (85, "round", 1),
            (95, "hit", 1.9), (119, "cameraX", float("nan")), (120, "arm", 3.9)
        ):
            with self.subTest(tick=tick, field=key), self.assertRaises(ValueError):
                data = deepcopy(self.sample)
                data["samples"][tick-1][key] = value
                motion.replay(data)

    def test_bad_provenance_and_cleanup(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / motion.RAW).parent.mkdir(parents=True)
            for key, value in (("revision", "0"*40), ("graphics", "Null"), ("run", ""),
                               ("startedUtc", self.before), ("finishedUtc", self.after),
                               ("cleanups", 1), ("samples", self.sample["samples"][:60])):
                with self.subTest(key=key), self.assertRaises(ValueError):
                    raw = json.dumps(dict(self.sample, **{key: value})).encode()
                    (root / motion.RAW).write_bytes(raw)
                    motion.verify(root, dict(self.run_info, motion_sha256=sha256(raw).hexdigest()),
                                  self.after, self.before)

    def test_stale_publication_and_jobs(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for p in (motion.RAW, motion.GUIDE, motion.CHART):
                (root / p).parent.mkdir(parents=True, exist_ok=True)
                (root / p).write_bytes((ROOT / p).read_bytes())
            for p in (motion.GUIDE, motion.CHART, motion.RAW):
                (root / p).write_bytes(b"stale")
                with self.assertRaises(ValueError):
                    motion.verify(root, self.run_info, self.after, self.before)
                (root / p).write_bytes((ROOT / p).read_bytes())
        for key, value in (("jobs", [1]), ("step", receipt.STEP), ("stage", "editor-smoke")):
            run = deepcopy(self.run_info)
            run["topics"]["3.3.1"][key] = value
            with self.assertRaisesRegex(ValueError, "作业步骤"):
                motion.verify(ROOT, run, self.after, self.before)
