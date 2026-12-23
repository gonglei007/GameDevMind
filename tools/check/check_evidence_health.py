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

from evidence import ANDROID_STEP, DEMO, KB, REGISTRY, WORKFLOWS, digest, historical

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
    for ident, topic in run["topics"].items():
        for number in topic["jobs"]:
            job = lookup.get(number)
            if (not job or job["run_id"] != run["run_id"] or job["run_attempt"] != run["attempt"]
                    or job["head_sha"] != run["revision"] or job["conclusion"] != "success"
                    or job["status"] != "completed" or (run["repository"] == DEMO
                                                       and job["name"] != "Unity Regression")):
                raise ValueError(f"{ident} 作业 {number} 缺失、失败或与提交不符")
            if run["repository"] == DEMO:
                matches = [s for s in job["steps"] if s["name"] == ANDROID_STEP]
                if len(matches) != 1 or matches[0]["conclusion"] != "success":
                    raise ValueError("缺少通过的 Android 构建检查")
            if "step" in topic and not any(s["name"] == topic["step"] and s["conclusion"] == "success"
                                           for s in job["steps"]):
                raise ValueError(f"{ident} 缺少通过的测试步骤 {topic['step']}")


def artifact_note(run, response):
    name = "unity-regression-" + run["revision"]
    matches = [item for item in response["artifacts"] if item["name"] == name]
    if not matches or all(item["expired"] for item in matches):
        return "Actions 产物已过期或不可用，请使用仓内脱敏归档"
    if len(matches) != 1 or any(matches[0][field] != run["artifact"][field] for field in ("id", "digest")):
        raise ValueError("Actions 产物标识或 ZIP 摘要有误")
    return "Actions 产物摘要与登记一致，仍在保留期内"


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


def demo_health(run):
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
        if key == "contract_sha256":
            compare_case_contract(run["cross_cases"], json.loads(raw))
    snapshot = json.loads(contents(DOCS, "architecture/demo-dependencies.json", "main"))
    if snapshot["lockSha256"] != run["lock_sha256"]:
        raise ValueError("Docs 锁快照与回归输入不一致")
    return artifact_note(run, api(f"{DEMO}/actions/runs/{run['run_id']}/artifacts"))


def review(run, today):
    age = (today - date.fromisoformat(run["date"])).days
    if age < 0:
        raise ValueError("运行日期晚于今天")
    if run.get("kind") != "ci":
        return f"本地历史记录，{age} 天" + ("，建议复测" if age >= 90 else "")
    base = f"{run['repository']}/actions/runs/{run['run_id']}/attempts/{run['attempt']}"
    validate_jobs(run, api(base), api(base + "/jobs?per_page=100"))
    note = "已核对作业" if run["repository"] == KB else demo_health(run)
    return f"{note}，{age} 天" + ("，建议复测" if age >= 90 else "")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true", help="Verify digests against full local Git history")
    args = parser.parse_args()
    today = datetime.now(CHINA).date()
    runs = json.loads((ROOT / REGISTRY).read_text(encoding="utf-8-sig"))
    lines = ["## 运行证据复核", ""]
    errors = 0

    def inspect(run):
        try:
            if args.history and run.get("kind") == "ci" and run["repository"] == KB:
                if historical(ROOT, run) != run["inputs_sha256"]:
                    raise ValueError("指纹与记录提交不一致")
            return True, review(run, today)
        except (ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
            return False, str(exc)

    with ThreadPoolExecutor(max_workers=3) as pool:
        for run, (ok, message) in zip(runs, pool.map(inspect, runs)):
            errors += int(not ok)
            label = "核对" if ok else "异常"
            lines.append(f"- {label} · {run['source']} · {run.get('run_id', run['revision'][:7])} · {message}")
    print("\n".join(lines))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            out.write("\n".join(lines) + "\n")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
