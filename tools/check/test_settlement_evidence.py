from copy import deepcopy
from hashlib import sha256
import json
import unittest

import settlement_evidence as lab


class SettlementTests(unittest.TestCase):
    def setUp(self):
        registry = lab.ROOT / "tools/check/runtime_evidence.json"
        runs = json.loads(registry.read_text(encoding="utf8"))
        self.records = [r for r in runs if r["source"] == lab.GUIDE.as_posix()]
        self.ci, = [r for r in self.records if r["kind"] == "ci"]
        self.sample = self.ci["measurement"]
        self.data = lab.load(lab.ROOT, self.sample)["CI"]

    def test_recovery_failures_even_with_updated_digest(self):
        for path, wrong in [
            (("gateway", 2), "saved"), (("room", 3), 16),
            (("timeout", 0, 1), "network"), (("rollback", 1, 0, 0), 10),
            (("unknown", 2), []), (("takeover", 0, 1), "granted"),
            (("parallel", 0, 1), self.data["parallel"][0][0]),
            (("parallel", 2, 0, 0), 50), (("parallel", 1, 0, 1), self.data["parallel"][1][1][1]),
            (("offline", 1, 0), "hit"), (("rebuild", 2), 1),
            (("final", 1, 1, 0, 0), "S1/M2/R1"), (("final", 3), []),
        ]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                data = deepcopy(self.data)
                target = data
                for part in path[:-1]:
                    target = target[part]
                target[path[-1]] = wrong
                raw = json.dumps(data).encode()
                snapshot = deepcopy(self.sample)
                snapshot["sha256"]["CI"] = sha256(raw).hexdigest()
                lab.read_sample(raw, "CI", snapshot)

    def test_digest_and_origin(self):
        with self.assertRaises(ValueError):
            lab.read_sample(b"{}", "CI", self.sample)
        self.sample["sha256"]["WSL"] = self.sample["sha256"]["CI"]
        with self.assertRaises(ValueError):
            lab.load(lab.ROOT, self.sample)

    def test_cannot_credit_device_or_unrelated_step(self):
        topic = self.ci["topics"]["3.2.1"]
        for key, value in (("level", "device"), ("step", "Check another lab")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                topic[key] = value
                lab.check(lab.ROOT, self.records)
            del topic[key]

    def test_exit_rows_distinguish_commit(self):
        before, after = lab.exit_rows(self.data)
        self.assertIn("（72） | 2 | 0 / 0", before)
        self.assertIn("（73） | 3 | 10 / 1", after)

    def test_renewal_does_not_relabel_samples(self):
        summary = lab.check(lab.ROOT, self.records)
        self.ci.update(revision="a" * 40, run_id=123, attempt=2)
        self.assertEqual(summary, lab.check(lab.ROOT, self.records))
        self.sample["revision"] = "a" * 40
        with self.assertRaises(ValueError):
            lab.check(lab.ROOT, self.records)
