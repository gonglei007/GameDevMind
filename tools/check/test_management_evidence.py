from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import evidence
import management_evidence as mg

ROOT = Path(__file__).resolve().parents[2]


class ManagementTests(unittest.TestCase):
    def setUp(self):
        self.runs = [r for r in json.loads((ROOT / evidence.REGISTRY).read_bytes()) if r["source"] == mg.RECORD]
        self.ci = next(r for r in self.runs if r["kind"] == "ci")

    def test_materials_are_runtime_inputs(self):
        self.assertTrue(evidence.include(mg.form("里程碑验收表", "templates")))
        self.assertTrue(evidence.include(mg.form("事故复盘模板", "example")))
        self.assertFalse(evidence.include("code/other/README.md"))
        self.assertEqual(len(mg.TOPICS), 12)
        self.assertEqual(len({row[0] for row in mg.TOPICS.values()}), 7)
        self.assertEqual(len({row[2] for row in mg.TOPICS.values()}), 12)

    def test_archive_and_renewal(self):
        mg.verify(ROOT, self.runs)
        self.ci.update(record="自动复测记录", run_id=5, revision="f" * 40)
        mg.verify(ROOT, self.runs)
        self.ci["measurement"]["sha256"]["CI"] = "a" * 64
        with self.assertRaisesRegex(ValueError, "摘要"):
            mg.verify(ROOT, self.runs)

    def test_stages_cannot_be_inflated_or_swapped(self):
        for key, value in [("stage", "artifact-ci"), ("step", "unrelated"), ("level", "component")]:
            runs = deepcopy(self.runs)
            next(r for r in runs if r["kind"] == "ci")["topics"]["5.3.3"][key] = value
            with self.assertRaisesRegex(ValueError, "5.3.3"):
                mg.verify(ROOT, runs)

    def test_negative_results_must_be_specific(self):
        data = json.loads((ROOT / "docs/工程实践/验证记录/Management-CI.json").read_bytes())
        measurement = self.ci["measurement"]

        def verify(result):
            mg.snapshot(result, measurement, "Linux", "3.11", data["artifact"])

        verify(data)
        for value in [{"rejected": "未知异常", "rechecked": True}, {"rejected": "债务到期", "rechecked": 1}]:
            with self.assertRaises(ValueError):
                verify(dict(data, controls={**data["controls"], "debt": value}))
        for key, value in [("after", data["before"]), ("forms", []), ("controls", {}),
                           ("revision", "0" * 40), ("system", "Windows"), ("artifact", "x")]:
            with self.assertRaises(ValueError):
                verify(dict(data, **{key: value}))

    def test_templates_and_examples_do_not_count_as_project_signoffs(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            articles = {"5.3.1": SimpleNamespace(path="mds/5.3.1.md")}
            path = root / "docs/工程实践/管理签收/5.3.1.md"
            path.parent.mkdir(parents=True)
            self.assertEqual(mg.signoffs(root, articles), {})
            text = """# 项目签收

[正文](../../../mds/5.3.1.md)

**项目代号**　测试项目
**版本与范围**　A 区 v2
**决策角色**　发布
**独立复核角色**　测试
**签收日期**　2026-12-25
**依据编号**　Q17
**结论**　暂停
**后续观察**　补验换号路径
"""
            path.write_text(text, encoding="utf-8")
            self.assertIn("5.3.1", mg.signoffs(root, articles))
            for bad in [text.replace("　测试\n", "　发布\n"), text.replace("Q17", "待定"),
                        text.replace("Q17", "<!--Q17-->"), text.replace("5.3.1.md", "5.3.2.md"),
                        (ROOT / mg.form("里程碑验收表", "example")).read_text(encoding="utf-8")]:
                path.write_text(bad, encoding="utf-8")
                with self.assertRaises(ValueError):
                    mg.signoffs(root, articles)
