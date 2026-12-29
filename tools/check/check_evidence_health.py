"""Read-only evidence health check against GitHub. Never run PR code with credentials."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import time

import journey_evidence as journey
import middleware_evidence as middleware
import scope_evidence as scopes
import retest_plan as plan
import version_sources
import unity_archive
from player_performance import REPORTS
from evidence import (ANDROID_STEP, ARTIFACT_WARNING_DAYS, DEMO, KB, REGISTRY, RETEST_DAYS,
                      WORKFLOWS, current, digest, environment, historical, job_names, review_dates)

ROOT = Path(__file__).resolve().parents[2]
DOCS = "gonglei007/GGFramework-Docs"
CHINA = timezone(timedelta(hours=8))


def api(path):
    for n in range(3):
        result = subprocess.run(["gh", "api", "--hostname", "github.com", "repos/" + path],
                                capture_output=True, timeout=60)
        if not result.returncode:
            return json.loads(result.stdout)
        if n < 2:
            time.sleep(2 ** n)
    raise ValueError("无法核对 " + path + "，请检查权限、限流或记录是否已清理")


def validate_jobs(run, attempt, jobs):
    if (attempt["id"] != run["run_id"] or attempt["repository"]["full_name"] != run["repository"]
            or attempt["run_attempt"] != run["attempt"] or attempt["head_sha"] != run["revision"]
            or attempt["path"] != WORKFLOWS[run["repository"]] or attempt["status"] != "completed"
            or attempt["conclusion"] != "success"):
        raise ValueError("仓库、工作流、提交、尝试或结论不一致")
    start = datetime.fromisoformat(attempt["run_started_at"].replace("Z", "+00:00"))
    end = datetime.fromisoformat(attempt["updated_at"].replace("Z", "+00:00"))
    if not start.astimezone(CHINA).date() <= date.fromisoformat(run["date"]) <= end.astimezone(CHINA).date():
        raise ValueError("登记日期不在作业区间内")
    lookup = {job["id"]: job for job in jobs["jobs"]}
    if len(lookup) != jobs.get("total_count", len(jobs["jobs"])):
        raise ValueError("作业列表不完整或重复")
    for ident, topic in run["topics"].items():
        expected = ["Unity Regression"] if run["repository"] == DEMO else job_names(topic)
        for number, name in zip(topic["jobs"], expected, strict=True):
            job = lookup.get(number)
            if (not job or job["run_id"] != run["run_id"] or job["run_attempt"] != run["attempt"]
                    or job["head_sha"] != run["revision"] or job["conclusion"] != "success"
                    or job["status"] != "completed" or job["name"] != name):
                raise ValueError(f"{ident} 作业 {number} 缺失、失败或与提交不符")
            if run["repository"] == DEMO:
                if "coroutine_sha256" in run and [s["conclusion"] for s in job["steps"]
                                                  if s["name"] == journey.COROUTINE_STEP] != ["success"]:
                    raise ValueError("缺少通过的协程回退测试步骤")
                matches = [s for s in job["steps"] if s["name"] == ANDROID_STEP]
                if len(matches) != 1 or matches[0]["conclusion"] != "success":
                    raise ValueError("缺少通过的 Android 构建检查")
            if "step" in topic and [s["conclusion"] for s in job["steps"]
                                    if s["name"] == topic["step"]] != ["success"]:
                raise ValueError(f"{ident} 缺少通过的测试步骤 {topic['step']}")


def artifact_state(run, response, now):
    """The download window and the validity of the test result are independent."""
    name = "unity-regression-" + run["revision"]
    matches = [item for item in response["artifacts"] if item["name"] == name]
    if response.get("total_count", len(response["artifacts"])) != len(response["artifacts"]):
        raise ValueError("产物列表不完整")
    if not matches:
        return {"state": "missing", "note": "Actions 产物不可用"}
    # A failed attempt can publish diagnostics under the same commit-based name.
    if len(matches) > run["attempt"] or len({m["id"] for m in matches}) != len(matches):
        raise ValueError("Actions 同名产物超过尝试次数或标识重复")
    pinned = [m for m in matches if m["id"] == run["artifact"]["id"]]
    if len(pinned) != 1 or pinned[0]["digest"] != run["artifact"]["digest"]:
        raise ValueError("Actions 产物标识或 ZIP 摘要有误")
    item = pinned[0]
    expires = datetime.fromisoformat(item["expires_at"].replace("Z", "+00:00"))
    if expires.tzinfo is None or type(item["expired"]) is not bool:
        raise ValueError("Actions 产物缺少明确时区或过期状态")
    remaining = expires - now
    if item["expired"] or remaining <= timedelta(0):
        state, note = "expired", "Actions 产物已过期"
    elif remaining <= timedelta(days=ARTIFACT_WARNING_DAYS):
        state, note = "warning", "下载即将过期，请核对仓内归档"
    else:
        state, note = "available", "产物摘要一致，仍在保留期内"
    return {"state": state, "expires_at": expires.isoformat(),
            "note": f"{note}（截止 {expires.astimezone(CHINA):%Y-%m-%d %H:%M:%S}）"}


def contents(repo, path, ref):
    data = api(f"{repo}/contents/{path}?ref={ref}")
    return base64.b64decode(data["content"]).replace(b"\r\n", b"\n")


def compare_case_contract(cases, contract):
    """Ensure both remote suites require the checks registered in the knowledge base."""
    stages = {stage["name"]: stage for stage in contract["stages"]}
    for case in cases:
        for target in ("editor-", "player-"):
            name = target + case["stage"]
            report, = stages[name]["reports"]
            required = [value for value in report["required"] if value.startswith(case["prefix"])]
            if sorted(required) != sorted(case["required"]):
                raise ValueError(f"远端契约与案例断言不一致 {case['file']} {name}")


def demo_health(run, now):
    revision = run["revision"]
    main = api(f"{DEMO}/commits/main")["sha"]
    if main != revision:
        comparison = api(f"{DEMO}/compare/{revision}...{main}")
        relevant = ("unity_project/", "ci/", "tools/ci/", WORKFLOWS[DEMO])
        if (comparison["status"] != "ahead" or len(comparison["files"]) >= 300
                or any(f.get(k, "").startswith(relevant) for f in comparison["files"]
                       for k in ("filename", "previous_filename"))):
            raise ValueError("Demo 主线运行输入有变或无法完整比较，需要重跑")
    for key, path in (("lock_sha256", "unity_project/Packages/packages-lock.json"),
                      ("contract_sha256", "ci/unity-regression.json")):
        raw = contents(DEMO, path, revision)
        if digest(raw) != run[key]:
            raise ValueError("固定提交与登记摘要不一致 " + path)
        if key == "lock_sha256":
            lock = json.loads(raw)
            middleware.check_lock(lock)
            scopes.check_lock(lock)
        if key == "contract_sha256":
            contract = json.loads(raw)
            compare_case_contract(run["cross_cases"], contract)
            desktop = json.loads((ROOT / journey.DESKTOP).read_bytes())
            journey.compare_contract(desktop, contract)
            scopes.check_shop(desktop, contract)
    snapshot = json.loads(contents(DOCS, "architecture/demo-dependencies.json", "main"))
    if snapshot["lockSha256"] != run["lock_sha256"]:
        raise ValueError("Docs 锁快照与回归输入不一致")
    response = api(f"{DEMO}/actions/runs/{run['run_id']}/artifacts?per_page=100")
    return archive_health(run, response, now)


def archive_health(run, response, now):
    remote = artifact_state(run, response, now)
    remote["archive"] = unity_archive.verify(ROOT, run, REPORTS)
    remote["note"] += "；仓内原始 ZIP 和逐文件摘要校验通过"
    return remote


def inspect(run, now, history):
    """Keep the due date visible even when a remote dependency is unavailable."""
    today = now.astimezone(CHINA).date()
    kind = run.get("kind", "local")
    if kind not in ("ci", "local") or run["repository"] not in WORKFLOWS:
        raise ValueError("未知记录类型或仓库")
    ci = kind == "ci"
    row = {"source": run["source"], "record": run["record"], "repository": run["repository"],
           "revision": run["revision"], "date": run["date"], "topics": list(run["topics"]),
           "kind": "ci" if ci else "local", "status": "local", "note": "本地历史记录"}
    if ci:
        row.update(run_id=run["run_id"], attempt=run["attempt"])
    try:
        age = (today - date.fromisoformat(run["date"])).days
        if age < 0:
            raise ValueError("运行日期晚于今天")
        row["age_days"] = age
        if not ci:
            if age >= RETEST_DAYS:
                row.update(status="reminder", note="本地历史记录，建议复测")
            return row
        warn, due = review_dates(run["date"])
        row.update(warn_on=warn.isoformat(), due_on=due.isoformat(), days_left=(due - today).days)
        if run["repository"] == KB:
            if history and historical(ROOT, run) != run["inputs_sha256"]:
                raise ValueError("指纹与记录提交不一致")
            if current(ROOT, run) != run["inputs_sha256"]:
                raise ValueError("当前输入已变化，请重新运行")
            if (environment(ROOT, run) != run["environment_sha256"]
                    or (history and environment(ROOT, run, recorded=True) != run["environment_sha256"])):
                raise ValueError("当前环境或历史工具链指纹与登记不一致")
        base = f"{run['repository']}/actions/runs/{run['run_id']}/attempts/{run['attempt']}"
        validate_jobs(run, api(base), api(base + "/jobs?per_page=100"))
        row.update(status="ok", note="已核对作业")
        if run["repository"] == DEMO:
            row["artifact"] = artifact = demo_health(run, now)
            row["note"] = artifact["note"]
        if today >= due:
            row.update(status="overdue", note="到期未复测，请更新作业与登记。" + row["note"])
        else:
            row["status"] = plan.stage(row["days_left"])
            if row["status"] != "ok":
                row["note"] = f"距到期还有 {row['days_left']} 天。" + row["note"]
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as exc:
        row.update(status="error", note=f"无法确认，请排查。{exc}")
    return row


LABELS = {"ok": "已核对", "prepare": "准备", "warning": "临期", "urgent": "催办", "overdue": "已到期", "error": "异常",
          "local": "本地", "reminder": "建议复测"}


HEALTHY = {"ok", "prepare", "warning", "urgent"}


def summarize(rows, now, history):
    if not any(r["kind"] == "ci" for r in rows):
        raise ValueError("缺少 CI 运行记录")
    counts = {key: sum(r["status"] == key for r in rows) for key in LABELS}
    # Several experiments can support one article. Surface partial losses separately.
    covered, affected = set(), set()
    for row in rows:
        if row["kind"] == "ci":
            target = covered if row["status"] in HEALTHY else affected
            target.update(row["topics"])
    today = now.astimezone(CHINA).date()
    valid = [r for r in rows if r["status"] in HEALTHY]
    scheduled = [r for r in rows if r["kind"] == "ci" and "due_on" in r]
    return {"plan": plan.batches(scheduled, today), "concentration": plan.concentration(valid),
            "checked_at": now.astimezone(CHINA).isoformat(timespec="seconds"), "history": history,
            "counts": counts, "failed": bool(counts["error"] or counts["overdue"]),
            "covered_topics": sorted(covered), "affected_topics": sorted(affected),
            "uncovered_topics": sorted(affected - covered), "records": rows}


def annotation(row):
    if row["status"] in ("error", "overdue"):
        severity = "error"
    elif (row["status"] in ("prepare", "warning", "urgent", "reminder")
          or row.get("artifact", {}).get("state", "available") != "available"):
        severity = "warning"
    else:
        return ""
    text = f"{row['source']} · {row.get('run_id', row['revision'][:7])} · {row['note']}"
    return f"::{severity}::" + text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def summary(report):
    counts = report["counts"]
    lines = ["## 运行证据巡检", "",
             f"北京时间 {report['checked_at']} · 历史指纹{'已启用' if report['history'] else '未启用'}", "",
             " · ".join(f"{label} {counts[key]}" for key, label in LABELS.items()), "",
             f"至少一条未到期且已核对的 CI 证据关联 {len(report['covered_topics'])} 篇。"
             f"受异常或到期影响 {len(report['affected_topics'])} 篇，"
             f"其中缺少其他可用 CI 证据 {len(report['uncovered_topics'])} 篇。", ""]
    for key, label in (("affected_topics", "受影响正文"), ("uncovered_topics", "无其他 CI 证据")):
        if report[key]:
            lines.extend([label + " · " + "、".join(report[key]), ""])
    lines += ["### 人工复核队列", ""]
    tasks = list(report.get("source_warnings", []))
    for row in report["records"]:
        state = row["status"]
        if (state in ("error", "overdue", "urgent", "reminder")
                or row.get("artifact", {}).get("state", "available") != "available"
                or (row["repository"] == DEMO and state in ("prepare", "warning"))):
            action = "单独复核 Unity 与归档" if row["repository"] == DEMO else "复核"
            tasks.append(f"{action} {Path(row['source']).stem} · {LABELS[state]} · {row['note']}")
    lines += ["- " + " ".join(t.splitlines()) for t in tasks] or ["暂无需人工跟进的巡检项。"]
    lines += ["", "[静态复核清单](https://github.com/" + KB
              + "/blob/main/docs/内容成熟度.md#人工复核队列) · "
              + ("已检查版本来源，访问异常仅提醒。" if "source_warnings" in report else "本次未请求版本来源。"), "",
              "### 同日到期影响", "",
              "仅统计当前可用记录。单日缺口假设只失去该批，累计缺口假设此前各批也未续测。", "",
              "| 到期日 | 记录 / 轮次 | 关联正文 | 单日缺口 | 累计缺口 |",
              "|---|---:|---:|---:|---:|"]
    for d in report["concentration"]:
        lines.append(f"| {d['due']} | {d['groups']} / {d['runs']} | {len(d['topics'])} | "
                     f"{len(d['isolated'])} | {len(d['cumulative'])} |")
    lines += ["", "### 知识库复测排期", "",
              f"按北京时间最早可排日期估算，每天至多 {plan.LIMIT} 组，待审 PR 会顺延。"
              "异常须先排查，Unity 另行安排。", ""]
    for b in report["plan"]:
        risk = " · 已无提前量" if b["late"] else ""
        names = "、".join(Path(p).stem for p in b["sources"])
        lines.append(f"- {b['day']} · 最早到期 {b['due']}{risk} · {names}")
    lines += ["", "[处理预警](https://github.com/" + KB + "/blob/main/tools/check/README.md#处理运行证据预警)"
              " · 下载期限独立于复测日期。本地记录只供追溯。", "",
              "| 状态 | 记录 | 运行 / 尝试 | 天数 | 复测到期日 | 核对结果 |", "|---|---|---|---|---|---|"]
    for row in report["records"]:
        ref = row["revision"][:7]
        if row["kind"] == "ci":
            base = f"https://github.com/{row['repository']}/actions/runs/{row['run_id']}/attempts/{row['attempt']}"
            ref = f"[{row['run_id']} / {row['attempt']}]({base})"
        note = " ".join(row["note"].splitlines()).replace("|", "｜")
        lines.append(f"| {LABELS[row['status']]} | {Path(row['source']).stem} | {ref} | "
                     f"{row.get('age_days', '—')} | {row.get('due_on', '—')} | {note} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true", help="Verify digests against full local Git history")
    parser.add_argument("--sources", action="store_true", help="Also review allowlisted version sources")
    parser.add_argument("--json-out", type=Path, help="Write the diagnostic report, including failures")
    args = parser.parse_args()
    now = datetime.now(CHINA)
    runs = json.loads((ROOT / REGISTRY).read_text(encoding="utf-8-sig"))
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(lambda run: inspect(run, now, args.history), runs))
    report = summarize(rows, now, args.history)
    if args.sources:
        specs = json.loads((ROOT / "tools/check/version_reviews.json").read_text(encoding="utf-8"))
        _, report["source_warnings"], _ = version_sources.review(specs, now.date())
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    message = summary(report)
    print(message)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            out.write(message)
        for message in report.get("source_warnings", []):
            print("::warning::" + message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A"))
        for row in rows:
            if alert := annotation(row):
                print(alert)
    return int(report["failed"])


if __name__ == "__main__":
    raise SystemExit(main())
