import json
import shutil
import tempfile
import unittest
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import check_evidence_health as health
import unity_archive as archive
from evidence import REGISTRY
from player_performance import REPORTS


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.registry = self.root / REGISTRY
        self.registry.parent.mkdir(parents=True)
        self.run, = [r for r in json.loads((archive.ROOT / REGISTRY).read_bytes())
                     if r.get("repository") == archive.REPO and r.get("kind") == "ci"]
        self.artifact = self.run["artifact"]
        relative = Path(self.artifact.pop("archive"))
        self.data = (archive.ROOT / relative).read_bytes()
        self.target = self.root / relative
        self.registry.write_text(json.dumps([self.run]))
        for path in REPORTS.values():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(archive.ROOT / path, self.root / path)

    def save(self):
        archive.preserve(self.root, self.run, REPORTS, archive.ROOT / archive.archive_path(self.run))

    def verify(self):
        return archive.verify(self.root, self.run, REPORTS)

    def test_historical_revision_must_match_raw_results(self):
        self.save()
        previous = self.target.with_suffix(".json")
        self.run["attempt"] += 1
        with patch.object(archive, "download", return_value=self.data):
            archive.preserve(self.root, self.run, REPORTS)
        record = json.loads(previous.read_bytes())
        record["revision"] = "0" * 40
        previous.write_text(json.dumps(record))
        with self.assertRaisesRegex(ValueError, "主报告"):
            self.verify()

    def test_register_once_then_offline(self):
        with patch.object(archive, "download", return_value=self.data) as fetch:
            archive.register(self.root)
            archive.register(self.root)
            fetch.assert_called_once()
        self.assertEqual(self.target.read_bytes(), self.data)
        run, = json.loads(self.registry.read_bytes())
        self.assertEqual(archive.verify(self.root, run, REPORTS), run["artifact"]["archive"])

    def test_corruption_is_not_overwritten(self):
        self.save()
        self.target.write_bytes(self.data[:-1])
        with self.assertRaisesRegex(ValueError, "摘要错误"):
            self.verify()
        with self.assertRaisesRegex(ValueError, "不覆盖"):
            self.save()
        self.assertEqual(self.target.read_bytes(), self.data[:-1])

    def test_history_still_verified(self):
        self.save()
        old = self.target
        self.run["attempt"] += 1
        with patch.object(archive, "download", return_value=self.data):
            archive.preserve(self.root, self.run, REPORTS)
        self.verify()
        old.unlink()
        with self.assertRaisesRegex(ValueError, "缺失"):
            self.verify()

    def test_pre_candidate_archive_uses_its_own_manifest(self):
        self.save()
        old = archive.ARCHIVES / "52517245508-1-18148475467.zip"
        for path in (old, old.with_suffix(".json")):
            shutil.copyfile(archive.ROOT / path, self.root / path)
        manifest = self.root / old.with_suffix(".json")
        record = json.loads(manifest.read_bytes())
        self.assertNotIn("candidate.json", record["files"])
        self.assertIn("candidate.json", REPORTS)
        self.verify()
        record["files"]["candidate.json"] = "0" * 64
        manifest.write_text(json.dumps(record))
        with self.assertRaises(ValueError):
            self.verify()

    def test_before_boot_probe(self):
        self.save()
        previous = archive.ARCHIVES / "52584985746-1-18175193067.zip"
        for path in (previous, previous.with_suffix(".json")):
            shutil.copyfile(archive.ROOT / path, self.root / path)
        record = json.loads((self.root / previous.with_suffix(".json")).read_bytes())
        self.assertNotIn("boot.json", record["files"])
        self.assertIn("boot.json", REPORTS)
        self.verify()

    def test_manifest_and_path(self):
        self.save()
        manifest = self.target.with_suffix(".json")
        record = json.loads(manifest.read_bytes())
        record["files"]["results.json"] = "0" * 64
        manifest.write_text(json.dumps(record))
        with self.assertRaisesRegex(ValueError, "哈希"):
            self.verify()
        self.artifact["archive"] = "../other.zip"
        with self.assertRaisesRegex(ValueError, "路径"):
            self.verify()

    def test_extra_file_rejected_before_storage(self):
        buf = BytesIO(self.data)
        with ZipFile(buf, "a") as package:
            package.writestr("../debug.log", "unexpected")
        self.artifact["digest"] = "sha256:" + sha256(buf.getvalue()).hexdigest()
        self.registry.write_text(json.dumps([self.run]))
        with patch.object(archive, "download", return_value=buf.getvalue()):
            with self.assertRaisesRegex(ValueError, "额外"):
                archive.register(self.root)
        self.assertFalse(self.target.exists())

    def test_remote_retention_does_not_mask_local_damage(self):
        self.save()
        now = datetime.now(timezone.utc)
        item = dict(self.artifact, name="unity-regression-" + self.run["revision"],
                    expires_at="2020-01-01T00:00:00Z", expired=True)
        with patch.object(health, "ROOT", self.root):
            for items, state in [([], "missing"), ([item], "expired")]:
                result = health.archive_health(self.run, {"artifacts": items}, now)
                self.assertEqual(result["state"], state)
                self.assertEqual(result["archive"], self.artifact["archive"])
            self.target.unlink()
            with self.assertRaisesRegex(ValueError, "缺失"):
                health.archive_health(self.run, {"artifacts": []}, now)

    def test_wrong_remote_commit_rejected_before_download(self):
        info = dict(self.artifact, name="unity-regression-" + self.run["revision"],
                    workflow_run={"id": self.run["run_id"], "head_sha": "x"})
        with patch.object(archive.subprocess, "check_output", return_value=json.dumps(info)) as get:
            with self.assertRaisesRegex(ValueError, "登记不符"):
                archive.download(self.run)
            get.assert_called_once()
