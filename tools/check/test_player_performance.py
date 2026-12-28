"""Regression checks against the redacted, archived Windows Player data."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile
import xml.etree.ElementTree as ET

from evidence import ANDROID_REPORT, DEMO, REGISTRY
import player_performance as perf


ROOT = Path(__file__).resolve().parents[2]


class PlayerPerformanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_info, = [entry for entry in json.loads((ROOT / REGISTRY).read_text(encoding="utf-8-sig"))
                         if entry.get("kind") == "ci" and entry["repository"] == DEMO]
        cls.raw = (ROOT / perf.RAW).read_bytes().replace(b"\r\n", b"\n")
        cls.data = perf.read_samples(cls.raw, cls.run_info)
        cls.start = json.loads((ROOT / ANDROID_REPORT.with_name("Unity-Demo.json")).read_bytes())["stages"][-1]["finishedUtc"]
        cls.end = json.loads((ROOT / ANDROID_REPORT).read_bytes())["finishedUtc"]

    def test_recompute(self):
        data = perf.verify(ROOT, self.run_info, self.start, self.end)
        rows = perf.summarize(data)
        self.assertEqual(8, len(rows))
        self.assertEqual(32, len(data["blocks"]))
        values = sorted(x for b in data["blocks"] if b["scenario"] == "ui" and b["variant"] == "A"
                        for x in b["cpuMs"])
        self.assertEqual(400, len(values))
        self.assertEqual(sum(values[199:201]) / 2, rows["ui", "A"]["p50"])
        self.assertEqual(values[379], rows["ui", "A"]["p95"])
        svg = ET.fromstring(perf.chart(data))
        self.assertEqual(17, len(svg.findall(".//{http://www.w3.org/2000/svg}rect")))

    def test_room_measurements(self):
        rows = self.data["transitions"]
        self.assertEqual(8, len(rows))
        self.assertEqual(800, sum(len(r["renderMs"]) for r in rows))
        self.assertEqual([1, 8, 8, 1] * 2, [len(r["sliceMs"]) for r in rows])
        a = sorted(max(r["sliceMs"]) for r in rows if r["variant"] == "A")
        b = sorted(max(r["sliceMs"]) for r in rows if r["variant"] == "B")
        self.assertIn(f"| 最长创建片段 ms | {(a[1]+a[2])/2:.4f} | {(b[1]+b[2])/2:.4f} |",
                      perf.transition_table(self.data))

    def test_room_changed_even_with_valid_hash(self):
        for i, key, value in [(0, "round", 1), (1, "variant", "A"), (1, "sliceMs", [1]),
                              (2, "objects", 500), (0, "readyMs", 0.00001), (4, "unloadMs", -1),
                              (1, "uploadBytes", 1), (0, "retainedBytes", 0), (0, "textureAfterExit", 0), (1, "retainedBytes", 1), (0, "textureBytes", 0),
                              (3, "liveAfterCleanup", True), (7, "liveAfterCleanup", 1),
                              (0, "quads", 128), (1, "pixels", "f" * 32), (0, "litPixels", 0),
                              (5, "draws", [10000] * 100), (1, "renderMs", [float("inf")] * 100),
                              (1, "renderMs", [1] * 99), (None, "transitions", self.data["transitions"][:-1])]:
            data = deepcopy(self.data)
            row = data if i is None else data["transitions"][i]
            row[key] = value
            raw = json.dumps(data).encode()
            with self.subTest(i=i, key=key), self.assertRaisesRegex(ValueError, "场景实测"):
                perf.read_samples(raw, {**self.run_info, "performance_sha256": sha256(raw).hexdigest()})

    def test_changed_data_even_with_updated_digest(self):
        with self.assertRaisesRegex(ValueError, "摘要"):
            perf.read_samples(self.raw + b" ", self.run_info)
        for index, key, value in [
            (None, "revision", "0" * 40), (None, "driver", "Null"), (None, "frameProbe", 0),
            (None, "warmup", 0), (None, "blocks", self.data["blocks"][1:]),
            (0, "liveAfterUnload", 1), (0, "created", 0), (0, "round", 1), (0, "work", 12799),
            (0, "allocated", [1.5] * 100), (0, "frameGc", [-1] * 100), (0, "cpuMs", [1] * 99),
            (0, "intervalMs", [0] * 100), (0, "prepareMs", float("inf")), (9, "dirty", 0),
            (16, "loads", 0), (17, "loadReadyMs", 0), (24, "litPixels", 0),
            (25, "pixels", "0" * 32), (24, "draws", [0] * 100), (25, "draws", [384] * 100),
        ]:
            with self.subTest(index=index, key=key), self.assertRaises(ValueError):
                changed = deepcopy(self.data)
                target = changed if index is None else changed["blocks"][index]
                target[key] = value
                raw = json.dumps(changed).encode()
                perf.read_samples(raw, {**self.run_info, "performance_sha256": sha256(raw).hexdigest()})

    def test_same_attempt_and_time_window(self):
        for key, value in [("jobs", [1]), ("step", "skipped"), ("stage", "performance-ui")]:
            info = deepcopy(self.run_info)
            info["topics"]["3.1.3"][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "作业或阶段"):
                perf.verify(ROOT, info, self.start, self.end)
        with self.assertRaisesRegex(ValueError, "时间"):
            perf.verify(ROOT, self.run_info, self.end, self.end)

    def test_zip_provenance(self):
        audio = (ROOT / perf.audio.RAW).read_bytes()
        rooms = (ROOT / perf.life.RAW).read_bytes()
        with tempfile.TemporaryDirectory() as folder:
            archive = Path(folder) / "ci.zip"
            for variant in ("valid", "performance", "audio", "lifecycle", "missing", "duplicate", "absent", "twice"):
                with ZipFile(archive, "w") as package:
                    package.writestr("results.json", (ROOT / ANDROID_REPORT.with_name("Unity-Demo.json")).read_bytes())
                    package.writestr("android.json", (ROOT / ANDROID_REPORT).read_bytes())
                    package.writestr("pursuit.json", (ROOT / perf.pursuit.RAW).read_bytes())
                    package.writestr("motion.json", (ROOT / perf.motion.RAW).read_bytes())
                    package.writestr("settlement.json", (ROOT / perf.receipt.RAW).read_bytes())
                    package.writestr("performance.json", self.raw + (b" " if variant == "performance" else b""))
                    if variant != "absent":
                        package.writestr("lifecycle.json", rooms + (b" " if variant == "lifecycle" else b""))
                    if variant == "twice":
                        with self.assertWarns(UserWarning):
                            package.writestr("lifecycle.json", rooms)
                    if variant != "missing":
                        package.writestr("audio.json", audio + (b" " if variant == "audio" else b""))
                    if variant == "duplicate":
                        with self.assertWarns(UserWarning):
                            package.writestr("audio.json", audio)
                digest = "sha256:" + sha256(archive.read_bytes()).hexdigest()
                info = {**self.run_info, "artifact": {"digest": digest}}
                if variant in ("absent", "twice"):
                    with self.subTest(variant=variant), self.assertRaisesRegex(ValueError, "缺少或重复 lifecycle.json"):
                        perf.check_archive(ROOT, info, archive)
                elif variant in ("missing", "duplicate"):
                    with self.subTest(variant=variant), self.assertRaisesRegex(ValueError, "缺少或重复 audio.json"):
                        perf.check_archive(ROOT, info, archive)
                elif variant != "valid":
                    with self.subTest(variant=variant), self.assertRaisesRegex(ValueError, f"归档文件不同 {variant}.json"):
                        perf.check_archive(ROOT, info, archive)
                else:
                    perf.check_archive(ROOT, info, archive)
                    with self.assertRaisesRegex(ValueError, "归档摘要错误"):
                        perf.check_archive(ROOT, {"artifact": {"digest": "invalid"}}, archive)

    def test_stale_publication(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for p in (perf.RAW, perf.CHART, perf.GUIDE):
                (root / p).parent.mkdir(parents=True, exist_ok=True)
                (root / p).write_bytes((ROOT / p).read_bytes())
            for p, before, after in [(perf.CHART, "P50", "P90"), (perf.GUIDE, "对象复用 A", "旧表"),
                                     (perf.GUIDE, "最长创建片段", "伪造片段"),
                                     (perf.GUIDE, "PlayerPerformance.Room.cs", "OldRoom.cs"),
                                     (perf.GUIDE, f"/job/{self.run_info['topics']['4.3.3']['jobs'][0]}", "/job/1")]:
                text = (ROOT / p).read_text(encoding="utf-8")
                (root / p).write_text(text.replace(before, after), encoding="utf-8")
                with self.subTest(before=before), self.assertRaises(ValueError):
                    perf.verify(root, self.run_info, self.start, self.end)
                (root / p).write_bytes((ROOT / p).read_bytes())
