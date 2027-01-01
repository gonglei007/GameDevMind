"""Network-free regression for the main-only retest workflow."""
from copy import deepcopy
from datetime import date
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import yaml

import renew_evidence as retest
from check_quality import ci_runs, depth, independence
from evidence import KB, DEMO, WORKFLOWS, environment_fingerprint

ROOT = Path(__file__).resolve().parents[2]


class EnvironmentTests(unittest.TestCase):
    def test_toolchain_is_scoped_to_consumers(self):
        text = (ROOT / WORKFLOWS[KB]).read_text(encoding="utf-8-sig")
        runs = json.loads((ROOT / retest.REGISTRY).read_text(encoding="utf-8-sig"))
        groups = [r for r in runs if r.get("inputs")]

        def changed(old, new):
            self.assertIn(old, text)
            modified = text.replace(old, new, 1)
            return {Path(r["source"]).stem for r in groups
                    if environment_fingerprint(r["inputs"], modified) != r["environment_sha256"]}

        self.assertEqual(changed("dotnet-version: '10.0.x'", "dotnet-version: '9.0.x'"),
                         {"结算排障验证", "历史技术复核"})
        self.assertEqual(changed("node-version: '22'", "node-version: '24'"),
                         {"结算排障验证", "第二轮历史技术复核"})
        self.assertIn("交易与验收验证", changed("python-version: '3.11'", "python-version: '3.10'"))
        self.assertNotIn("仓库CI验证", changed("runs-on: ubuntu-latest", "runs-on: ubuntu-24.04"))
        self.assertEqual(changed("image: mysql:8.0", "image: mysql:8.4"), {"仓库CI验证"})
        self.assertFalse(changed("name: Run document quality check", "name: New title"))

    def test_coverage_counts_runs_not_jobs_attempts_or_local(self):
        a = dict(repository=KB, kind="ci", run_id=1, attempt=1, level="example")
        b = dict(a, attempt=2, level="component")
        c = dict(a, repository=DEMO, level="unity")
        local = dict(kind="local", level="example")
        items = [SimpleNamespace(path=str(i), evidence=proof) for i, proof in
                 enumerate(([a, a, b, local], [a, c], [local], []))]
        self.assertEqual([depth(t) for t in items], ["component", "unity", "example", None])
        self.assertEqual([len(ci_runs(t)) for t in items], [1, 2, 0, 0])
        result = "\n".join(independence(items))
        self.assertIn("1 篇仅关联一轮，1 篇关联多轮，2 篇没有 CI", result)
        self.assertIn("/GameDevMind/actions/runs/1) | 2 | 1 |", result)

    def test_navigation_and_workflow_contract(self):
        for path in ("mds/阅读说明.md", "mds/topics/推荐阅读路径.md"):
            self.assertIn("[工程专题](", (ROOT / path).read_text(encoding="utf-8-sig"))
        path = ROOT / ".github/workflows/evidence-retest.yml"
        config = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
        self.assertEqual(set(config["on"]), {"schedule", "workflow_dispatch"})
        self.assertEqual(config["on"]["workflow_dispatch"]["inputs"]["preview"]["default"], "true")
        self.assertIn("refs/heads/main", config["jobs"]["retest"]["if"])


class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.today = date(2027, 3, 6)
        self.run = dict(source="docs/a.md", repository=KB, run_id=10, date="2026-12-20",
                        version="Format Check", environment="GitHub Actions", kind="ci",
                        topics={"a": dict(stage="demo-ci", step="exercise", jobs=[11])})
        self.meta = dict(event="workflow_dispatch", head_branch="main", head_sha="abc", id=99,
                         repository={"full_name": KB}, path=WORKFLOWS[KB], status="completed",
                         conclusion="success", run_attempt=1, run_started_at="2027-03-05T16:00:00Z",
                         updated_at="2027-03-05T16:10:00Z")
        self.job = dict(name="Check Markdown Format", id=44, run_id=99, head_sha="abc",
                        run_attempt=1, status="completed", conclusion="success",
                        steps=[dict(name="exercise", conclusion="success")])
        self.page = dict(jobs=[self.job], total_count=1)

    def test_selection_ignores_unity_local_and_fresh(self):
        records = [dict(self.run, repository=DEMO), dict(self.run, kind="local"),
                   dict(self.run, date="2026-12-21")]
        self.assertFalse(retest.select(records, self.today, False))
        self.assertEqual(len(retest.select(records, self.today, True)), 1)
        self.assertEqual(retest.select(records + [self.run], self.today, False), [self.run])
        self.assertEqual(len(retest.select([self.run] * 10, self.today, False)), 3)

    def test_reject_partial_ambiguous_or_wrong_run(self):
        for change in (dict(head_branch="fork"), dict(head_sha="def"), dict(event="pull_request"),
                       dict(conclusion="failure"), dict(run_attempt=2), dict(path="other.yml")):
            with self.assertRaises(ValueError):
                retest.index_jobs({**self.meta, **change}, self.page, "abc")
        for bad in (dict(self.page, total_count=2), dict(total_count=2, jobs=[self.job] * 2),
                    dict(total_count=1, jobs=[dict(self.job, steps=[dict(conclusion="skipped")])])):
            with self.assertRaises(ValueError):
                retest.index_jobs(self.meta, bad, "abc")
        for steps in ([dict(name="other", conclusion="success")], self.job["steps"] * 2):
            page = dict(total_count=1, jobs=[dict(self.job, steps=steps)])
            with self.assertRaises(ValueError):
                retest.bind(deepcopy(self.run), self.meta, page,
                            retest.index_jobs(self.meta, page, "abc"), self.today)

    def test_real_job_mapping_and_marker_replacement(self):
        jobs = retest.index_jobs(self.meta, self.page, "abc")
        retest.bind(self.run, self.meta, self.page, jobs, self.today)
        self.assertEqual(self.run["date"], "2027-03-06")
        self.assertEqual(self.run["topics"]["a"]["jobs"], [44])
        doc = retest.render_record("# 旧记录\n失败背景\n", self.run, {"SDK": "1"})
        self.assertIn("/99/job/44", doc)
        self.assertIn("失败背景", doc)
        self.assertEqual(doc, retest.render_record(doc, self.run, {"SDK": "1"}))
        with self.assertRaises(ValueError):
            retest.render_record(doc + doc, self.run, {})
        with self.assertRaises(ValueError):
            retest.bind(self.run, self.meta, self.page, jobs, self.today)

    def test_job_log_with_terminal_controls_stays_captured(self):
        error = subprocess.CompletedProcess([], 1, b"", b"pass --allow-escape-sequences to output")
        raw = b"unrelated\x1b[0m\n\x1b[32mEVIDENCE_ENVIRONMENT_V1={}\x1b[0m\ncycle collected\n"
        ok = subprocess.CompletedProcess([], 0, raw, b"")
        for replies in ([ok], [error, ok]):
            with patch.object(retest.subprocess, "run", side_effect=replies) as run:
                self.assertEqual(retest.read_job_log(42), "EVIDENCE_ENVIRONMENT_V1={}\ncycle collected")
                self.assertEqual(run.call_count, len(replies))
                self.assertTrue(all(c.kwargs["capture_output"] for c in run.call_args_list))
                if len(replies) == 2:
                    self.assertIn("--allow-escape-sequences", run.call_args.args[0])
        denied = subprocess.CompletedProcess([], 1, b"", b"HTTP 403")
        with patch.object(retest.subprocess, "run", return_value=denied) as run:
            with self.assertRaises(subprocess.CalledProcessError):
                retest.read_job_log(42)
            self.assertEqual(run.call_count, 1)

    def test_tool_versions_must_match_allowlist_and_runtime(self):
        msg = retest.MARKER + json.dumps(dict.fromkeys(retest.KEYS, "11.0.1"))
        runtime = "\n.NET 10.0.16: cycle collected, rooted cycle retained, unsubscribed cycle collected"
        self.assertEqual("10.0.16", retest.versions(msg + runtime)[".NET 回收实验运行时"])
        for bad in (msg, msg + runtime + "\n" + msg, msg.replace("11.0.1", "<img>") + runtime,
                    msg.replace("11.0.1", r"\u001b") + runtime):
            with self.assertRaises(ValueError):
                retest.versions(bad)

    def test_reuse_recovers_dispatch_without_duplicate_commit_or_pr(self):
        api = Mock()
        pr = {"head": {"ref": retest.BRANCH, "sha": "tip", "repo": {"full_name": KB}},
              "base": {"ref": "main"}, "html_url": "https://github.com/pr"}
        api.call.side_effect = [
            {"object": {"sha": "base"}}, [pr], {"object": {"sha": "tip"}},
            {"ahead_by": 1, "behind_by": 0, "files": [{"filename": "docs/a.md", "status": "modified"}]},
            {"commit": {"message": retest.TITLE}, "committer": {"login": "github-actions[bot]"}}]
        state = retest.pending(api, "base", ["docs/a.md"])
        with patch.object(retest, "ensure_ci") as ci:
            self.assertEqual(retest.publish(api, "base", state, {}), pr["html_url"])
            ci.assert_called_once_with(api, "tip", retest.BRANCH)
        self.assertTrue(all(c.args[0] == "GET" for c in api.call.call_args_list))

    def test_refuse_foreign_or_manual_branch(self):
        api = Mock()
        api.call.side_effect = [
            {"object": {"sha": "base"}}, [], {"object": {"sha": "tip"}},
            {"ahead_by": 1, "behind_by": 1, "files": []},
            {"commit": {"message": retest.TITLE}, "committer": {"login": "contributor"}}]
        with self.assertRaisesRegex(ValueError, "人工"):
            retest.pending(api, "base", ["docs/a.md"])

    def test_publish_draft_and_race_guard(self):
        api = Mock()
        state = (None, [], False)
        self.assertIsNone(retest.publish(api, "base", state, {}))
        api.call.assert_not_called()
        responses = [{"tree": {"sha": "tree"}}, {"sha": "updated"}, {"sha": "head"}]
        api.call.side_effect = [*responses, {"object": {"sha": "moved"}}]
        with self.assertRaisesRegex(ValueError, "主线变化"):
            retest.publish(api, "base", state, {"docs/a.md": "a"})
        api.call.side_effect = [*responses, {"object": {"sha": "base"}}, {}, {"html_url": "pr"}]
        with patch.object(retest, "ensure_ci") as ci:
            self.assertEqual(retest.publish(api, "base", state, {"docs/a.md": "a"}), "pr")
            ci.assert_called_once_with(api, "head", retest.BRANCH)
        branch, pull = api.call.call_args_list[-2:]
        self.assertEqual(branch.args[2]["ref"], "refs/heads/" + retest.BRANCH)
        self.assertTrue(pull.args[2]["draft"])
