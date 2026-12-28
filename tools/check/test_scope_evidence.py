"""Reject plausible totals that conceal stale callbacks or skipped cleanup."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import evidence
import import_evidence
import scope_evidence as probe

ROOT = Path(__file__).resolve().parents[2]


class ScopeEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, = [r for r in json.loads((ROOT / evidence.REGISTRY).read_bytes())
                     if r.get("kind") == "ci" and r["repository"] == evidence.DEMO]
        cls.after = json.loads((ROOT / import_evidence.RAW).read_bytes())["finishedUtc"]
        cls.before = json.loads((ROOT / evidence.ANDROID_REPORT).read_bytes())["finishedUtc"]
        cls.data = json.loads((ROOT / probe.RAW).read_bytes())

    def test_pair(self):
        trials = probe.verify(ROOT, self.info, self.after, self.before)
        self.assertEqual([0, 1], [t["errors"] for t in trials])
        self.assertEqual(trials[0]["samples"], trials[1]["samples"])

    def test_delivery_with_equal_totals(self):
        for i in range(2):
            data = deepcopy(self.data)
            for row in data["trials"][i]["samples"][2:]:
                row.update(left=2, next=0)
            with self.assertRaisesRegex(ValueError, "left"):
                probe.replay(data)

    def test_checkpoints(self):
        for i in range(4):
            for key in ("listeners", "objects", "left", "right", "next", "displayed", "stage"):
                data = deepcopy(self.data)
                data["trials"][1]["samples"][i][key] = None
                with self.subTest(stage=i, key=key), self.assertRaises(ValueError):
                    probe.replay(data)

    def test_swaps_and_teardown(self):
        for key, value in dict(first="memory", second="file", memoryReads=1, fileReads=0, firstResult="stale",
                               secondResult="stale", rejected=0, ignored=2, errors=True, releases=2,
                               isolated=False, replaced=1, invalidated=False, stopped=False, order="module").items():
            data = deepcopy(self.data)
            data["trials"][1][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                probe.replay(data)
        with self.assertRaises(ValueError):
            probe.replay({"trials": self.data["trials"][:1]})

    def test_runtime(self):
        runtime = dict(source="git", hash=probe.REVISION,
                       version="https://github.com/gonglei007/GGFramework-GGClient.git?path=/ClientRuntime#runtime-v0.1.3")
        probe.check_lock({"dependencies": {probe.PACKAGE: runtime}})
        for field in runtime:
            with self.subTest(field=field), self.assertRaises(ValueError):
                probe.check_lock({"dependencies": {probe.PACKAGE: {**runtime, field: "changed"}}})

    def test_provenance(self):
        for key, value in dict(jobs=[1], stage="other", scope="other", step=import_evidence.STEP).items():
            info = deepcopy(self.info)
            info["topics"]["4.3.1"][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "作业步骤"):
                probe.verify(ROOT, info, self.after, self.before)
        for fields, start, end in [({"revision": "bad"}, self.after, self.before),
                                   ({"scopes_sha256": ""}, self.after, self.before),
                                   ({}, self.before, self.before), ({}, self.after, self.after)]:
            with self.assertRaises(ValueError):
                probe.verify(ROOT, {**self.info, **fields}, start, end)

    def test_both_shop_suites(self):
        desktop = json.loads((ROOT / probe.RAW.with_name("Unity-Demo.json")).read_bytes())
        for name in ("editor-smoke", "player-smoke"):
            for key in ("requiredEvidence", "assertions"):
                data = deepcopy(desktop)
                stage = next(s for s in data["stages"] if s["name"] == name)
                rows = stage["reports"][0][key]
                index = next(i for i, value in enumerate(rows) if "Shop batch exit" in value)
                rows[index] = rows[index].replace("exit", "other")
                with self.subTest(name=name, field=key), self.assertRaisesRegex(ValueError, name):
                    probe.check_shop(data)
        contract = {"stages": [dict(name=name, reports=[{"required": list(probe.SHOP)}])
                               for name in ("editor-smoke", "player-smoke")]}
        probe.check_shop(desktop, contract)
        contract["stages"][1]["reports"][0]["required"].append(probe.SHOP[0])
        with self.assertRaisesRegex(ValueError, "player-smoke"):
            probe.check_shop(desktop, contract)

    def test_shop_timing_is_bound_to_observations(self):
        source = json.loads((ROOT / probe.RAW.with_name("Unity-Demo.json")).read_bytes())
        stage = next(s for s in source["stages"] if s["name"] == "editor-smoke")
        rows = stage["smokeTiming"]
        self.assertGreaterEqual(probe.shop_timing(source)["delta"], len(probe.SHOP))
        for key, value in dict(phase="other", delta=0, totalMs=rows[3]["totalMs"] + 8,
                               hotMs=-1, checks=True, gapMs=rows[3]["phaseMs"] + 5).items():
            changed = deepcopy(stage)
            changed["smokeTiming"][3][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                probe.shop_timing({"stages": [changed]})
        values = stage["reports"][0]["assertions"]
        idx = values.index("PASS: " + probe.SHOP[0])
        values[0], values[idx] = values[idx], values[0]
        with self.assertRaisesRegex(ValueError, "跨阶段"):
            probe.shop_timing(source)

    def test_links_and_table(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for path in (probe.RAW, probe.GUIDE, probe.RAW.with_name("Unity-Demo.json")):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_bytes((ROOT / path).read_bytes())
            guide = (root / probe.GUIDE).read_text(encoding="utf-8")
            for token in ("| 关闭左页 |", "ScopesPlayer.cs", "GameClient.cs", str(self.info["run_id"]),
                          probe.REVISION, self.info["revision"]):
                (root / probe.GUIDE).write_bytes(guide.replace(token, "stale").encode())
                with self.subTest(token=token), self.assertRaises(ValueError):
                    probe.verify(root, self.info, self.after, self.before)
