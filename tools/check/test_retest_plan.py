"""No real PRs, network calls or changes to registered evidence."""
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import yaml

import check_evidence_health as health
from evidence import KB, DEMO, review_dates
import renew_evidence as renew
import retest_plan as plan
import version_sources

ROOT = Path(__file__).resolve().parents[2]


def record(name, topics="a", day="2026-12-20", number=1, repo=KB):
    return dict(kind="ci", repository=repo, run_id=number, date=day, source=f"docs/{name}.md",
                topics=list(topics), status="ok", due_on=review_dates(day)[1].isoformat(),
                revision="a" * 40, attempt=1, note="checked")


class CalendarTests(TestCase):
    def test_same_day_multiple_runs_and_alternatives(self):
        records = [record("a", "ab"), record("b", "bc"), record("c", "ac", repo=DEMO),
                   record("d", "cd", "2026-12-22", 2), dict(record("local"), kind="local")]
        first, last = plan.concentration(records)
        self.assertEqual((3, 2, ["a", "b", "c"]), (first["groups"], first["runs"], first["topics"]))
        self.assertEqual(["docs/c.md"], first["manual"])
        self.assertEqual(["a", "b"], first["isolated"])
        self.assertEqual(["d"], last["isolated"])
        self.assertEqual(list("abcd"), last["cumulative"])
        self.assertEqual(["2027-02-18", "2027-03-06", "2027-03-13", "2027-03-20"],
                         [first[k] for k in ("prepare", "warn", "urgent", "due")])

    def test_plan_agrees_with_actual_daily_selection_and_late_approval(self):
        rows = [record(str(n)) for n in reversed(range(10))]
        rows += [record("later", day="2026-12-23"), record("unity", repo=DEMO),
                 dict(record("history"), kind="local")]
        slots = plan.batches(rows)
        self.assertEqual([3, 3, 3, 2], [len(b["sources"]) for b in slots])
        self.assertEqual("2027-03-09", slots[-1]["day"])
        self.assertTrue(plan.batches(rows, date(2027, 3, 17))[-1]["late"])
        self.assertFalse(plan.batches(rows, date(2027, 3, 16))[-1]["late"])
        for slot in slots:
            selected = renew.select(rows, date.fromisoformat(slot["day"]), False)
            self.assertEqual(slot["sources"], [r["source"] for r in selected])
            rows = [r for r in rows if r not in selected]
        self.assertEqual([], plan.batches(rows))

    def test_unverified_alternative_cannot_mask_concentration(self):
        ok = record("ok")
        error = dict(record("other", day="2026-12-22"), status="error")
        now = datetime(2027, 3, 10, tzinfo=timezone.utc)
        report = health.summarize([ok, error], now, True)
        self.assertTrue(report["failed"])
        self.assertEqual(["a"], report["concentration"][0]["isolated"])
        self.assertEqual("2027-03-10", report["plan"][0]["day"])
        self.assertIn("复核 other", health.summary(report))

    def test_manual_followup_is_distinct_from_runtime_failure(self):
        now = datetime(2027, 3, 13, tzinfo=timezone.utc)
        rows = [dict(record("demo", repo=DEMO), status="urgent"), record("normal")]
        report = health.summarize(rows, now, True)
        specs = {"2.1.6": {"source": "https://www.unrealengine.com/"}}
        with patch.object(version_sources, "fetch", return_value="HTTP 403"):
            _, report["source_warnings"], _ = version_sources.review(specs, now.date())
        self.assertIn("HTTP 403", health.summary(report))
        self.assertIn("单独复核 Unity", health.summary(report))
        self.assertFalse(report["failed"])
        self.assertEqual(["a"], report["covered_topics"])

    def test_advance_clock_without_refresh_does_not_grant_extra_coverage(self):
        due = date(2027, 3, 20)
        self.assertEqual("ok", plan.stage(31))
        for left, state in [(30, "prepare"), (14, "warning"), (7, "urgent"), (0, "overdue")]:
            self.assertEqual(state, plan.stage(left))
            self.assertEqual(left <= 14, bool(renew.select([record("a")], due-timedelta(days=left), False)))


class WorkspaceTests(TestCase):
    def test_workflow_imports_in_clean_checkout_and_rejects_dirty_files(self):
        workflow = yaml.load((ROOT / ".github/workflows/evidence-retest.yml").read_text(encoding="utf8"),
                             Loader=yaml.BaseLoader)
        job = workflow["jobs"]["retest"]
        self.assertEqual("1", job["env"]["PYTHONDONTWRITEBYTECODE"])
        env = dict(os.environ, GITHUB_REPOSITORY=KB, GITHUB_REF="refs/heads/main", GITHUB_ACTIONS="true")
        env.pop("PYTHONPYCACHEPREFIX", None)
        env.update(job["env"])
        with TemporaryDirectory() as tmp:
            files = list((ROOT / "tools/check").glob("*.py"))
            for module in ("settlement_recovery", "weak_network"):
                files.extend((ROOT / "code/gamedevmind/3.研发能力").glob(f"3.2.*/{module}/*.py"))
            for path in files:
                copy = Path(tmp) / path.relative_to(ROOT)
                copy.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, copy)
            for cmd in (["init", "-q"], ["add", "-f", "."],
                        ["-c", "user.name=test", "-c", "user.email=test@example.invalid",
                         "-c", "commit.gpgsign=false", "commit", "-qm", "fixture"]):
                subprocess.run(["git", "-c", "core.autocrlf=false", *cmd], cwd=tmp, env=env,
                               check=True, capture_output=True)
            command = [sys.executable, "-c", "import sys; sys.path.insert(0,'tools/check'); "
                       "import check_quality, renew_evidence; renew_evidence.check_workspace()"]
            def check():
                return subprocess.run(command, cwd=tmp, env=env, capture_output=True)
            clean = check()
            self.assertEqual(0, clean.returncode, clean.stderr)
            self.assertFalse(list(Path(tmp).rglob("*.pyc")))
            dirty = Path(tmp) / "manual-edit.md"
            dirty.write_text("keep", encoding="utf8")
            result = check()
            self.assertNotEqual(0, result.returncode)
            self.assertIn(b"manual-edit.md", result.stdout)
            self.assertEqual("keep", dirty.read_text(encoding="utf8"))

    def test_idle_apply_never_dispatches_or_creates_pr(self):
        future = record("future", day=date.today().isoformat())
        with patch.object(renew, "check_workspace"), patch.object(renew, "git", return_value="head"), \
                patch.object(Path, "read_text", return_value=json.dumps([future])), \
                patch.object(sys, "argv", ["renew", "--apply"]), patch.object(renew, "dispatch") as dispatch, \
                patch.object(renew, "GitHub") as client:
            self.assertIn("没有临期", renew.main())
            dispatch.assert_not_called()
            client.assert_not_called()
