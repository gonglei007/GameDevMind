"""Bind seven negative controls to their actual observations and reviewed test inputs."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
from zipfile import ZipFile

GUIDE = Path("docs/工程专题/失败案例与反向验证.md")
RAW = Path("docs/工程实践/验证记录")
LAB = Path("code/gamedevmind/3.研发能力/3.2.5.服务端业务架构/failure_controls")
STEP = "Verify failure controls for reconnect and settlement"
TESTS = "unity_project/Assets/FrameworkShowcase/Tests/Editor/FailureControlTests.cs"
PAIRS = {
    "EventAfterExit": ("lateCalls=1", "lateCalls=0"),
    "PoolReuse": ("scale=3", "scale=1"),
    "ClosedPage": ("writes=1 holds=1", "writes=0 holds=0"),
    "MixedRelease": ("table=2 script=1", "table=1 script=1"),
    "UiBatch": ("writes=4096", "writes=64"),
}
# The oracle is independent of the producer. Do not import the code under test.
SERVER = {
    "Reconnect": {
        "broken": dict(reply="eof", committed=10, balance=20, receipts=["M", "M-replacement"]),
        "repaired": dict(reply="eof", committed=10, balance=10, receipts=["M"]),
    },
    "CrossRegion": {
        "broken": dict(A=20, B=6, results=2, pending=0, wins=2),
        "repaired": dict(A=10, B=3, results=1, pending=0, wins=1),
    },
}
# file, topic, observable and display values
CASES = {
    "EventAfterExit": ("event-after-exit", "1.1.6", "退出后的回调次数", "1", "0"),
    "PoolReuse": ("pool-scale", "3.1.1", "同一实例再次取出时的缩放", "3", "1"),
    "ClosedPage": ("closed-page-load", "3.1.6", "旧写入次数、存活的旧资源数", "1、1", "0、0"),
    "MixedRelease": ("mixed-release", "6.2.3", "表版本、脚本版本", "2、1", "1、1"),
    "UiBatch": ("ui-refresh-amplification", "3.1.3", "每批属性赋值次数", "4096", "64"),
    "Reconnect": ("claim-timeout", "6.1.1", "重连后的余额、回执数", "20、2", "10、1"),
    "CrossRegion": ("cross-region-rewards", "3.2.5", "A 金币、B 金币、胜场", "20、6、2", "10、3、1"),
}
SECTIONS = ["故障现象", "复现条件", "错误实现", "诊断过程", "根因证据", "修复方案",
            "修复前后对照", "自动化回归", "剩余风险", "图谱知识点映射"]


def require(condition, message):
    if not condition:
        raise ValueError("失败对照 · " + message)


def editmode(reports):
    nunit, *controls = reports
    names = [c["name"] for c in nunit["cases"]]
    require(nunit["kind"] == "nunit" and len(controls) == len(PAIRS), "EditMode 对照数")
    for (name, (bad, good)), report in zip(PAIRS.items(), controls):
        expected = [f"{name} rejected {bad}", f"{name} accepted {good}"]
        require(names.count("GGFramework.Demo.Tests.FailureControlTests." + name) == 1
                and report["kind"] == "text" and report["requiredEvidence"] == expected
                and report["passedAssertions"] == 2
                and report["assertions"] == ["PASS: " + s for s in expected], name)
    timing = controls[-1]["timing"]
    require(type(timing["Hz"]) is int and timing["Hz"] > 0, "计时频率")
    times = []
    for side in ("before", "after"):
        ticks = timing[side]
        require(isinstance(ticks, list) and len(ticks) == 8 and all(type(t) is int and t > 0 for t in ticks),
                "八对 UI 计时")
        times.append(median(ticks) * 1000 / timing["Hz"])
    return f"UI 更新循环中位数为 {times[0]:.5f} ms → {times[1]:.5f} ms。"


def samples(root, snapshot, archive=None):
    require(re.fullmatch(r"sha256:[0-9a-f]{64}", snapshot["zip"]), "原包摘要格式")
    result = {}
    for label, system in (("Windows", "Windows"), ("CI", "Linux")):
        raw = (root / RAW / f"Controls-{label}.json").read_bytes().replace(b"\r\n", b"\n")
        require(sha256(raw).hexdigest() == snapshot["sha256"][label], label + " 摘要")
        data = json.loads(raw)
        end = datetime.fromisoformat(data["utc"])
        require(end.utcoffset() == timedelta(0)
                and end.astimezone(timezone(timedelta(hours=8))).date().isoformat() == snapshot["date"]
                and data["revision"] == snapshot["revision"] and data["platform"] == system
                and all(re.fullmatch(r"3\.\d+\.\d+", data[k]) for k in ("python", "sqlite")),
                label + " 环境或提交")
        require(json.dumps(data["rows"], sort_keys=True) == json.dumps(SERVER, sort_keys=True),
                label + " 回执、余额、胜场或错误指纹")
        result[label] = data
    if archive:
        require("sha256:" + sha256(archive.read_bytes()).hexdigest() == snapshot["zip"], "原包摘要")
        with ZipFile(archive) as z:
            require(z.namelist() == ["failure-controls.json"] and z.read("failure-controls.json") == raw,
                    "原包内容不符")
    return result


def case_row(root, name, guide, revision):
    slug, ident, metric, bad, good = CASES[name]
    path = f"cases/{slug}.md"
    page = (root / path).read_text(encoding="utf-8-sig")
    if name in PAIRS:
        require(f"/blob/{revision}/{TESTS}" in page, path + " 固定源码")
    else:
        require(f"../{LAB.as_posix()}/controls.py" in page, path + " 本地代码")
    parts = re.split(r"^## (.+)$", page, flags=re.M)
    row = f"| {metric} | {bad} | {good} |"
    require(parts[1::2] == SECTIONS and all(v.strip() for v in parts[2::2])
            and f"`{name}`" in parts[0] and row in parts[14].splitlines()
            and f"../{GUIDE.as_posix()}" in parts[0] and f"/{ident}." in parts[-1], path)
    title = page.splitlines()[0].removeprefix("# ")
    line = f"| [{title}](../../{path}) " + row
    require(line in guide.splitlines(), "专题未同步 " + name)
    return line.replace("../../cases/", "../cases/")


def check(root, runs, archive=None):
    records = [r for r in runs if r.get("source") == GUIDE.as_posix()]
    if not records and not (root / GUIDE).exists() and not (root / RAW / "Controls-CI.json").exists():
        return []
    local, = [r for r in records if r["kind"] == "local"]
    ci, = [r for r in records if r["kind"] == "ci"]
    demo, = [r for r in runs if r.get("kind") == "ci" and r["repository"] == "gonglei007/GGFramework-Demo"]
    snap = ci["measurement"]
    require(len(records) == 2 and local["revision"] == snap["revision"] and local["date"] == snap["date"]
            and ci["inputs"] == [LAB.as_posix(), (LAB.parent / "settlement").as_posix(),
                                 (LAB.parents[1] / "3.2.1.服务端底层架构/server_recovery").as_posix()], "来源")
    for r in records:
        require(r["repository"] == "gonglei007/GameDevMind" and r["level"] == "component" and r["topics"].keys() == {"6.1.1", "3.2.5"}, "服务端范围")
        for ident, stage in (("6.1.1", "reconnect-control"), ("3.2.5", "region-control")):
            item = r["topics"][ident]
            require(item["stage"] == stage + ("-ci" if r == ci else ""), "实验阶段")
            if r == ci:
                require(item["step"] == STEP, "缺少回归步骤")
                if ci["revision"] == snap["revision"]:
                    require(ci["run_id"] == snap["run_id"] and ci["attempt"] == snap["attempt"]
                            and item["jobs"] == [snap["job"]], "作业不一致")
    guide = (root / GUIDE).read_text(encoding="utf-8-sig")
    for label, data in samples(root, snap, archive).items():
        require(f"Controls-{label}.json" in guide and f"Python {data['python']}" in guide
                and f"SQLite {data['sqlite']}" in guide, "环境或原始记录")
    unity = json.loads((root / RAW / "Unity-Demo.json").read_bytes())
    stage, = [s for s in unity["stages"] if s["name"] == "core-editmode"]
    job, = demo["topics"]["4.3.3"]["jobs"]
    timing = editmode(stage["reports"])
    require(unity["commit"] == demo["revision"] and timing in guide
            and f"/blob/{demo['revision']}/{TESTS}" in guide
            and f"/actions/runs/{demo['run_id']}/job/{job}" in guide
            and f"/actions/runs/{snap['run_id']}/job/{snap['job']}" in guide, "版本、计时或作业链接")
    return ["### 失败案例与反向验证", "",
            "[七组对照与复现步骤](工程专题/失败案例与反向验证.md) · 五组 Unity EditMode、两组 TCP 与 SQLite。"
            "错误侧须复现指定症状，修复侧须通过原约束。复用已登记的作业，不按观测条数累计。", "",
            "| 案例 | 观察量 | 错误侧 | 修复侧 |", "|---|---|---|---|",
            *(case_row(root, n, guide, demo["revision"]) for n in CASES), "",
            timing + "无图形编辑器计时，未测整帧或 GPU。", ""]


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path)
    root = Path(__file__).resolve().parents[2]
    registry = json.loads((root / "tools/check/runtime_evidence.json").read_bytes())
    print("\n".join(check(root, registry, parser.parse_args().archive)))
