"""Regression fixtures for the offline article audit and the CI entry point."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from evidence import DEMO, KB, WORKFLOWS, current, environment
from check_quality import (Audit, REGISTRY, REPORT, REVIEWS, REVIEW_RECORD, audit_content,
                           check_case_links, check_version_review, inspect_text, main, render)


def rules(items):
    return {x.rule for x in items}


class StructureTests(unittest.TestCase):
    def inspect(self, body):
        audit = Audit()
        return inspect_text("example.md", body, audit), audit

    def test_case_links_pin_the_run_and_require_both_directions(self):
        case = dict(file="retry", title="重试", source="Check.cs", entry="retry", topics=["1", "2"])
        run = dict(revision="abcdef0", run_id=12, topics={"4.3.3": {"jobs": [34]}}, cross_cases=[case])
        base = f"https://github.com/{DEMO}"
        text = (f"# 重试\n[操作]({base}/blob/abcdef0/documents/cross-module-regression.md#retry)\n"
                f"[代码]({base}/blob/abcdef0/unity_project/Assets/FrameworkShowcase/Check.cs)\n"
                f"[作业]({base}/actions/runs/12/job/34)")
        page = "cases/retry.md"
        articles = {i: SimpleNamespace(path=i) for i in case["topics"]}
        targets = {"1": {(page, "")}, "2": {(page, "")}, page: {("1", ""), ("2", "")}}
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "cases").mkdir()
            for old, new in (("job/34", "job/35"), ("#retry", "#other"), ("abcdef0", "main")):
                (root / page).write_text(text.replace(old, new), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "登记不符"):
                    check_case_links(root, run, articles, targets)
            (root / page).write_text(text, encoding="utf-8")
            check_case_links(root, run, articles, targets)
            targets["1"].clear()
            with self.assertRaisesRegex(ValueError, "双向链接"):
                check_case_links(root, run, articles, targets)

    def test_fields_accept_multiple_structures_and_exclude_examples(self):
        body = """**适用条件**　多端同时写入
| 方案取舍 | 采用条件 |
|---|---|
| 串行化 | 写入量小 |
## 不适用场景
离线模式
## 验证方法
并发提交同一订单，核对最终余额
"""
        self.assertTrue(self.inspect(body)[0])
        self.assertFalse(self.inspect(body.replace("| 串行化 | 写入量小 |", ""))[0])
        self.assertFalse(self.inspect("```md\n" + body + "```\n")[0])
        self.assertFalse(self.inspect("<!--\n" + body + "-->\n")[0])
        self.assertFalse(self.inspect("[适用条件](#适用条件)\n" + body.partition("\n")[2])[0])

    def test_empty_sections_entries_and_nested_material(self):
        for entry in ("## 更多资料\n<!-- TODO -->\n## 其他\n文字",
                      "## 延伸实践\n- 暂无", "## 参考资料\n|名称|链接|\n|---|---|",
                      "| 配套代码 | 待补充 |", "- 代码示例　[入口]()",
                      "## 参考资料\n[外部资料](#)"):
            with self.subTest(entry=entry):
                self.assertTrue(self.inspect(entry)[1].errors)
        self.assertFalse(self.inspect("## 更多资料\n### 在线资料\n- [链接](demo.md)")[1].errors)

    def test_distinguish_duplicated_rows_from_related_concepts(self):
        row = "| **作用** | 归还句柄。 |\n"
        self.assertIn("duplicate-purpose", rules(self.inspect(row + "| 做什么的 | 归还句柄 |")[1].errors))
        self.assertIn("review-purpose", rules(self.inspect(row + "| 做什么的 | 取消订阅 |")[1].warnings))
        self.assertFalse(self.inspect(row + "\n" + row)[1].errors)
        self.assertFalse(self.inspect("| 作用 | `x` |\n| 作用 | `y` |")[1].errors)

    def test_review_only_hints_ignore_examples(self):
        _, audit = self.inspect("已实测此路径。首选组件 A\n`最流行`\n```\n## 更多资料\n```")
        self.assertEqual([1, 1], [w.line for w in audit.warnings])
        self.assertEqual({"review-advice", "review-run"}, rules(audit.warnings))
        self.assertFalse(audit.errors)


class InventoryTests(unittest.TestCase):
    # Use a historical ID with a logical parent that differs from the filename.
    article = "mds/4.生产/4.1.3.C#.md"
    case = "cases/ref.md"
    source = "docs/工程实践/实验.md"
    body = """## C#
<!-- BEGIN GENERATED:article-nav -->
[首页](../../README.md) › [技术](../2.技术/2.技术.md) › [工具](../2.技术/2.1.工具.md)
<!-- END GENERATED:article-nav -->
## 延伸实践
[案例](../../cases/ref.md) [复核](../../cases/ref.md#证据)
[实操](../../docs/工程实践/实验.md#退出)
"""
    back = "[C#](../../mds/4.生产/4.1.3.C%23.md)"
    record = """## 退出
%s
## 记录
2026-12-20，Windows x64，Unity 6.0，[abcdef0](https://github.com/gonglei007/GameDevMind/blob/%s/run)
| 阶段 | 结果 |
|---|---|
| `smoke` | 首轮失败，复测通过 |
""" % (back, "abcdef01" * 5)

    def write(self, path, text):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.body += """
## 版本复核

**适用版本**　工具 2.1
**替代方案**　保留旧版导出器
**验证边界**　仅检查本地导出
[发行说明](https://example.org/v2)
"""
        self.spec = dict(version="工具 2.1", source="https://example.org/v2", reject=["必定更快"])
        self.write(REVIEWS, json.dumps({"4.1.3": self.spec}))
        self.write("mds/topics/推荐阅读路径.md", "".join(f"## 路径 {c}：说明\n" for c in "ABC"))
        self.write("mds/2.技术/2.技术.md", "## 技术")
        self.write("mds/2.技术/2.1.工具.md", "## 工具")
        self.write(self.article, self.body)
        self.write(self.case, "## 证据\n" + self.back.replace("../../", "../"))
        self.write(self.source, self.record)
        self.write(REGISTRY, json.dumps([dict(
            source=self.source, record="记录", date="2026-12-20", repository=KB, level="example", boundary="样例", version="Unity 6.0", environment="Windows x64",
            revision="abcdef01" * 5, topics={"4.1.3": {"scope": "退出", "stage": "smoke"}})]))

    def test_version_review_rejects_drift_placeholders_and_old_claims(self):
        for invalid in (self.body.replace("2.1", "3.0"), self.body.replace("org/v2", "org/v1"),
                        self.body.replace("仅检查本地导出", "待补"), self.body.replace("替代方案", "建议"),
                        self.body + "必定 更快", self.body + "\n## 版本复核\n"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                check_version_review(invalid, self.spec, [])
        self.write(self.article, self.body + "必定更快")
        self.assertIn("version-review", rules(audit_content(self.root).errors))

    def test_review_credit_is_scoped_to_verified_exercise(self):
        spec = dict(self.spec, exercise="工具兼容")
        proof = dict(kind="ci", source=REVIEW_RECORD, scope="工具兼容")
        for records in ([], [dict(proof, kind="local")], [dict(proof, scope="其他")],
                        [dict(proof, source="其他.md")]):
            with self.assertRaisesRegex(ValueError, "缺少对应"):
                check_version_review(self.body, spec, records)
        check_version_review(self.body, spec, [proof])
        audit = audit_content(self.root)
        self.assertIn("仅核对资料", render(audit, self.root))
        self.assertEqual(len(audit.articles[0].evidence), 1)

    def test_logical_domain_deduplication_and_evidence(self):
        audit = audit_content(self.root)
        self.assertFalse(audit.errors + audit.warnings)
        article, = audit.articles
        self.assertEqual("技术", article.domain)
        self.assertCountEqual([self.case, self.source], article.practice)
        content = render(audit, self.root)
        self.assertIn("首轮失败，复测通过", content)
        self.assertIn("C%23.md", content)
        self.assertIn("| 合计 | 1 | 0 | 1 | 1 |", content)

    def test_case_pair_in_both_directions(self):
        self.write(self.article, self.body.replace("cases/ref.md", "cases/other.md"))
        self.assertIn("missing-return", rules(audit_content(self.root).errors))
        self.write(self.article, self.body)
        self.write(self.case, "正文没有返回链接")
        self.assertEqual({"orphan-case", "missing-return"}, rules(audit_content(self.root).errors))

    def test_wrong_parent_and_alias_review(self):
        self.write(self.article, self.body.replace("2.1.工具.md", "2.技术.md") +
                   "\n[工具](../2.技术/2.技术.md)")
        audit = audit_content(self.root)
        self.assertEqual({"article-nav"}, rules(audit.errors))
        self.assertIn("review-title", rules(audit.warnings))

    def test_unknown_title_is_advisory_but_section_labels_are_free(self):
        self.write(self.article, self.body + "[错名](../2.技术/2.1.工具.md)\n"
                   "[查看步骤](../2.技术/2.1.工具.md#步骤)")
        audit = audit_content(self.root)
        self.assertEqual(["review-title"], [w.rule for w in audit.warnings])
        self.assertFalse(audit.errors)

    def test_empty_code_target(self):
        self.write("code/project/samples/demo/README.md", "## 示例\n待补充")
        self.write(self.article, self.body + "[示例](../../code/project/samples/demo/)")
        self.assertIn("empty-target", rules(audit_content(self.root).errors))

    def test_code_aliases_and_collection_do_not_inflate_examples(self):
        base = "code/samples/network/demo"
        self.write(f"{base}/README.md", "## 步骤\n交替发送短包和长包。")
        self.write("code/samples/network/README.md", "## 网络\n[示例](demo/)")
        self.write(self.article, self.body + "\n".join(
            f"[示例](../../{path})" for path in
            ("code/samples/network/", base + "/", base + "/README.md#步骤")))
        audit = audit_content(self.root)
        self.assertFalse(audit.errors)
        self.assertCountEqual([self.case, self.source, base], audit.articles[0].practice)

    def test_legacy_stub_is_not_a_sample_but_mixed_material_is(self):
        path = "code/project/examples/qa/README.md"
        stub = ("## 管理实践\n对应文章：质量管理\n> 正文已瘦身，示例脚本待补充。\n"
                "> 🚧 代码示例待补充。欢迎贡献！\n")
        self.write(self.article, self.body + f"[示例](../../{path})")
        self.write(path, stub)
        audit = audit_content(self.root)
        self.assertEqual({"empty-target"}, rules(audit.errors))
        self.assertNotIn(str(Path(path).parent.as_posix()), audit.articles[0].practice)
        self.write(path, stub + "对照构建号和失败截图，记录首个失败步骤。\n")
        self.assertFalse(audit_content(self.root).errors)

    def test_ci_job_binding_and_cross_source_totals(self):
        base = "https://github.com/gonglei007/GameDevMind"
        source = "docs/ci.md"
        local, = json.loads((self.root / REGISTRY).read_text(encoding="utf-8"))
        ci = dict(local, kind="ci", run_id=42, source=source, version="Format Check",
                  environment="GitHub Actions",
                  topics={"4.1.3": dict(scope="审计", stage="audit", jobs=[11, 12], job_names=["Linux", "Windows"])})
        self.write("code/test.py", "assert True")
        self.write(WORKFLOWS[KB], "jobs: {audit: {steps: [{run: python code/test.py}]}}")
        ci.update(inputs=["code/test.py"], attempt=1)
        ci["inputs_sha256"] = current(self.root, ci)
        ci["environment_sha256"] = environment(self.root, ci)
        self.write(REGISTRY, json.dumps([local, ci]))
        self.write(self.article, self.body + "[审计](../../docs/ci.md#审计)")
        url = f"{base}/actions/runs/42/job"
        page = (f"## 审计\n{self.back.replace('../../', '../')}\n## 记录\n2026-12-20 GitHub Actions Format Check "
                f"[abcdef0]({base}/blob/{ci['revision']}/.github/workflows/format-check.yml)\n"
                f"| `audit` | 通过 | [Linux]({url}/11) [Windows]({url}/12) |\n")
        self.write(source, page)
        audit = audit_content(self.root)
        self.assertFalse(audit.errors)
        self.assertEqual(2, len(audit.articles[0].evidence))
        report = render(audit, self.root)
        self.assertIn("1 条 CI 证据和 1 条本地历史记录", report)
        self.assertEqual(1, report.split("### 运行证据复测计划")[1].count("| 2027-03-06 | 2027-03-20 |"))
        self.assertIn("| 合计 | 1 | 0 | 1 | 1 |", report)
        self.assertIn("1 篇同时具备两类记录", report)
        for old, new in (("/42/", "/43/"), ("/12)", "/13)"), ("workflows/", "elsewhere/"),
                         ("[Windows]", "\n[Windows]"), ("通过", "未执行")):
            with self.subTest(value=old):
                self.write(source, page.replace(old, new))
                audit = audit_content(self.root)
                self.assertTrue({"run-proof", "run-metadata"} & rules(audit.errors))
                self.assertEqual(["local"], [e["kind"] for e in audit.articles[0].evidence])

    def test_ambiguous_record_is_not_credited(self):
        self.write(self.source, self.record + "\n" + self.record)
        audit = audit_content(self.root)
        self.assertIn("run-metadata", rules(audit.errors))
        self.assertFalse(audit.articles[0].evidence)

    def test_metadata_and_run_proof_are_required(self):
        for value in ("2026-12-20", "Unity 6.0", "Windows x64", "abcdef01" * 5, self.back,
                      "`smoke`", "首轮失败，复测通过"):
            with self.subTest(value=value):
                self.write(self.source, self.record.replace(value, "未执行（环境缺失）"))
                audit = audit_content(self.root)
                self.assertTrue({"run-proof", "run-metadata"} & rules(audit.errors))
                self.assertFalse(audit.articles[0].evidence)
        self.write(self.source, self.record)
        self.write(self.article, self.body.replace("#退出", "#其他"))
        self.assertIn("run-proof", rules(audit_content(self.root).errors))

    def cli(self, *args):
        out = StringIO()
        with patch.object(sys, "argv", ["quality", *args]), redirect_stdout(out):
            status = main(self.root)
        return status, out.getvalue()

    def test_ci_read_only_report_drift_and_nonblocking_summary(self):
        self.assertEqual(0, self.cli("--write")[0])
        path = self.root / REPORT
        data = path.read_bytes()
        self.assertEqual(0, self.cli("--check")[0])
        self.write(self.article, self.body + "官方推荐 <b>请核对</b>\n")
        summary = self.root / "summary.md"
        status, output = self.cli("--check", "--json", "--summary", str(summary))
        self.assertEqual(0, status)
        self.assertEqual("review-advice", json.loads(output)["warnings"][0]["rule"])
        self.assertIn("review-advice", summary.read_text(encoding="utf-8"))
        path.write_bytes(data + b"old")
        status, output = self.cli("--check")
        self.assertEqual(1, status)
        self.assertIn("stale-report", output)
        self.assertEqual(data + b"old", path.read_bytes())
        self.assertEqual(0, self.cli("--write")[0])
        self.assertEqual(data, path.read_bytes())

    def test_unregistered_claim_cannot_overwrite_report(self):
        self.write(REGISTRY, "[]")
        self.write(self.article, self.body + "\n**已运行验证**\n")
        self.write(REPORT, "保留原报告")
        status, output = self.cli("--write")
        self.assertEqual(1, status)
        self.assertIn("unproven-run", output)
        self.assertEqual("保留原报告", (self.root / REPORT).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
