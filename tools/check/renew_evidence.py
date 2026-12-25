"""Renew due GameDevMind experiments through a reviewed branch. Run in a disposable checkout."""
import argparse
from datetime import date, datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.parse import urlencode

from capture_environment import KEYS, MARKER
from check_evidence_health import CHINA, api, validate_jobs
from check_quality import REPORT
from evidence import (KB, REGISTRY, WORKFLOWS, current, environment, historical,
                      job_names)
from retest_plan import select
from update_readme_pr import GitHub, ensure_ci, git

BRANCH = "codex/auto-evidence-renewal"
TITLE = "ci: 更新临期运行证据与复测计划"
SECTION = "自动复测记录"


def dispatch(base):
    result = subprocess.check_output([
        "gh", "api", "--hostname", "github.com", f"repos/{KB}/actions/workflows/format-check.yml/dispatches",
        "-X", "POST", "-H", "X-GitHub-Api-Version: 2026-03-10", "-f", "ref=main"], timeout=60)
    number = json.loads(result)["workflow_run_id"]
    print(f"https://github.com/{KB}/actions/runs/{number}", flush=True)
    for _ in range(45):
        time.sleep(20)
        run = api(f"{KB}/actions/runs/{number}")
        if run["head_sha"] != base or run["head_branch"] != "main":
            raise ValueError("主线已变化，放弃本批复测")
        if run["status"] == "completed":
            return run
    raise TimeoutError("Format Check 未在限定时间内完成")


def read_job_log(job_id):
    """Keep terminal escapes out of stdout, annotations and generated Markdown."""
    cmd = ["gh", "api", "--hostname", "github.com", f"repos/{KB}/actions/jobs/{job_id}/logs"]
    result = subprocess.run(cmd, capture_output=True, timeout=90)
    # Newer gh rejects ANSI bytes even through a pipe. Older versions lack this option.
    if result.returncode and b"--allow-escape-sequences" in result.stderr:
        result = subprocess.run([*cmd, "--allow-escape-sequences"], capture_output=True, timeout=90)
    result.check_returncode()
    lines = []
    for line in result.stdout.decode("utf-8-sig", errors="replace").splitlines():
        if MARKER in line or "cycle collected" in line:
            lines.append(re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", line))
    return "\n".join(lines)


def versions(log):
    text, = [line.split(MARKER, 1)[1] for line in log.splitlines() if MARKER in line]
    values = json.loads(text)
    if (set(values) != KEYS or any(not isinstance(v, str) or not v.isprintable() or not v.strip() or len(v) > 240
                                   or any(c in v for c in "\r\n`<>|") for v in values.values())):
        raise ValueError("工具链快照不完整或格式错误")
    runtime, = re.findall(r"\.NET (10\.0\.\d+): cycle collected, rooted cycle retained, unsubscribed cycle collected", log)
    values[".NET SDK"] = values.pop(".NET")
    values[".NET 回收实验运行时"] = runtime
    return values


def index_jobs(meta, page, base):
    if (meta["event"] != "workflow_dispatch" or meta["head_branch"] != "main"
            or meta["head_sha"] != base or meta["repository"]["full_name"] != KB
            or meta["path"] != WORKFLOWS[KB] or meta["status"] != "completed"
            or meta["conclusion"] != "success" or meta["run_attempt"] != 1):
        raise ValueError("复测必须是当前 main 上完整通过的首次手动调度")
    jobs = {j["name"]: j for j in page["jobs"]}
    if len(jobs) != page["total_count"] or len(jobs) != len(page["jobs"]):
        raise ValueError("缺少作业或名称重复")
    for job in jobs.values():
        if (job["conclusion"] != "success" or job["status"] != "completed"
                or job["run_id"] != meta["id"] or job["head_sha"] != base or job["run_attempt"] != 1
                or not job["steps"] or any(s["conclusion"] != "success" for s in job["steps"])):
            raise ValueError("作业存在失败、跳过或身份不符 " + job["name"])
    return jobs


def bind(run, meta, page, jobs, today):
    recorded = datetime.fromisoformat(meta["run_started_at"].replace("Z", "+00:00")).astimezone(CHINA).date()
    if recorded > today or recorded < date.fromisoformat(run["date"]) or run["run_id"] == meta["id"]:
        raise ValueError("日期倒退或重复使用旧作业")
    run.update(record=SECTION, revision=meta["head_sha"], run_id=meta["id"],
               attempt=meta["run_attempt"], date=recorded.isoformat())
    for topic in run["topics"].values():
        topic["jobs"] = [jobs[name]["id"] for name in job_names(topic)]
    validate_jobs(run, meta, page)


def render_record(original, run, tools):
    """Keep the human account and old failures intact. Only replace our delimited block."""
    sha = run["revision"]
    url = f"https://github.com/{KB}"
    ci = f"{url}/actions/runs/{run['run_id']}"
    lines = [f"## {SECTION}", "",
             f"{run['date']}，{run['environment']} 在 main 提交 [{sha[:7]}]({url}/blob/{sha}/{WORKFLOWS[KB]}) "
             f"执行 [{run['version']}]({ci}/attempts/{run['attempt']})。下表仅登记此次成功的作业或步骤。"
             "原始实验的失败背景、次数与限制见手工记录。", "",
             "共享作业 Check Markdown Format 的实际版本（不代表其他矩阵作业）", "",
             " · ".join(f"{key} `{tools[key]}`" for key in sorted(tools)), "",
             "| 阶段 | 结果 | 作业 |", "|---|---|---|"]
    stages = {}
    for topic in run["topics"].values():
        names = job_names(topic)
        links = " · ".join(f"[{name}]({ci}/job/{job})" for name, job in zip(names, topic["jobs"], strict=True))
        stage = topic["stage"]
        result = topic.get("step", "全部指定作业")
        row = f"| `{stage}` | {result} 通过 | {links} |"
        if stages.setdefault(stage, row) != row:
            raise ValueError("同阶段证据不一致")
    start, end = "<!-- evidence:start -->", "<!-- evidence:end -->"
    block = "\n".join([start, *lines, *stages.values(), "", end])
    if start not in original and end not in original:
        return original.rstrip() + "\n\n" + block + "\n"
    if original.count(start) != 1 or original.count(end) != 1 or original.index(start) > original.index(end):
        raise ValueError("自动复测区块不唯一")
    return original.partition(start)[0] + block + original.partition(end)[2]


def pending(api_client, base, sources):
    call = api_client.call
    if call("GET", "git/ref/heads/main")["object"]["sha"] != base:
        raise ValueError("main 已变化")
    query = urlencode({"state": "open", "head": KB.split("/")[0] + ":" + BRANCH, "base": "main"})
    pulls = call("GET", "pulls?" + query)
    ref = call("GET", "git/ref/heads/" + BRANCH, missing=True)
    head = ref["object"]["sha"] if ref else None
    if pulls:
        pr, = pulls
        if (not head or pr["head"]["sha"] != head or pr["head"]["ref"] != BRANCH
                or pr["head"]["repo"]["full_name"] != KB or pr["base"]["ref"] != "main"):
            raise ValueError("已有 PR 与自动分支不匹配")
    if head:
        diff = call("GET", f"compare/{base}...{head}")
        if diff["ahead_by"]:
            commit = call("GET", f"commits/{head}")
            allowed = {REGISTRY.as_posix(), REPORT.as_posix(), *sources}
            if ((commit.get("committer") or {}).get("login") != "github-actions[bot]"
                    or commit["commit"]["message"] != TITLE
                    or any(f["filename"] not in allowed or f["status"] != "modified" for f in diff["files"])):
                raise ValueError("自动分支含人工或无关修改，停止写入")
            if not diff["behind_by"]:
                return head, pulls, True
    return head, pulls, False


def publish(api_client, base, pending_state, files):
    previous, pulls, reuse = pending_state
    call = api_client.call
    head = previous
    if not reuse:
        if not files:
            return None
        parent = call("GET", "git/commits/" + base)
        tree = call("POST", "git/trees", {
            "base_tree": parent["tree"]["sha"],
            "tree": [{"path": path, "type": "blob", "mode": "100644", "content": value}
                     for path, value in files.items()]})
        parents = list(dict.fromkeys([base, previous] if previous else [base]))
        commit = call("POST", "git/commits", {"message": TITLE, "tree": tree["sha"], "parents": parents})
        if call("GET", "git/ref/heads/main")["object"]["sha"] != base:
            raise ValueError("复测期间主线变化，停止更新")
        head = commit["sha"]
        if previous:
            call("PATCH", "git/refs/heads/" + BRANCH, {"sha": head, "force": False})
        else:
            call("POST", "git/refs", {"ref": "refs/heads/" + BRANCH, "sha": head})
    pr = pulls[0] if pulls else call("POST", "pulls", {
        "base": "main", "head": BRANCH, "draft": True, "title": TITLE,
        "body": "请检查自动复测记录的环境、作业日志和适用范围。仅更新知识库实验，"
                "不包含 Unity 或真机。确认全部必需检查通过后，由维护者通过 PR 合并。"})
    ensure_ci(api_client, head, BRANCH)
    return pr["html_url"]


def candidate(runs, selected, meta, page, log, base, today):
    jobs = index_jobs(meta, page, base)
    tools = versions(log)
    paths = [REGISTRY, REPORT]
    for run in selected:
        bind(run, meta, page, jobs, today)
        if (current(Path.cwd(), run) != run["inputs_sha256"]
                or historical(Path.cwd(), run) != run["inputs_sha256"]
                or environment(Path.cwd(), run) != run["environment_sha256"]
                or environment(Path.cwd(), run, recorded=True) != run["environment_sha256"]):
            raise ValueError("复测输入或工具链与登记不一致，请人工核对")
        source = Path(run["source"])
        if source.parts[0] != "docs" or ".." in source.parts or source.suffix != ".md" or source.is_symlink():
            raise ValueError("不允许写入该来源")
        text = render_record(source.read_text(encoding="utf-8-sig"), run, tools)
        source.write_bytes(text.encode())
        paths.append(source)
    REGISTRY.write_bytes((json.dumps(runs, ensure_ascii=False, indent=2) + "\n").encode())
    for args in (["check_quality.py", "--write"], ["check_quality.py", "--check"], ["check_links.py"]):
        subprocess.run([sys.executable, "tools/check/" + args[0], *args[1:]], check=True)
    return {p.as_posix(): p.read_text(encoding="utf-8") for p in paths}


def check_workspace():
    if (os.environ.get("GITHUB_REPOSITORY") != KB or os.environ.get("GITHUB_REF") != "refs/heads/main"
            or os.environ.get("GITHUB_ACTIONS") != "true"):
        raise ValueError("仅允许在本仓库 main 的 Actions 中复测")
    changes = git("-c", "core.quotePath=false", "status", "--porcelain", "--untracked-files=all").splitlines()
    if changes:
        # Prefix and escape paths so a filename cannot become a runner command.
        for line in changes[:25]:
            print("变更 " + json.dumps(line, ensure_ascii=False), flush=True)
        raise ValueError(f"复测工作区不干净，共 {len(changes)} 项变更。未清理或覆盖任何文件")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Publish due groups only; default preview tests all")
    args = parser.parse_args()
    check_workspace()
    base = git("rev-parse", "HEAD").strip()
    runs = json.loads(REGISTRY.read_text(encoding="utf-8"))
    selected = select(runs, datetime.now(CHINA).date(), not args.apply)
    if not selected:
        return "没有临期的知识库 CI 记录，不触发复测。"
    print("本批复测 " + "、".join(Path(r["source"]).stem for r in selected), flush=True)
    client = GitHub(KB, os.environ["GH_TOKEN"])
    if args.apply:
        state = pending(client, base, [r["source"] for r in selected])
        if state[2]:
            return "复用待审核的候选 " + publish(client, base, state, {})
    meta = dispatch(base)
    page = api(f"{KB}/actions/runs/{meta['id']}/attempts/1/jobs?per_page=100")
    job = index_jobs(meta, page, base)["Check Markdown Format"]
    log = read_job_log(job["id"])
    files = candidate(runs, selected, meta, page, log, base, datetime.now(CHINA).date())
    note = f"复测 {len(selected)} 组 · [Format Check](https://github.com/{KB}/actions/runs/{meta['id']})"
    if not args.apply:
        return note + " · 仅预览，未写入远端。"
    return note + " · " + publish(client, base, state, files)


if __name__ == "__main__":
    result = main()
    print(result)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as out:
            out.write(result + "\n")
