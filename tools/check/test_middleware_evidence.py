"""Mutate individual observations from the archived Windows Player channel run."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import evidence
import middleware_evidence as middleware
import lease_evidence as leases

ROOT = Path(__file__).resolve().parents[2]


class MiddlewareArchive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, = [r for r in json.loads((ROOT / evidence.REGISTRY).read_bytes())
                     if r.get("kind") == "ci" and r["repository"] == evidence.DEMO]
        cls.after = json.loads((ROOT / leases.RAW).read_bytes())["finishedUtc"]
        cls.before = json.loads((ROOT / evidence.ANDROID_REPORT).read_bytes())["finishedUtc"]
        cls.data = json.loads((ROOT / middleware.RAW).read_bytes())

    def test_player(self):
        trials = middleware.verify(ROOT, self.info, self.after, self.before)
        self.assertEqual([4, 5], [row["pumped"] for row in trials])
        self.assertEqual(4, sum(row["disposed"] for row in trials))

    def test_channel_pin(self):
        channel = dict(source="git", hash=middleware.SDK,
                       version="https://github.com/gonglei007/GGFramework-GGUser.git?path=/GGUser/Packages/"
                               "com.gonglei.ggframework.gguser.channels#channels-v0.1.0-preview.2")
        middleware.check_lock({"dependencies": {middleware.PACKAGE: channel}})
        for key in ("hash", "version", "source"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "渠道包"):
                middleware.check_lock({"dependencies": {middleware.PACKAGE: {**channel, key: "other"}}})

    def reject(self, **changes):
        for key, value in changes.items():
            data = deepcopy(self.data)
            data["trials"][1][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                middleware.replay(data)

    def test_stale_result_even_if_identity_matches(self):
        self.reject(busyRejected=False, failedCleanly=False, retryIsolated=False, lateIsolated=False,
                    duplicateIsolated=False, starts=1, previousStarts=0, logins=True, previousLogins=0,
                    events="Initialized,InitializationFailed,LoginSucceeded", identity="retired")

    def test_owner_thread_and_exit(self):
        self.reject(posted=4, pumped=4, queued=1, workers=False, ownerOnly=False, destroyed=1,
                    disposed=3, detached=False, closed=False, exitAt="Initializing", previousEvents="")
        with self.assertRaises(ValueError):
            middleware.replay({"trials": self.data["trials"][:1]})

    def test_provenance(self):
        for field, value in dict(jobs=[1], step=leases.STEP, stage="resource-leases", scope="other").items():
            info = deepcopy(self.info)
            info["topics"]["3.1.7"][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "作业"):
                middleware.verify(ROOT, info, self.after, self.before)
        for info, after, before in [({"revision": "a"*40}, self.after, self.before),
                                    ({"middleware_sha256": ""}, self.after, self.before),
                                    ({}, self.before, self.before), ({}, self.after, self.after)]:
            with self.assertRaises(ValueError):
                middleware.verify(ROOT, {**self.info, **info}, after, before)

    def test_stale_publication(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for path in (middleware.RAW, middleware.GUIDE):
                (root/path).parent.mkdir(parents=True, exist_ok=True)
                (root/path).write_bytes((ROOT/path).read_bytes())
            guide = (root / middleware.GUIDE).read_text(encoding="utf-8")
            for token in ["5 / 5", self.info["revision"], "MiddlewarePlayer.cs", str(self.info["run_id"])]:
                (root / middleware.GUIDE).write_bytes(guide.replace(token, "stale").encode())
                with self.subTest(token=token), self.assertRaisesRegex(ValueError, "专题"):
                    middleware.verify(root, self.info, self.after, self.before)
