"""Corrupt copies of observed reports, never the source archive."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import unittest

import failure_evidence as controls


ROOT = Path(__file__).resolve().parents[2]


class PairedTests(unittest.TestCase):
    def setUp(self):
        data = json.loads((ROOT / controls.RAW / "Unity-Demo.json").read_bytes())
        self.reports = next(s["reports"] for s in data["stages"] if s["name"] == "core-editmode")
        self.runs = json.loads((ROOT / "tools/check/runtime_evidence.json").read_bytes())
        self.snap = next(r["measurement"] for r in self.runs
                         if r["source"] == controls.GUIDE.as_posix() and r["kind"] == "ci")

    def test_archive_and_navigation(self):
        self.assertEqual(len(controls.CASES), 7)
        controls.check(ROOT, self.runs)
        summary = controls.editmode(self.reports)
        self.assertIn(summary, (ROOT / controls.GUIDE).read_text(encoding="utf-8"))

    def test_both_arms_and_exact_case(self):
        for i, name in enumerate(controls.PAIRS, 1):
            for arm in (0, 1):
                reports = deepcopy(self.reports)
                # Keep totals and both text fields consistent, but remove the actual contrast.
                rows = reports[i]["requiredEvidence"]
                original = rows[arm]
                rows[arm] = " ".join(original.split(" ", 2)[:2] + [rows[1 - arm].split(" ", 2)[2]])
                self.assertNotEqual(original, rows[arm])
                reports[i]["assertions"] = ["PASS: " + row for row in rows]
                with self.subTest(name=name, arm=arm), self.assertRaises(ValueError):
                    controls.editmode(reports)
            reports = deepcopy(self.reports)
            for case in reports[0]["cases"]:
                if case["name"].endswith("." + name):
                    case["name"] += "_other"
            with self.assertRaises(ValueError):
                controls.editmode(reports)

    def test_real_replay_rejects_collapsed_policies(self):
        # Substitute only the policy at the call site. The database, TCP path,
        # receipts and classifier all execute as in the regular exercise.
        script = """
from unittest.mock import patch
import controls
import sys

name, policy = sys.argv[1:]
original = getattr(controls, name)
with patch.object(controls, name, lambda root, repair: original(root, policy == 'fixed')):
    controls.exercise()
"""
        for function, label in (("reconnect", "Reconnect"), ("cross_region", "CrossRegion")):
            for policy, reason in (("fixed", "fault escaped detection"), ("broken", "regression")):
                with self.subTest(function=function, policy=policy):
                    result = subprocess.run([sys.executable, "-B", "-c", script, function, policy],
                                            cwd=ROOT / controls.LAB, capture_output=True, text=True,
                                            timeout=30)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertTrue(result.stderr.strip().endswith(f"ValueError: {label}: {reason}"),
                                    result.stderr)

    def test_timing_without_flaky_thresholds(self):
        timing = self.reports[-1]["timing"]
        timing["after"] = [max(timing["before"]) + 1] * 8
        controls.editmode(self.reports)
        for field, value in (("Hz", 0), ("before", [1] * 7), ("after", [True] * 8)):
            broken = deepcopy(self.reports)
            broken[-1]["timing"][field] = value
            with self.assertRaises(ValueError):
                controls.editmode(broken)

    def test_reject_bad_ledger_even_after_rehash(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / controls.RAW).mkdir(parents=True)
            for label in ("Windows", "CI"):
                p = controls.RAW / f"Controls-{label}.json"
                (root / p).write_bytes((ROOT / p).read_bytes())
            for label in ("CI", "Windows"):
                p = controls.RAW / f"Controls-{label}.json"
                valid = (ROOT / p).read_bytes()
                for name in controls.SERVER:
                    for arm in ("broken", "repaired"):
                        row = json.loads(valid)
                        pair = row["rows"][name]
                        pair[arm] = pair["broken" if arm == "repaired" else "repaired"]
                        raw = json.dumps(row).encode()
                        (root / p).write_bytes(raw)
                        snap = deepcopy(self.snap)
                        snap["sha256"][label] = sha256(raw).hexdigest()
                        with self.subTest(label=label, case=name, arm=arm), self.assertRaisesRegex(ValueError, "余额"):
                            controls.samples(root, snap)
                (root / p).write_bytes(valid)
