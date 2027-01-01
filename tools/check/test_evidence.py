"""Offline regression tests for provenance, freshness and fail-closed evidence."""
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import json
import unittest
from unittest.mock import patch

import yaml

import check_evidence_health as health
from evidence import (ANDROID_REPORT, ANDROID_STEP, DEMO, KB, REGISTRY, WORKFLOWS,
                      check_android, check_unity, digest, fingerprint, verify_offline)


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.run_info = dict(source="docs/test.md", record="audit", inputs_sha256="bound", environment_sha256="env",
                             repository=KB, revision="a" * 40, run_id=13, kind="ci",
                             date="2026-12-20", attempt=1,
                             topics={"1": {"jobs": [42], "step": "exercise"}})
        mock_env = patch.object(health, "environment", return_value="env")
        self.env = mock_env.start()
        self.addCleanup(mock_env.stop)
        self.meta = dict(id=13, head_sha="a" * 40, run_attempt=1, path=WORKFLOWS[KB],
                         repository={"full_name": KB}, status="completed", conclusion="success",
                         run_started_at="2026-12-19T16:01:00Z", updated_at="2026-12-19T16:05:00Z")
        self.job = dict(id=42, run_id=13, run_attempt=1, head_sha="a" * 40,
                        status="completed", conclusion="success", name="Check Markdown Format",
                        steps=[dict(name="exercise", conclusion="success")])

    def test_attempt_and_job_identity(self):
        check = health.validate_jobs
        check(self.run_info, self.meta, {"jobs": [self.job]})
        for jobs in ({"total_count": 2, "jobs": [self.job]}, {"jobs": [self.job, self.job]}):
            with self.assertRaisesRegex(ValueError, "作业列表"):
                check(self.run_info, self.meta, jobs)
        for field, bad in (("repository", {"full_name": DEMO}), ("run_attempt", 2),
                           ("head_sha", "b" * 40), ("id", 14), ("conclusion", "cancelled"),
                           ("path", "other"), ("updated_at", "2026-12-19T15:50:00Z")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                check(self.run_info, {**self.meta, field: bad}, {"jobs": [self.job]})
        for field, bad in (("name", "wrong test"), ("run_id", 14), ("id", 99), ("head_sha", "b" * 40), ("run_attempt", 2),
                           ("conclusion", "failure"), ("steps", []),
                           ("steps", [dict(name="exercise", conclusion="skipped")])):
            with self.subTest(field=field), self.assertRaises(ValueError):
                check(self.run_info, self.meta, {"jobs": [{**self.job, field: bad}]})

    def inspect_at(self, now):
        with patch.object(health, "current", return_value="bound"), \
                patch.object(health, "api", side_effect=[self.meta, {"jobs": [self.job]}]):
            return health.inspect(self.run_info, now, False)

    def test_history_cannot_hide_environment_drift(self):
        for values in (["bad"], ["env", "bad"]):
            self.env.side_effect = values
            with patch.object(health, "historical", return_value="bound"), \
                    patch.object(health, "current", return_value="bound"), patch.object(health, "api") as api:
                row = health.inspect(self.run_info, datetime(2026, 12, 21, tzinfo=timezone.utc), True)
                self.assertEqual(row["status"], "error")
                self.assertIn("工具链", row["note"])
                api.assert_not_called()

    def test_warning_due_and_timezone(self):
        # Dec 20 + 90 calendar days = Mar 20 at midnight in UTC+8.
        due = datetime(2027, 3, 19, 16, tzinfo=timezone.utc)
        for left, status in ((31, "ok"), (30, "prepare"), (15, "prepare"),
                             (14, "warning"), (8, "warning"), (7, "urgent"), (1, "urgent"),
                             (0, "overdue"), (-1, "overdue")):
            with self.subTest(left=left):
                row = self.inspect_at(due - timedelta(days=left))
                self.assertEqual((status, left, "2027-03-06", "2027-03-20"),
                                 (row["status"], row["days_left"], row["warn_on"], row["due_on"]))
                self.assertEqual(left <= 0, health.summarize([row], due, False)["failed"])
                self.assertEqual(left <= 30, bool(health.annotation(row)))
        self.assertEqual("urgent", self.inspect_at(due - timedelta(seconds=1))["status"])
        self.assertEqual("error", self.inspect_at(datetime(2026, 12, 19, tzinfo=timezone.utc))["status"])

    def test_local_history_never_renews_expired_ci(self):
        now = datetime(2027, 4, 1, tzinfo=timezone.utc)
        local = health.inspect(dict(self.run_info, kind="local"), now, True)
        self.assertEqual("reminder", local["status"])
        self.assertNotIn("due_on", local)
        with self.assertRaises(ValueError):
            health.summarize([local], now, True)
        report = health.summarize([self.inspect_at(now), local], now, False)
        self.assertEqual(["1"], report["uncovered_topics"])
        self.assertTrue(report["failed"])

    def test_failed_attempt_is_not_hidden_by_fresh_coverage(self):
        now = datetime(2026, 12, 30, tzinfo=timezone.utc)
        good = self.inspect_at(now)
        for changed in ("history", "current", "api"):
            with patch.object(health, "historical", return_value="bad" if changed == "history" else "bound"), \
                    patch.object(health, "current", return_value="bad" if changed == "current" else "bound"), \
                    patch.object(health, "api", side_effect=ValueError("unavailable%\n::error::oops")):
                failed = health.inspect(self.run_info, now, True)
                self.assertEqual("error", failed["status"])
                self.assertIn({"history": "指纹", "current": "当前输入", "api": "unavailable"}[changed],
                              failed["note"])
                self.assertNotIn("\n", health.annotation(failed))
                self.assertEqual("2027-03-20", failed["due_on"])
                report = health.summarize([good, dict(failed, topics=["1", "2"])], now, True)
                self.assertEqual(["1"], report["covered_topics"])
                self.assertEqual(["1", "2"], report["affected_topics"])
                self.assertEqual(["2"], report["uncovered_topics"])
                self.assertTrue(report["failed"])

    def test_download_window_independent_of_retest(self):
        now = datetime(2026, 12, 21, tzinfo=timezone.utc)
        artifact = {"name": "unity-regression-" + self.run_info["revision"], "expired": False,
                    "id": 3, "digest": "sha256:" + "a" * 64, "expires_at": "2026-12-28T00:00:00Z"}
        self.run_info["artifact"] = dict(artifact)

        def check(*items):
            return health.artifact_state(self.run_info, {"artifacts": items}, now)

        for result, state in ((check(), "missing"), (check(artifact), "warning"),
                              (check(dict(artifact, expired=True)), "expired"),
                              (check(dict(artifact, expires_at=now.isoformat())), "expired"),
                              (check(dict(artifact, expires_at="2026-12-28T08:00:01+08:00")), "available")):
            row = dict(self.inspect_at(now), artifact=result)
            self.assertEqual(state, result["state"])
            self.assertEqual(state != "available", bool(health.annotation(row)))
            self.assertFalse(health.summarize([row], now, False)["failed"])
        with self.assertRaisesRegex(ValueError, "产物列表"):
            health.artifact_state(self.run_info, {"total_count": 1, "artifacts": []}, now)
        for items in ([dict(artifact, digest="different")], [dict(artifact, expired=True, id=4)],
                      [artifact, artifact], [dict(artifact, expires_at="2026-12-28")]):
            with self.assertRaises(ValueError):
                check(*items)

    def test_retry_selects_exact_artifact_among_same_named_diagnostics(self):
        now = datetime(2026, 12, 21, tzinfo=timezone.utc)
        run = dict(self.run_info, attempt=3, artifact={"id": 9, "digest": "sha256:" + "a" * 64})
        selected = dict(run["artifact"], name="unity-regression-" + run["revision"],
                        expired=False, expires_at="2027-01-01T00:00:00Z")
        failed = dict(selected, id=5, expired=True, digest="sha256:" + "b" * 64)
        for items in ([failed, selected], [selected, failed]):
            result = health.artifact_state(run, {"artifacts": items}, now)
            self.assertEqual(result["state"], "available")
        for items in ([failed], [failed, failed, selected], [failed, dict(selected, digest=failed["digest"])]):
            with self.assertRaises(ValueError):
                health.artifact_state(run, {"artifacts": items}, now)

    def test_failed_cli_writes_summary_annotations_and_json(self):
        now = datetime(2027, 3, 20, tzinfo=timezone.utc)
        row = self.inspect_at(now)
        output = StringIO()
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / REGISTRY).parent.mkdir(parents=True)
            (root / REGISTRY).write_text("[{}]", encoding="utf-8")
            dest = root / "checks" / "health.json"
            step = root / "summary.md"
            with patch.object(health, "ROOT", root), patch.object(health, "inspect", return_value=row), \
                    patch.dict(os.environ, GITHUB_STEP_SUMMARY=str(step)), redirect_stdout(output), \
                    patch.object(sys, "argv", ["health", "--history", "--json-out", str(dest)]):
                self.assertEqual(1, health.main())
            data = json.loads(dest.read_text(encoding="utf-8"))
            self.assertTrue(data["failed"])
            self.assertEqual(1, data["counts"]["overdue"])
            self.assertIn("::error::", output.getvalue())
            self.assertIn("到期未复测", step.read_text(encoding="utf-8"))

    def test_health_workflow_is_read_only_and_runs_on_main(self):
        raw = (health.ROOT / ".github/workflows/evidence-health.yml").read_text(encoding="utf-8")
        workflow = yaml.load(raw, Loader=yaml.BaseLoader)
        events = workflow["on"]
        self.assertEqual({"schedule", "workflow_dispatch", "push"}, set(events))
        self.assertEqual(["main"], events["push"]["branches"])
        self.assertEqual("23 2 * * *", events["schedule"][0]["cron"])
        self.assertEqual({"actions": "read", "contents": "read"}, workflow["permissions"])
        job = workflow["jobs"]["audit"]
        self.assertEqual("github.ref == 'refs/heads/main'", job["if"])
        self.assertEqual("0", job["steps"][0]["with"]["fetch-depth"])
        online, = [step for step in job["steps"] if "GH_TOKEN" in step.get("env", {})]
        self.assertIn("check_evidence_health.py --history --json-out evidence-health.json", online["run"])
        upload, = [step for step in job["steps"] if step.get("uses", "").startswith("actions/upload-artifact@")]
        self.assertEqual("evidence-health.json", upload["with"]["path"])
        self.assertIn("!cancelled()", upload["if"])

    def test_only_local_retest_does_not_fail_check(self):
        now = datetime(2026, 12, 30, tzinfo=timezone.utc)
        local = health.inspect(dict(self.run_info, kind="local", date="2026-10-01"), now, True)
        report = health.summarize([self.inspect_at(now), local], now, False)
        self.assertFalse(report["failed"])
        self.assertEqual(1, report["counts"]["reminder"])
        self.assertTrue(health.annotation(local).startswith("::warning::"))

    def test_inputs_are_bound_to_tests_and_commands(self):
        paths = ["code/sample"]
        files = {"code/sample/run.py": b"x\n", "code/sample/test.py": b"y\n"}
        yml = "jobs: {ci: {steps: [{run: python code/sample/test.py}]}}"
        expected = fingerprint(paths, files, yml)
        for path in files:
            self.assertNotEqual(expected, fingerprint(paths, {**files, path: b"changed"}, yml))
            self.assertEqual(expected, fingerprint(paths, {**files, path: files[path].replace(b"\n", b"\r\n")}, yml))
        self.assertNotEqual(expected, fingerprint(paths, files, yml.replace("python", "echo")))
        with self.assertRaises(ValueError):
            fingerprint(paths, files, yml.replace("code/sample", "code/other"))

    def test_pinned_contract_cannot_drop_only_player_requirement(self):
        case = dict(file="session", stage="startup", prefix="Recovery ", required=["Recovery logout"])
        stages = [{"name": target + "-startup", "reports": [{"required": ["other", "Recovery logout"]}]}
                  for target in ("editor", "player")]
        health.compare_case_contract([case], {"stages": stages})
        stages[1]["reports"][0]["required"].pop()
        with self.assertRaisesRegex(ValueError, "player-startup"):
            health.compare_case_contract([case], {"stages": stages})

    def test_demo_changes(self):
        for files in ([{"filename": "ci/unity-regression.json"}],
                      [{"filename": "doc", "previous_filename": "unity_project/Assets/Player.cs"}],
                      [{"filename": "doc"}] * 300):
            with patch.object(health, "api", side_effect=[{"sha": "new"}, {"status": "ahead", "files": files}]):
                with self.assertRaisesRegex(ValueError, "重跑"):
                    health.demo_health(self.run_info, datetime.now(timezone.utc))

    def test_published_cross_case_counts(self):
        runs = json.loads((health.ROOT / REGISTRY).read_text(encoding="utf-8-sig"))
        demo, = (r for r in runs if r["repository"] == DEMO and r.get("kind") == "ci")
        text = (health.ROOT / demo["source"]).read_text(encoding="utf-8-sig")
        section = text.split("## 跨模块综合案例", 1)[1].split("### ", 1)[0]
        total = 0
        for case in demo["cross_cases"]:
            count = len(case["required"])
            total += count
            self.assertIn(f"{case['stage']} · `{case['prefix'].strip()}` {count} 条", section)
        self.assertIn(f"每端的 {total} 条都已包含在启动和冒烟结果中", section)

    def test_android_build_is_not_device_evidence(self):
        runs = json.loads((health.ROOT / REGISTRY).read_text(encoding="utf-8-sig"))
        run, = [r for r in runs if r["repository"] == DEMO and r.get("kind") == "ci"]
        raw = (health.ROOT / ANDROID_REPORT).read_bytes()
        desktop = json.loads((health.ROOT / ANDROID_REPORT.with_name("Unity-Demo.json")).read_bytes())
        done = desktop["stages"][-1]["finishedUtc"]
        self.assertEqual(check_android(run, raw, done)["fixtureCount"], run["android_fixtures"])
        with self.assertRaisesRegex(ValueError, "摘要"):
            check_android(run, raw + b" ", done)
        for change in (lambda d: d.update(commit="a" * 40), lambda d: d.update(finishedUtc=done),
                       lambda d: d["deviceRun"].update(result="Passed"),
                       lambda d: d["build"].update(signatureVerified=False),
                       lambda d: d["build"].update(abi="x86"), lambda d: d["build"].update(backend="Mono"),
                       lambda d: d["build"].update(fixtureCount=83), lambda d: d["build"].update(bytes=0),
                       lambda d: d["build"].pop("toluaSha256"),
                       lambda d: d["build"].pop("rewardGuardSha256"),
                       lambda d: d["build"].update(rewardGuardSha256="invalid"),
                       lambda d: d["build"].update(apkSha256="invalid")):
            report = json.loads(raw)
            change(report)
            modified = json.dumps(report).encode()
            with self.assertRaises(ValueError):
                check_android({**run, "android_sha256": digest(modified)}, modified, done)

    def test_each_player_step_requires_one_success_on_android_job(self):
        from journey_evidence import COROUTINE_STEP
        from delivery_evidence import STEP as DELIVERY
        from candidate_evidence import STEP as CANDIDATE
        from boot_evidence import STEP as BOOT
        from rename_evidence import STEP as RENAME
        from scope_evidence import STEP as SCOPES
        from import_evidence import STEP as IMPORT
        from middleware_evidence import STEP as MIDDLEWARE
        from lease_evidence import STEP as LEASES
        from lifecycle_evidence import STEP as LIFE
        from audio_evidence import STEP as AUDIO
        from motion_evidence import STEP as MOTION
        from pursuit_evidence import STEP as PURSUIT
        from receipt_evidence import STEP as SETTLE
        from player_performance import STEP
        probes = {"3.1.3": STEP, "3.2.5": SETTLE, "3.3.1": MOTION, "3.3.4": PURSUIT, "2.1.4": AUDIO,
                  "4.1.3": LIFE, "4.1.4": LEASES, "3.1.7": MIDDLEWARE, "4.2.2": IMPORT, "4.3.1": SCOPES,
                  "4.2.1": RENAME, "4.1.1": DELIVERY, "4.1.2": CANDIDATE, "3.1.1": BOOT}
        run = dict(self.run_info, repository=DEMO, coroutine_sha256="a"*64, topics={
            topic: {"jobs": [42], "step": name} for topic, name in probes.items()})
        meta = dict(self.meta, repository={"full_name": DEMO}, path=WORKFLOWS[DEMO])
        android = {"name": ANDROID_STEP, "conclusion": "success"}

        def validate(*extra):
            job = dict(self.job, name="Unity Regression", steps=[android, *extra])
            health.validate_jobs(run, meta, {"jobs": [job]})

        steps = [{"name": name, "conclusion": "success"} for name in [*probes.values(), COROUTINE_STEP]]
        validate(*steps)
        for target in steps:
            base = [s for s in steps if s != target]
            for extra in [[], [dict(target, conclusion="skipped")], [dict(target, conclusion="failure")], [target, target]]:
                with self.assertRaisesRegex(ValueError, "测试步骤"):
                    validate(*base, *extra)

    def test_android_step_must_run_on_the_same_job(self):
        run = dict(self.run_info, repository=DEMO, topics={"4.3.3": {"jobs": [42]}})
        meta = dict(self.meta, repository={"full_name": DEMO}, path=WORKFLOWS[DEMO])
        job = dict(self.job, name="Unity Regression")
        step = {"name": ANDROID_STEP, "conclusion": "success"}
        health.validate_jobs(run, meta, {"jobs": [dict(job, steps=[step])]})
        for steps in ([], [dict(step, conclusion="skipped")], [dict(step, conclusion="failure")], [step, step]):
            with self.assertRaisesRegex(ValueError, "Android"):
                health.validate_jobs(run, meta, {"jobs": [dict(job, steps=steps)]})

    def test_cross_cases_require_both_reports_and_exact_contract(self):
        runs = json.loads((health.ROOT / REGISTRY).read_text(encoding="utf-8-sig"))
        run, = [r for r in runs if r["repository"] == DEMO and r.get("kind") == "ci"]
        raw = (health.ROOT / ANDROID_REPORT.with_name("Unity-Demo.json")).read_bytes()
        cases = run["cross_cases"]
        self.assertEqual({c["file"]: (c["stage"], len(c["required"])) for c in cases}, {
            "reconnect-session-boundary": ("startup", 8),
            "refresh-replay-boundary": ("startup", 10),
            "hot-release-fallback": ("smoke", 109),
        })
        for invalid in ([], cases + [cases[0]], [{**cases[0], "topics": ["missing"]}],
                        [{**cases[0], "modules": ["one"]}], [{**cases[0], "stage": "unknown"}]):
            with self.assertRaisesRegex(ValueError, "跨模块案例"):
                check_unity({**run, "cross_cases": invalid}, raw)
        for case in cases:
            for target in ("editor-", "player-"):
                for field in ("requiredEvidence", "assertions"):
                    data = json.loads(raw)
                    name = target + case["stage"]
                    report = next(s for s in data["stages"] if s["name"] == name)["reports"][0]
                    values = report[field]
                    label = case["required"][0]
                    index = values.index(("PASS: " if field == "assertions" else "") + label)
                    # Preserve the total and recompute the archive digest, as in a faulty re-export.
                    if field == "requiredEvidence":
                        values[index] += " skipped"
                    else:
                        values[index] = "PASS: " + case["required"][1]
                    bad = json.dumps(data).encode()
                    with self.subTest(case=case["file"], name=name, field=field):
                        with self.assertRaisesRegex(ValueError, "跨模块案例|断言或文件"):
                            check_unity({**run, "results_sha256": digest(bad)}, bad)

    def test_unity_archive(self):
        records = json.loads((health.ROOT / REGISTRY).read_text(encoding="utf-8-sig"))
        run, = [r for r in records if r["repository"] == DEMO and r.get("kind") == "ci"]
        p = health.ROOT / "docs/工程实践/验证记录/Unity-Demo.json"
        raw = p.read_bytes()
        counts = check_unity(run, raw)
        self.assertEqual(len(counts), 11)
        self.assertIn("两轮", counts["editor-lifecycle"])
        with self.assertRaises(ValueError):
            check_unity(run, raw + b" ")
        with self.assertRaisesRegex(ValueError, "断言或文件"):
            check_unity({**run, "topics": {"1": {"stage": "editor-smoke", "witness": "PASS: unrelated"}}}, raw)
        with self.assertRaises(ValueError):
            verify_offline(health.ROOT, run, run["date"], {**counts, "editor-smoke": "1 项"})
        for change in (lambda s: s.pop(), lambda s: s[4]["reports"].pop(1),
                       lambda s: s[1]["reports"][0].update(skipped=1), lambda s: s[2].update(exitCode=1)):
            data = json.loads(raw)
            change(data["stages"])
            bad = json.dumps(data).encode()
            with self.assertRaises(ValueError):
                check_unity({**run, "results_sha256": digest(bad)}, bad)
