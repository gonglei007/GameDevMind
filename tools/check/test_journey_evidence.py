"""Negative controls for the actual desktop archive and a synthetic USB pair in memory."""
from copy import deepcopy
import json
from tempfile import TemporaryDirectory
import unittest

import journey_evidence as j


class JourneyTests(unittest.TestCase):
    def setUp(self):
        runs = json.loads((j.ROOT / "tools/check/runtime_evidence.json").read_bytes())
        self.run, = (r for r in runs if r["repository"] == j.DEMO and r.get("kind") == "ci")
        self.run["date"] = "2020-01-01"
        self.data = json.loads((j.ROOT / j.DESKTOP).read_bytes())
        self.expected = j.desktop(self.data)
        self.build = json.loads((j.ROOT / j.ANDROID_REPORT).read_bytes())
        self.build.update(finishedUtc="2020-01-01T01:00:00+00:00")
        self.build["build"]["apkSha256"] = "a" * 64
        self.phone = deepcopy(self.build)
        rows = sorted(v for v in self.expected if not v.startswith("PASS: Journey "))
        rows.extend("PASS: " + text for text in j.ORDER)
        self.phone.update(finishedUtc="2020-01-01T01:01:00+00:00", deviceRun={
            "device": {"model": "Test", "sdk": 33, "abi": "arm64-v8a"},
            "installedSha256": "a" * 64, "result": "Passed", "uninstalled": True,
            "rounds": [dict(nonce=str(i)*32, pid=i, stopped=True, assertions=list(rows)) for i in (1, 2)]
        })

    def test_witness_replacement_with_equal_totals(self):
        for prefix, message in [("Lobby detaches", "业务路径"), ("Lobby still clears", "业务路径"),
                                ("CsAsync ", "业务路径"),
                                ("Update Explicit cancellation", "启动更新断言"),
                                ("Release protected login 5", "单次到达")]:
            data = deepcopy(self.data)
            for stage in data["stages"]:
                if stage["name"] not in ("editor-startup", "player-startup", "editor-smoke", "player-smoke"):
                    continue
                report = stage["reports"][0]
                for field in ("assertions", "requiredEvidence"):
                    report[field] = [line.replace(prefix, prefix + " changed") for line in report[field]]
            with self.subTest(prefix=prefix), self.assertRaisesRegex(ValueError, message):
                j.desktop(data)

    def test_each_stage(self):
        for stage in self.data["stages"]:
            name = stage["name"]
            if name not in ("editor-startup", "player-startup", "editor-smoke", "player-smoke"):
                continue
            values = stage["reports"][0]["assertions"]
            prefix = "PASS: Journey " if name.endswith("startup") else "PASS: Release "
            ids = [i for i, text in enumerate(values) if text.startswith(prefix)]
            i, k = ids[:2]
            old = values.copy()
            for change in ("reorder", "duplicate", "replace", "drop"):
                if change == "reorder" and name.endswith("smoke"):
                    continue
                with self.subTest(name=name, change=change), self.assertRaises(ValueError):
                    if change == "drop":
                        values.pop(i)
                    elif change == "replace":
                        values[i] = prefix + "unrelated"
                    elif change == "duplicate":
                        values[i] = values[k]
                    else:
                        values[i], values[k] = values[k], values[i]
                    j.desktop(self.data)
                values[:] = old

    def test_recovery_witness_cannot_be_swapped_even_when_counts_match(self):
        for witness in ("Release protection never restores a withdrawn set when the safe copy is corrupt",
                        "Release protection quarantines repeated startup failures and recovers the healthy runtime",
                        "Release download aborts a stalled response on inactivity",
                        "Release set never acknowledges a server rollback when persistence is blocked"):
            data = deepcopy(self.data)
            for stage in data["stages"]:
                if stage["name"] not in ("editor-smoke", "player-smoke"):
                    continue
                report = stage["reports"][0]
                for key, prefix in (("requiredEvidence", ""), ("assertions", "PASS: ")):
                    rows = report[key]
                    rows[rows.index(prefix + witness)] = prefix + "Release unrelated"
            with self.assertRaisesRegex(ValueError, "缺少下载"):
                j.desktop(data)

    def test_room_and_lobby_evidence_cannot_be_exchanged_for_counts(self):
        for witness in ("Room Last owner drops shared holds without destroying imported assets",
                        "Preload Two late callbacks cannot publish or advance the retry"):
            data = deepcopy(self.data)
            for stage in data["stages"]:
                if not stage["name"].endswith("-startup"):
                    continue
                report = stage["reports"][0]
                for key, prefix in (("requiredEvidence", ""), ("assertions", "PASS: ")):
                    items = report[key]
                    items[items.index(prefix + witness)] = prefix + witness.split()[0] + " unrelated"
            with self.subTest(witness=witness), self.assertRaisesRegex(ValueError, "预加载"):
                j.desktop(data)

    def test_fallback_requires_matching_identity_and_paths(self):
        actual = json.loads((j.ROOT / j.COROUTINE).read_bytes())
        j.check_coroutine(self.data, actual)
        for key, value in dict(commit="0"*40, result="Failed", stages=actual["stages"][:-1]).items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                j.check_coroutine(self.data, dict(actual, **{key: value}))
        for i in (1, 2, 4, 5):
            bad = deepcopy(actual)
            report = bad["stages"][i]["reports"][0]
            name = next(x for x in report["requiredEvidence"] if "oroutine" in x)
            report["assertions"].remove("PASS: " + name)
            report["passedAssertions"] -= 1
            with self.subTest(index=i), self.assertRaises(ValueError):
                j.check_coroutine(self.data, bad)

    def test_pinned_contract(self):
        stages = [{"name": s["name"], "reports": [{"required": list(s["reports"][0]["requiredEvidence"])}]}
                  for s in self.data["stages"] if s["name"].endswith(("-smoke", "-startup"))]
        contract = {"stages": stages}
        j.compare_contract(self.data, contract)
        for stage in stages:
            names = stage["reports"][0]["required"]
            save = names.copy()
            if stage["name"].endswith("-startup"):
                names.reverse()
            else:
                names.remove(next(v for v in names if v.startswith("Hot update ")))
            with self.assertRaises(ValueError):
                j.compare_contract(self.data, contract)
            names[:] = save

    def test_reject_invalid_rounds(self):
        for field, bad in [
            ("commit", "1"*40), ("finishedUtc", self.build["finishedUtc"]),
            ("build.bytes", 1), ("schemaVersion", True), ("build.signatureVerified", False),
            ("deviceRun.result", "NotRun"), ("deviceRun.device.model", "sdk_gphone64"),
            ("deviceRun.device.abi", "x86"), ("deviceRun.installedSha256", "b"*64),
            ("deviceRun.uninstalled", False), ("deviceRun.rounds.1.nonce", "1"*32),
            ("deviceRun.rounds.1.pid", 1), ("deviceRun.rounds.1.stopped", False),
            ("deviceRun.rounds.0.assertions.0", "PASS: unrelated"),
            ("deviceRun.rounds.0.assertions", self.phone["deviceRun"]["rounds"][0]["assertions"][::-1]),
            ("deviceRun.rounds", self.phone["deviceRun"]["rounds"][:1])
        ]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                phone = deepcopy(self.phone)
                target = phone
                *keys, last = field.split(".")
                for key in keys:
                    target = target[int(key) if key.isdigit() else key]
                target[int(last) if last.isdigit() else last] = bad
                j.usb(self.run, self.build, phone, self.expected)

    def test_pair_registration(self):
        with TemporaryDirectory() as tmp:
            root = j.Path(tmp)
            for p in (j.GUIDE, j.DESKTOP, j.COROUTINE, j.ANDROID_REPORT, j.DESKTOP.with_name("Windows-Performance.json")):
                (root / p).parent.mkdir(parents=True, exist_ok=True)
                (root / p).write_bytes((j.ROOT / p).read_bytes())
            self.run.pop("device_pair", None)
            self.assertIsNone(j.check(root, self.run))
            for p, obj in ((j.LOCAL, self.build), (j.PHONE, self.phone)):
                (root / p).write_bytes(json.dumps(obj).encode())
            with self.assertRaises(ValueError):
                j.check(root, self.run)
            info, hashes = j.pair(self.run, root / j.LOCAL, root / j.PHONE, self.expected)
            self.run["device_pair"] = dict(hashes, physical_usb=True, date=info["date"])
            self.assertEqual(j.check(root, self.run), info)
            self.run["device_pair"]["phone_sha256"] = "f"*64
            with self.assertRaises(ValueError):
                j.check(root, self.run)
