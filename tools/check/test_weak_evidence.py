"""Guard both the immutable sample and the generated tables on ordinary PRs."""
from copy import deepcopy
from hashlib import sha256
import json
import unittest
from unittest.mock import patch

import weak_evidence as udp


class WeakEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = [r for r in json.loads((udp.ROOT / "tools/check/runtime_evidence.json").read_bytes())
                       if r["source"] == udp.GUIDE.as_posix()]
        cls.ci, = [r for r in cls.records if r["kind"] == "ci"]
        cls.snapshot = cls.ci["measurement"]
        cls.raw = (udp.ROOT / udp.RAW / "UDP-Linux.json").read_bytes().replace(b"\r\n", b"\n")

    def test_published_report_anchors(self):
        from lib_links import anchors_in, heading_slug
        anchors = anchors_in((udp.ROOT / udp.GUIDE).read_text(encoding="utf-8"))
        for title, expected in [("Windows 本机运行", "windows-本机运行"), ("Linux 仓库回归", "linux-仓库回归")]:
            self.assertEqual(heading_slug(title), expected)
            self.assertIn(expected, anchors)

    def test_recompute_correction_tail_and_counts(self):
        results = udp.load(udp.ROOT, self.snapshot)
        self.assertEqual(set(results), {"Windows", "Linux"})
        for _, rows in results.values():
            self.assertEqual(len(rows), 9)
            self.assertTrue(all(r["maxCm"] == 12 and r["rollbacks"] == 2 for r in rows))
            self.assertGreater(rows[4]["stale"], 0)
            self.assertGreater(rows[5]["ignored"], 0)
            self.assertGreaterEqual(rows[6]["recoveryMs"], 0)
        self.assertTrue(udp.check(udp.ROOT, self.records))

    def test_tampered_samples_even_if_digest_refreshed(self):
        with self.assertRaisesRegex(ValueError, "摘要"):
            udp.read_sample(self.raw + b" ", "Linux", self.snapshot)
        for path, value in [
            (("revision",), "0"*40), (("os",), "Windows"), (("tickUs",), 0),
            (("trials", 2, "fps"), 30),
            (("trials", 0, "server", "executed", 1, 0), 1),
            (("trials", 1, "relay", "delayUs", 0, 0), 0),
            (("trials", 2, "relay", "dropped"), [0, 0]),
            (("trials", 3, "client", "received", 1, 3), 999),
            (("trials", 4, "client", "frames", 5, 3), 1000),
            (("trials", 5, "relay", "duplicated"), [0, 0]),
            (("trials", 6, "client", "received", -1, 6), 123),
            (("trials", 6, "client", "sent", -1, 1), 1),
            (("trials", 8, "client", "frames", 3, 1), 0),
        ]:
            data = json.loads(self.raw)
            target = data
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            raw = json.dumps(data).encode()
            snapshot = deepcopy(self.snapshot)
            snapshot["sha256"]["Linux"] = sha256(raw).hexdigest()
            with self.subTest(path=path), self.assertRaises(ValueError):
                udp.read_sample(raw, "Linux", snapshot)

    def test_stale_table_chart_or_trial_step(self):
        for key in ("table", "chart"):
            with patch.object(udp, key, return_value="stale"), self.assertRaises(ValueError):
                udp.check(udp.ROOT, self.records)
        broken = deepcopy(self.ci)
        broken["topics"]["3.2.2"]["step"] = "other"
        with self.assertRaisesRegex(ValueError, "回归步骤"):
            udp.check(udp.ROOT, [broken, next(r for r in self.records if r["kind"] == "local")])

    def test_routine_retest_keeps_historical_sample_dates(self):
        runs = deepcopy(self.records)
        current = next(r for r in runs if r["kind"] == "ci")
        current.update(revision="a"*40, run_id=200, date="2027-03-01")
        for t in current["topics"].values():
            t["jobs"] = [50]
        self.assertEqual(udp.check(udp.ROOT, runs), udp.check(udp.ROOT, self.records))
