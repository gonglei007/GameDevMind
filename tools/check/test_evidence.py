"""Offline regression tests for provenance, freshness and fail-closed evidence."""
from datetime import date
import json
import unittest
from unittest.mock import patch

import check_evidence_health as health
from evidence import (ANDROID_REPORT, ANDROID_STEP, DEMO, KB, REGISTRY, WORKFLOWS,
                      check_android, check_unity, digest, fingerprint, verify_offline)


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.run_info = dict(repository=KB, revision="a" * 40, run_id=13, kind="ci",
                             date="2026-12-20", attempt=1,
                             topics={"1": {"jobs": [42], "step": "exercise"}})
        self.meta = dict(id=13, head_sha="a" * 40, run_attempt=1, path=WORKFLOWS[KB],
                         repository={"full_name": KB}, status="completed", conclusion="success",
                         run_started_at="2026-12-19T16:01:00Z", updated_at="2026-12-19T16:05:00Z")
        self.job = dict(id=42, run_id=13, run_attempt=1, head_sha="a" * 40,
                        status="completed", conclusion="success", name="validate",
                        steps=[dict(name="exercise", conclusion="success")])

    def test_attempt_and_job_identity(self):
        check = health.validate_jobs
        check(self.run_info, self.meta, {"jobs": [self.job]})
        for field, bad in (("repository", {"full_name": DEMO}), ("run_attempt", 2),
                           ("head_sha", "b" * 40), ("id", 14), ("conclusion", "cancelled"),
                           ("path", "other"), ("updated_at", "2026-12-19T15:50:00Z")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                check(self.run_info, {**self.meta, field: bad}, {"jobs": [self.job]})
        for field, bad in (("run_id", 14), ("id", 99), ("head_sha", "b" * 40), ("run_attempt", 2),
                           ("conclusion", "failure"), ("steps", []),
                           ("steps", [dict(name="exercise", conclusion="skipped")])):
            with self.subTest(field=field), self.assertRaises(ValueError):
                check(self.run_info, self.meta, {"jobs": [{**self.job, field: bad}]})

    def test_expired_is_not_a_failed_test(self):
        a = {"name": "unity-regression-" + self.run_info["revision"], "expired": True}
        for items in ([], [a]):
            self.assertIn("归档", health.artifact_note(self.run_info, {"artifacts": items}))
        a.update(expired=False, id=3, digest="sha256:" + "a" * 64)
        self.run_info["artifact"] = dict(a)
        with self.assertRaisesRegex(ValueError, "ZIP"):
            health.artifact_note(self.run_info, {"artifacts": [{**a, "digest": "different"}]})
        self.assertIn("保留期内", health.artifact_note(self.run_info, {"artifacts": [a]}))

    def test_future_and_old_records(self):
        with self.assertRaises(ValueError):
            health.review(self.run_info, date(2026, 12, 19))
        with patch.object(health, "api", side_effect=[self.meta, {"jobs": [self.job]}]):
            self.assertIn("建议复测", health.review(self.run_info, date(2027, 4, 1)))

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
                    health.demo_health(self.run_info)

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
                       lambda d: d["build"].update(fixtureCount=52), lambda d: d["build"].update(bytes=0),
                       lambda d: d["build"].pop("toluaSha256"),
                       lambda d: d["build"].update(apkSha256="invalid")):
            report = json.loads(raw)
            change(report)
            modified = json.dumps(report).encode()
            with self.assertRaises(ValueError):
                check_android({**run, "android_sha256": digest(modified)}, modified, done)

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
            "hot-release-fallback": ("smoke", 14),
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
