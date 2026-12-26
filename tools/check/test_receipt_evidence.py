"""Use the real archive. A changed digest alone must not make a false trace valid."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest

import evidence
import player_performance as perf
import receipt_evidence as receipt

ROOT = Path(__file__).resolve().parents[2]


class ReceiptEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_info, = [r for r in json.loads((ROOT / evidence.REGISTRY).read_bytes())
                         if r.get("kind") == "ci" and r["repository"] == evidence.DEMO]
        cls.before = json.loads((ROOT / evidence.ANDROID_REPORT).read_bytes())["finishedUtc"]
        cls.after = json.loads((ROOT / perf.RAW).read_bytes())["finishedUtc"]
        cls.raw = (ROOT / receipt.RAW).read_bytes().replace(b"\r\n", b"\n")
        cls.sample = json.loads(cls.raw)

    def test_snapshot_and_old_receipt(self):
        report = receipt.verify(ROOT, self.run_info, self.after, self.before)
        self.assertEqual([len(row["ledger"]) for row in report["checkpoints"]], [0, 2, 3])
        old = report["events"][7]
        self.assertEqual((old["receivedBalance"], old["label"]), (10, "17"))

    def test_intermediate_corruption(self):
        for group, index, field, value in (
            ("events", 1, "outcome", "applied"), ("events", 4, "label", "17"),
            ("events", 5, "receivedVersion", 1), ("events", 6, "label", "24"),
            ("events", 7, "label", "10"), ("events", 7, "shownVersion", True),
            ("events", 8, "outcome", "replay"), ("events", 9, "request", "award m2 gold"),
            ("events", 10, "generation", 1), ("checkpoints", 1, "exit", 0),
            ("checkpoints", 0, "ledger", self.sample["checkpoints"][1]["ledger"]),
            ("checkpoints", 1, "ledger", []), ("checkpoints", 2, "ledger", [[3, "m3", "gold", 21]]),
        ):
            data = deepcopy(self.sample)
            data[group][index][field] = value
            raw = json.dumps(data).encode()
            run = dict(self.run_info, settlement_sha256=sha256(raw).hexdigest())
            with self.subTest(group=group, index=index, field=field), self.assertRaises(ValueError):
                receipt.read(raw, run, self.after, self.before)

    def test_identity_time_and_order(self):
        with self.assertRaisesRegex(ValueError, "摘要"):
            receipt.read(self.raw + b" ", self.run_info, self.after, self.before)
        for key, value in (("revision", "0" * 40), ("startedUtc", self.before), ("finishedUtc", self.after),
                           ("run", ""), ("events", self.sample["events"][:-1]),
                           ("events", self.sample["events"][::-1]), ("checkpoints", [])):
            raw = json.dumps(dict(self.sample, **{key: value})).encode()
            run = dict(self.run_info, settlement_sha256=sha256(raw).hexdigest())
            with self.subTest(key=key), self.assertRaises(ValueError):
                receipt.read(raw, run, self.after, self.before)

    def test_wrong_job_or_step(self):
        for key, value in (("stage", "player-smoke"), ("step", perf.STEP), ("jobs", [1])):
            run = deepcopy(self.run_info)
            run["topics"]["3.2.4"][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "未绑定同次"):
                receipt.verify(ROOT, run, self.after, self.before)
