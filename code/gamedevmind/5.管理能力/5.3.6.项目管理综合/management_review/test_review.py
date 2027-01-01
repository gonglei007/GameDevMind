import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

import rehearse
from review import ROOT, check, load


class Review(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.copy = Path(temp.name) / "材料"
        shutil.copytree(ROOT / "example", self.copy)

    def test_replay_and_controls(self):
        result = rehearse.run()
        self.assertEqual(len(result["controls"]), 12)
        self.assertEqual(len(result["forms"]), 7)
        self.assertEqual(result["before"][0][-1], 20)
        self.assertEqual(result["after"][0][-1], 10)

    def test_reject_partial_duplicate_hidden_and_blank(self):
        path = self.copy / "里程碑验收表.md"
        original = path.read_text(encoding="utf-8")
        for bad in [original + "| 渠道 | B |", original.replace("| 渠道 | A |", ""),
                    "<!--" + original + "-->", original.replace("| 渠道 | A |", "| 新字段 | A |")]:
            path.write_text(bad, encoding="utf-8")
            with self.assertRaises(ValueError):
                load(self.copy)
        with self.assertRaises(ValueError):
            load(ROOT / "templates")
        path.unlink()
        with self.assertRaises(FileNotFoundError):
            load(self.copy)

    def test_cross_record_and_review_constraints(self):
        for title, key, value in [
            ("版本发布检查表", "渠道", "B"), ("版本发布检查表", "回退演练", "未测"),
            ("技术债务登记表", "来源事故", "I16"), ("技术债务登记表", "风险受控", "否"),
            ("技术负责人交接清单", "发布单", "P16"), ("技术负责人交接清单", "代理人", "值班己"),
            ("项目风险清单", "新增回归人日", "-1"), ("事故复盘模板", "止损时间", "2026-12-24 09:04"),
            ("里程碑验收表", "验收人", "研发甲"), ("版本发布检查表", "独立复核人", "值班戊"),
            ("技术负责人交接清单", "下次检查", "2026-12-25 16:01")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                forms = load(self.copy)
                forms[title][key] = value
                check(forms, rehearse.CANDIDATE, rehearse.DAY)

    def test_due_day_and_capacity_boundary(self):
        forms = load(self.copy)
        forms["项目风险清单"]["剩余窗口天数"] = "3"
        check(forms, rehearse.CANDIDATE, rehearse.DAY)
        forms["技术债务登记表"]["复查日"] = rehearse.DAY.isoformat()
        with self.assertRaisesRegex(ValueError, "债务到期"):
            check(forms, rehearse.CANDIDATE, rehearse.DAY)
        with self.assertRaises(ValueError):
            check(load(self.copy), rehearse.CANDIDATE, rehearse.DAY + timedelta(days=1))

    def test_cli_checks_file_bytes_not_name(self):
        target = self.copy / "candidate.sql"
        shutil.copyfile(rehearse.CANDIDATE, target)
        args = [sys.executable, str(ROOT / "review.py"), str(self.copy),
                "--artifact", str(target), "--on", rehearse.DAY.isoformat()]
        self.assertEqual(subprocess.run(args, capture_output=True, timeout=10).returncode, 0)
        target.write_bytes(b"changed")
        self.assertEqual(subprocess.run(args, capture_output=True, timeout=10).returncode, 1)
