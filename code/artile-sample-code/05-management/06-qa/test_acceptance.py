from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from acceptance import assess, main


class AcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.sample = Path(__file__).with_name("blocked.json")
        self.report = json.loads(self.sample.read_text(encoding="utf-8"))
        self.report["open_blockers"] = []
        self.report["checks"][-1].update(status="pass", actual="可等待或退出", evidence="模拟复测 QA-06")

    def issues(self):
        return assess(self.report, "demo-42", "test-android-B")

    def test_complete_report_only_enters_review(self):
        self.assertEqual(self.issues(), [])
        self.report["open_blockers"] = ["BUG-7"]
        self.assertTrue(self.issues())
        del self.report["open_blockers"]
        self.assertTrue(self.issues())

    def test_one_failure_blocks(self):
        self.report["checks"][0]["status"] = "fail"
        self.assertIn("purchase 未通过", self.issues())

    def test_duplicate_cannot_replace_missing(self):
        self.report["checks"][1] = self.report["checks"][0]
        self.assertIn("settlement 未提交", self.issues())
        self.assertIn("purchase 未知或重复的旅程", self.issues())

    def test_invalid_evidence_or_scope(self):
        row = self.report["checks"][0]
        for field, value in [("build", "demo-41"), ("scope", "ios"), ("tester", " "),
                             ("repeats", True), ("repeats", 0), ("evidence", "待测"),
                             ("actual", ""), ("expected", "TODO"), ("status", "skipped")]:
            with self.subTest(field=field):
                old = row[field]
                row[field] = value
                self.assertTrue(self.issues())
                row[field] = old
        self.report["build"] = "demo-41"
        self.assertTrue(self.issues())

    def test_cli_rejects_bad_file_and_blocked_sample(self):
        args = ["--build", "demo-42", "--scope", "test-android-B"]
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            path = Path(tmp) / "sample.json"
            self.assertEqual(main([str(self.sample), *args]), 1)
            path.write_text("{", encoding="utf-8")
            self.assertEqual(main([str(path), *args]), 2)
            path.write_text(json.dumps(self.report), encoding="utf-8")
            self.assertEqual(main([str(path), *args]), 0)
