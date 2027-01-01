"""仅在临时目录运行失败注入，保留仓库内的初始安装状态。"""
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import hotupdate_client as client
from release_drill import activate, reopen, stage


class FileUpdateTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.local = Path(temp.name) / "installed"
        shutil.copytree(client.LOCAL_ROOT, self.local)
        self.cdn = client.DEMO_CDN
        scope = patch.object(client, "LOCAL_ROOT", self.local)
        scope.start()
        self.addCleanup(scope.stop)

    def test_checkout_bytes_and_second_run(self):
        for folder in (self.local, self.cdn):
            manifest = client.load_manifest(folder / client.MANIFEST_NAME)
            for entry in manifest["files"].values():
                path = folder / entry.path
                self.assertEqual(path.stat().st_size, entry.size)
                self.assertEqual(client.md5_file(path), entry.md5)
        with patch.object(client, "download_file", wraps=client.download_file) as download:
            client.run_update()
            client.run_update()
            self.assertEqual([c.args[0].path for c in download.call_args_list], ["lua/main.lua"])
        self.assertEqual(client.load_manifest(self.local / client.MANIFEST_NAME)["version"], "1.2.0")

    def test_line_endings_are_part_of_the_content(self):
        cdn = self.local.parent / "cdn"
        shutil.copytree(self.cdn, cdn)
        # 只改变换行符，拒绝摘要不匹配的候选。原始清单和安装文件保持不变。
        (cdn / "lua/main.lua").write_bytes(b"hello\r\n")
        before = (self.local / client.MANIFEST_NAME).read_bytes()
        with self.assertRaisesRegex(RuntimeError, "MD5 mismatch"):
            client.run_update(cdn)
        self.assertEqual((self.local / client.MANIFEST_NAME).read_bytes(), before)
        self.assertFalse((self.local / "lua/main.lua").exists())

    def test_bad_second_file_leaves_first_replaced(self):
        # 第一个文件已修好，第二个文件失败。逐文件更新没有整组回退能力。
        cdn = self.local.parent / "cdn"
        shutil.copytree(self.cdn, cdn)
        relative = "config/game.json"
        (self.local / relative).write_bytes(b"broken")
        (cdn / "lua/main.lua").write_bytes(b"incomplete")
        with self.assertRaisesRegex(RuntimeError, "MD5 mismatch"):
            client.run_update(cdn)
        self.assertEqual((self.local / relative).read_bytes(), (cdn / relative).read_bytes())
        self.assertFalse((self.local / "lua/main.lua").exists())
        self.assertFalse(list(self.local.rglob("*.download")))
        self.assertEqual(client.load_manifest(self.local / client.MANIFEST_NAME)["version"], "1.1.0")


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        stage(self.root, "R1", 3, schema=1)
        stage(self.root, "R2", 4, schema=2)
        activate(self.root, "P1", "R1")

    def test_format_gate_and_rollback(self):
        with self.assertRaisesRegex(ValueError, "unsupported format"):
            activate(self.root, "P1", "R2")
        panel = reopen(self.root, "P1")
        self.assertEqual(panel, ("R1", 3, 3))
        activate(self.root, "P2", "R2")
        self.assertEqual(reopen(self.root, "P2"), ("R2", 4, 4))
        self.assertEqual(panel, ("R1", 3, 3))
        with self.assertRaisesRegex(ValueError, "save incompatible"):
            activate(self.root, "P2", "R1", state_floor=2)
        self.assertEqual(reopen(self.root, "P2"), ("R2", 4, 4))
        # 独立分支：没有发生存档迁移时才允许回退。
        activate(self.root, "P2", "R1")
        self.assertEqual(reopen(self.root, "P2"), panel)

    def test_missing_mixed_or_inconsistent_candidate(self):
        ui = self.root / "R2/ui.json"
        original = json.loads(ui.read_bytes())
        ui.unlink()
        with self.assertRaises(FileNotFoundError):
            activate(self.root, "P2", "R2")
        self.assertEqual(reopen(self.root, "P2"), ("R1", 3, 3))
        for change, reason in [({"release": "R1"}, "mixed release"),
                               ({"format": 1}, "mixed format"),
                               ({"shown": 3}, "price mismatch"), ({"shown": True}, "invalid cost")]:
            with self.subTest(change=change):
                ui.write_text(json.dumps({**original, **change}), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, reason):
                    activate(self.root, "P2", "R2")
                self.assertEqual(reopen(self.root, "P2"), ("R1", 3, 3))

    def test_switch_failure_preserves_pointer(self):
        with patch.object(Path, "replace", side_effect=OSError("replace failed")):
            with self.assertRaisesRegex(OSError, "replace failed"):
                activate(self.root, "P2", "R2")
        self.assertEqual(reopen(self.root, "P2"), ("R1", 3, 3))
        self.assertFalse((self.root / "active.next").exists())
