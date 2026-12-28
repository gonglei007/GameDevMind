"""Reproducible evidence checks. Offline by default, no API access in pull requests."""
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import subprocess
import tarfile

import yaml

import failure_evidence as failures
import player_performance as perf
import receipt_evidence as receipt
import motion_evidence as motion
import pursuit_evidence as pursuit
import audio_evidence as audio
import lifecycle_evidence as life

KB = "gonglei007/GameDevMind"
DEMO = "gonglei007/GGFramework-Demo"
WORKFLOWS = {KB: ".github/workflows/format-check.yml", DEMO: ".github/workflows/unity-regression.yml"}
LEVELS = {"example": "规则与样例", "component": "组件集成", "unity": "Unity 与桌面端",
          "device": "移动真机", "live": "生产环境"}
REGISTRY = Path("tools/check/runtime_evidence.json")
STAGES = ("sample-bundles", "core-editmode", "optional-audio-playmode", "editor-smoke",
          "editor-lifecycle", "editor-startup", "windows-player-build", "player-smoke",
          "player-ugui", "player-lifecycle", "player-startup")
HEX = r"[a-f0-9]{64}"


# Calendar days in the registry use UTC+8. A static report must not depend on today's date.
RETEST_DAYS = 90
WARNING_DAYS = 14
ARTIFACT_WARNING_DAYS = 7


def review_dates(recorded):
    due = date.fromisoformat(recorded) + timedelta(days=RETEST_DAYS)
    return due - timedelta(days=WARNING_DAYS), due


def digest(data):
    return sha256(data).hexdigest()


def paths_for(run):
    paths = run["inputs"]
    if not paths or any(not p.startswith("code/") or ".." in p or "\\" in p for p in paths):
        raise ValueError("需要 code/ 下的明确输入")
    return paths


def include(name):
    # These Markdown tables are runtime fixtures, including the blank templates.
    if name.endswith(".md") and "/management_review/" not in name:
        return False
    return not set(Path(name).parts) & {
        "__pycache__", "bin", "obj", "node_modules", ".pytest_cache", "build", ".venv", ".vs"
    } and not name.endswith((".pyc", ".exe", ".o", ".pdb", ".class"))


def environment_fingerprint(paths, workflow):
    """Pin shared setup dependencies separately from the experiment commands."""
    config = yaml.safe_load(workflow)
    result = {k: config[k] for k in ("env", "defaults") if k in config}
    jobs = {}
    for key, job in config["jobs"].items():
        steps = job.get("steps", [])
        selected = [s for s in steps if any(p in s.get("run", "") or p in s.get("working-directory", "")
                                            for p in paths)]
        if any(p in job.get("defaults", {}).get("run", {}).get("working-directory", "") for p in paths):
            selected = steps
        if not selected:
            continue
        setup = []
        for step in steps:
            action = step.get("uses", "").split("@")[0]
            if action == "actions/checkout":
                setup.append(step)
            elif action.startswith("actions/setup-"):
                tool = action.removeprefix("actions/setup-")
                consumers = [s for s in selected if re.search(
                    r"\b" + re.escape(tool) + r"\b", s.get("run", ""), re.I)]
                if key != "check-format" or (consumers and steps.index(step) < steps.index(consumers[0])):
                    setup.append(step)
            elif step in selected and ("env" in step or "shell" in step):
                setup.append({k: step[k] for k in ("env", "shell") if k in step})
        jobs[key] = {k: job[k] for k in ("runs-on", "env", "strategy", "services", "container", "defaults")
                     if k in job}
        jobs[key]["setup"] = setup
    if not jobs:
        raise ValueError("没有匹配的运行环境")
    result["jobs"] = jobs
    return digest(json.dumps(result, sort_keys=True).encode())


def environment(root, run, *, recorded=False):
    if recorded:
        if not re.fullmatch("[a-f0-9]{40}", run["revision"]):
            raise ValueError("提交必须完整")
        raw = subprocess.check_output(["git", "show", run["revision"] + ":" + WORKFLOWS[KB]], cwd=root)
        workflow = raw.decode("utf-8-sig")
    else:
        workflow = (root / WORKFLOWS[KB]).read_text(encoding="utf-8-sig")
    return environment_fingerprint(paths_for(run), workflow)


def job_names(topic):
    names = ["Check Markdown Format"] if topic.get("step") else topic["job_names"]
    if (not isinstance(names, list) or not names or len(names) != len(set(names))
            or len(names) != len(topic["jobs"]) or not all(isinstance(n, str) and n.strip() for n in names)):
        raise ValueError("作业名称与编号未一一对应")
    return names


def fingerprint(paths, files, workflow):
    """Bind the relevant workflow steps, not unrelated jobs added later."""
    commands = {}
    for key, job in yaml.safe_load(workflow)["jobs"].items():
        selected = [step for step in job["steps"] if any(
            path in step.get("run", "") or path in step.get("working-directory", "") for path in paths)]
        if selected or any(p in job.get("defaults", {}).get("run", {}).get("working-directory", "") for p in paths):
            if key != "check-format":
                commands[key] = job
            else:
                commands[key] = {**job, "steps": selected}
    if not commands or not files:
        raise ValueError("缺少测试输入或执行步骤")
    for path in paths:
        if not any(name == path or name.startswith(path + "/") for name in files):
            raise ValueError("缺少输入 " + path)
        if path not in json.dumps(commands, ensure_ascii=False):
            raise ValueError("工作流未使用 " + path)
    hashes = {k: digest(v.replace(b"\r\n", b"\n")) for k, v in files.items()}
    return digest(json.dumps([hashes, commands], sort_keys=True).encode())


def historical(root, run):
    """Derive a baseline only from the recorded commit, never the working tree."""
    paths = paths_for(run)
    revision = run["revision"]
    if not re.fullmatch("[a-f0-9]{40}", revision):
        raise ValueError("提交必须完整")
    data = subprocess.check_output(["git", "archive", "--format=tar", revision, "--",
                                    WORKFLOWS[KB], *paths], cwd=root)
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        files = {f.name: archive.extractfile(f).read() for f in archive if f.isfile() and include(f.name)}
    workflow = files.pop(WORKFLOWS[KB]).decode("utf-8-sig")
    return fingerprint(paths, files, workflow)


def current(root, run):
    paths = paths_for(run)
    files = {}
    for name in paths:
        base = root / name
        for p in ([base] if base.is_file() else base.rglob("*")):
            rel = p.relative_to(root).as_posix()
            if include(rel) and p.is_file():
                files[rel] = p.read_bytes()
    return fingerprint(paths, files, (root / WORKFLOWS[KB]).read_text(encoding="utf-8-sig"))


def check_cross_cases(run, stages):
    """Bind each scenario to distinct named checks in both desktop reports."""
    cases = run.get("cross_cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("缺少跨模块案例")
    reports = {s["name"]: s["reports"] for s in stages}
    paths, claimed = set(), set()
    for case in cases:
        file, topics, modules = case["file"], case["topics"], case["modules"]
        stage, prefix, required = case["stage"], case["prefix"], case["required"]
        if (not re.fullmatch(r"[a-z0-9-]+", file) or file in paths or not case["title"].strip()
                or not isinstance(modules, list) or len(set(modules)) < 2
                or any(not m.strip() for m in modules) or not isinstance(topics, list)
                or len(set(topics)) < 2 or not set(topics) <= run["topics"].keys()
                or stage not in {"startup", "smoke"} or not prefix.strip()
                or not isinstance(required, list) or not required or len(set(required)) != len(required)
                or any(not a.startswith(prefix) for a in required) or claimed.intersection(required)):
            raise ValueError(f"跨模块案例重复或登记不完整 {file}")
        paths.add(file)
        claimed.update(required)
        for target in ("editor-", "player-"):
            name = target + stage
            report, = reports[name]
            contract = [a for a in report["requiredEvidence"] if a.startswith(prefix)]
            passed = [a.removeprefix("PASS: ") for a in report["assertions"]
                      if a.startswith("PASS: " + prefix)]
            if sorted(contract) != sorted(required) or sorted(passed) != sorted(required):
                raise ValueError(f"跨模块案例断言与契约不一致 {file} {name}")


def check_unity(run, raw):
    artifact = run["artifact"]
    if (type(artifact["id"]) is not int or artifact["id"] <= 0
            or not re.fullmatch("sha256:" + HEX, artifact["digest"])):
        raise ValueError("Unity 归档标识或摘要格式不正确")
    if digest(raw.replace(b"\r\n", b"\n")) != run["results_sha256"]:
        raise ValueError("Unity 归档摘要不一致")
    data = json.loads(raw)
    if (data["repository"] != DEMO or data["commit"] != run["revision"]
            or data["result"] != "Passed" or "Unity " + data["unityVersion"] != run["version"]
            or tuple(s["name"] for s in data["stages"]) != STAGES):
        raise ValueError("Unity 版本、提交、结果或阶段不匹配")
    env = data["environment"]
    if ("Windows" not in env["os"] or env["architecture"] != "X64"
            or not env["batchmode"] or not env["editorProductVersion"].startswith(data["unityVersion"] + "_")):
        raise ValueError("Unity 运行环境不一致")
    counts = {}
    witnesses = {}
    report_counts = {"core-editmode": 1 + len(failures.PAIRS), "editor-lifecycle": 4}
    for s in data["stages"]:
        name = s["name"]
        reports = s["reports"]
        built = name in {"sample-bundles", "windows-player-build"}
        if (s["exitCode"] != 0 or len(reports) != (0 if built else report_counts.get(name, 1))
                or (built and not s["producedFiles"])):
            raise ValueError("阶段异常或证据不完整 " + name)
        totals = []
        for r in reports:
            if not re.fullmatch(HEX, r["rawReportSha256"]):
                raise ValueError("缺原始报告摘要")
            if r["kind"] == "nunit":
                if (r["total"] != len(r["cases"]) or any(c["result"] != "Passed" for c in r["cases"])
                        or r["total"] != r["passed"] or any(r[k] for k in ("skipped", "failed", "inconclusive"))):
                    raise ValueError("NUnit 结果不完整")
                totals.append(r["passed"])
            else:
                if (r["kind"] != "text" or r["passedAssertions"] != len(r["assertions"])
                        or any(not a.startswith("PASS: ") for a in r["assertions"])):
                    raise ValueError("断言数不一致")
                totals.append(r["passedAssertions"])
        if any(type(n) is not int or n <= 0 for n in totals):
            raise ValueError("阶段没有通过断言")
        if built:
            if any(not re.fullmatch(HEX, f["sha256"]) for f in s["producedFiles"]):
                raise ValueError("缺少构建产物摘要")
            witnesses[name] = {f["file"] for f in s["producedFiles"]}
        else:
            witnesses[name] = {a for r in reports for a in r.get("assertions", [])}
        if name == "core-editmode":
            failures.editmode(reports)
        if name == "editor-lifecycle":
            if totals[1] != totals[2]:
                raise ValueError("末轮汇总不匹配")
            counts[name] = f"两轮 {totals[0]}、{totals[1]} 项，另 {totals[3]} 项"
        else:
            counts[name] = f"{totals[0]} 项" if totals else "产物已核验"
    for ident, item in run["topics"].items():
        if ident in life.TOPICS and item["stage"] == life.TOPICS[ident][0]:
            continue  # Validated against lifecycle.json in verify_offline.
        if ident in audio.TOPICS and item["stage"] == audio.TOPICS[ident][0]:
            continue  # The Player trace is separate from optional-audio-playmode.
        if ident in pursuit.TOPICS and item["stage"] == pursuit.TOPICS[ident][0]:
            continue  # Replayed independently from the navigation trace.
        if ident in motion.TOPICS and item["stage"] == motion.TOPICS[ident][0]:
            continue  # Bound to the graphical movement trace in verify_offline.
        if ident in receipt.TOPICS and item["stage"] == receipt.TOPICS[ident][0]:
            continue  # Verified from settlement.json alongside the performance samples.
        if ident in perf.TOPICS and item["stage"] == "performance-" + perf.TOPICS[ident]:
            continue  # Checked independently against the raw performance artifact.
        if not item.get("witness") or item["witness"] not in witnesses[item["stage"]]:
            raise ValueError(f"{ident} 的断言或文件不在登记阶段")
    check_cross_cases(run, data["stages"])
    return counts


ANDROID_REPORT = Path("docs/工程实践/验证记录/Android-Demo.json")
ANDROID_STEP = "Build and inspect the Android ARM64 IL2CPP development APK"


def check_android(run, raw, desktop_finished):
    """Build-only evidence shares an artifact and commit with the Windows suite."""
    if digest(raw.replace(b"\r\n", b"\n")) != run["android_sha256"]:
        raise ValueError("Android 归档摘要不一致")
    report = json.loads(raw)
    if (report["schemaVersion"] != 1 or report["repository"] != DEMO
            or report["commit"] != run["revision"] or "Unity " + report["unityVersion"] != run["version"]
            or report["deviceRun"] != {"result": "NotRun"}):
        raise ValueError("Android 构建来源不符或将开发包登记为真机结果")
    end = datetime.fromisoformat(report["finishedUtc"])
    if (end.utcoffset() != timedelta(0) or end <= datetime.fromisoformat(desktop_finished)
            or end.astimezone(timezone(timedelta(hours=8))).date().isoformat() != run["date"]):
        raise ValueError("Android 构建时间与本次回归不符")
    return validate_build(run, report["build"])


def validate_build(run, build):
    if (build["abi"] != "arm64-v8a" or build["backend"] != "IL2CPP"
            or build["package"] != "com.gonglei.ggframework.demo.regression"
            or build["launcher"] != "com.unity3d.player.UnityPlayerActivity"
            or build["metadata"] != "assets/bin/Data/Managed/Metadata/global-metadata.dat"
            or type(build["fixtureCount"]) is not int or build["fixtureCount"] < 84
            or build["fixtureCount"] != run["android_fixtures"] or build["signatureVerified"] is not True
            or type(build["bytes"]) is not int or build["bytes"] <= 0
            or not re.fullmatch(HEX, build.get("toluaSha256", ""))
            or not re.fullmatch(HEX, build.get("rewardGuardSha256", ""))
            or not re.fullmatch(HEX, build["apkSha256"])):
        raise ValueError("Android 开发包、签名、架构或样本不匹配")
    return build


def verify_offline(root, run, recorded_date, rows):
    repo = run["repository"]
    date.fromisoformat(recorded_date)
    if (repo not in WORKFLOWS or not run["boundary"].strip()
            or recorded_date != run["date"] or run["level"] not in LEVELS
            or any(t.get("level", run["level"]) not in LEVELS for t in run["topics"].values())):
        raise ValueError("未知仓库、层级、空边界或日期冲突")
    if any(t.get("level", run["level"]) in ("live", "device") for t in run["topics"].values()):
        raise ValueError("真机或生产证据需要独立的环境及审查规则")
    if any((t.get("level", run["level"]) == "unity") != (repo == DEMO) for t in run["topics"].values()):
        raise ValueError("Unity 层级与执行仓库不一致")
    if run.get("kind") != "ci":
        return
    if type(run["attempt"]) is not int or run["attempt"] < 1:
        raise ValueError("缺少运行尝试编号")
    if repo == KB:
        steps = {step.get("name") for job in yaml.safe_load(
            (root / WORKFLOWS[KB]).read_text(encoding="utf-8-sig"))["jobs"].values() for step in job["steps"]}
        if any(("step" in topic and topic["step"] not in steps)
               or (topic["stage"].endswith("-ci") and not topic.get("step")) for topic in run["topics"].values()):
            raise ValueError("缺少共享作业中的命名测试步骤")
        for topic in run["topics"].values():
            job_names(topic)
        if environment(root, run) != run["environment_sha256"]:
            raise ValueError("工具链或运行环境变化，请复跑并核对环境指纹")
        if current(root, run) != run["inputs_sha256"]:
            raise ValueError("代码、测试或命令已变化，请复跑并登记新证据")
    else:
        if not re.fullmatch(HEX, run["lock_sha256"]) or not re.fullmatch(HEX, run["contract_sha256"]):
            raise ValueError("缺少锁或契约摘要")
        if (type(run["run_id"]) is not int or run["run_id"] <= 0
                or any(t["stage"] not in STAGES and
                       (ident not in life.TOPICS or t["stage"] != life.TOPICS[ident][0]) and
                       (ident not in audio.TOPICS or t["stage"] != audio.TOPICS[ident][0]) and
                       (ident not in pursuit.TOPICS or t["stage"] != pursuit.TOPICS[ident][0]) and
                       (ident not in motion.TOPICS or t["stage"] != motion.TOPICS[ident][0]) and
                       (ident not in receipt.TOPICS or t["stage"] != receipt.TOPICS[ident][0]) and
                       (ident not in perf.TOPICS or t["stage"] != "performance-" + perf.TOPICS[ident])
                       for ident, t in run["topics"].items())):
            raise ValueError("Unity 运行编号或登记阶段错误")
        raw = (root / "docs/工程实践/验证记录/Unity-Demo.json").read_bytes()
        counts = check_unity(run, raw)
        counts.update(dict(receipt.TOPICS.values()))
        counts.update(dict(motion.TOPICS.values()))
        counts.update(dict(pursuit.TOPICS.values()))
        counts.update(dict(audio.TOPICS.values()))
        counts.update(dict(life.TOPICS.values()))
        counts.update({"performance-" + key: "4 对，800 帧" for key in (*perf.CASES, "room")})
        if rows != counts:
            raise ValueError("Unity 阶段表与实际结果不符")
        if run["topics"].get("4.3.3", {}).get("stage") != "windows-player-build":
            raise ValueError("缺少构建与回归主题")
        finished = json.loads(raw)["stages"][-1]["finishedUtc"]
        mobile = (root / ANDROID_REPORT).read_bytes()
        build = check_android(run, mobile, finished)
        android_end = json.loads(mobile)["finishedUtc"]
        samples = perf.verify(root, run, finished, android_end)
        settlement = receipt.verify(root, run, samples["finishedUtc"], android_end)
        motion.verify(root, run, settlement["finishedUtc"], android_end)
        movement = json.loads((root / motion.RAW).read_bytes())
        pursuit.verify(root, run, movement["finishedUtc"], android_end)
        chase = json.loads((root / pursuit.RAW).read_bytes())
        audio.verify(root, run, chase["finishedUtc"], android_end)
        sound = json.loads((root / audio.RAW).read_bytes())
        life.verify(root, run, sound["finishedUtc"], android_end)
        return build


if __name__ == "__main__":
    import argparse
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="从登记的 Git 提交生成指纹，只显示，不覆盖运行证据")
    parser.add_argument("run_id", type=int)
    number = parser.parse_args().run_id
    runs = json.loads((root / REGISTRY).read_text(encoding="utf-8-sig"))
    run, = [r for r in runs if r.get("run_id") == number and r["repository"] == KB]
    print(historical(root, run))
    print("environment_sha256", environment(root, run, recorded=True))
