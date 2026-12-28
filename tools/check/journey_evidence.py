"""Evidence from one Demo checkout. Keep a USB run separate from the CI build."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re

from evidence import ANDROID_REPORT, DEMO, digest, validate_build

ROOT = Path(__file__).resolve().parents[2]
GUIDE = Path("docs/工程专题/GGFramework完整业务流程与真机验证.md")
DESKTOP = ANDROID_REPORT.with_name("Unity-Demo.json")
LOCAL = ANDROID_REPORT.with_name("Android-LocalBuild.json")
PHONE = ANDROID_REPORT.with_name("Android-Phone.json")
ORDER = [
    "Journey Fallback v1 remains readable in the lobby and releases on exit",
    "Journey Online handoff owns v2 data account and home",
    "Journey Resume keeps the same lobby and session at cursor four",
    "Journey Account B enters home without the retired room or window",
    "Journey Battle 1 ends once and returns all round resources",
    "Journey Battle 2 ends once and returns all round resources",
    "Journey Battle 3 ends once and returns all round resources",
    "Journey Three rounds keep one live subscription and the lobby baseline",
]
PATHS = ("登录进入大厅", "切换帐号", "连续三局", "更新回退", "后台断线恢复")
STARTUP_COUNT, HOT_COUNT = 97, 115
LOGIN_MODES = ("Online", "RejectAuthentication", "RejectAuthentication", "OnlineHeld", "OnlineHeld", "Online")
HOT = ("PASS: Native HTTP loader ", "PASS: Hot update ", "PASS: Release ")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def desktop(data):
    """Compare actual witnesses, not only report totals or subset names."""
    def rows(name):
        stage, = [s for s in data["stages"] if s["name"] == name]
        report, = stage["reports"]
        values = report["assertions"]
        require(stage["exitCode"] == 0 and stage.get("timedOut", False) is False
                and report["passedAssertions"] == len(values), name)
        required = ["PASS: " + v for v in report["requiredEvidence"]]
        if name.endswith("-startup"):
            require(sorted(values) == sorted(required), "启动结果和契约不符")
        else:
            require(sorted(v for v in values if v.startswith(HOT)) ==
                    sorted(v for v in required if v.startswith(HOT)), "热更结果和契约不符")
        return values

    expected = None
    for side in ("editor", "player"):
        startup = rows(side + "-startup")
        hot = [r for r in rows(side + "-smoke") if r.startswith(HOT)]
        require(len(set(startup)) == len(startup) == STARTUP_COUNT
                and len(set(hot)) == len(hot) == HOT_COUNT,
                "启动或热更报告缺项或重复")
        require([r for r in startup if r.startswith("PASS: Journey ")] ==
                ["PASS: " + r for r in ORDER], "业务流程遗漏或乱序")
        require(all("PASS: " + witness in startup for witness in (
            "CsAsync serial configuration reaches the selected lobby panel",
            "CsAsync holds exactly two of four resource slots",
            "CsAsync switching GGUI pages cancels queued work and ignores late results",
            "CsAsync loads real text assets in input order",
            "CsAsync publishes once on the Unity main thread",
            "CsAsync leaving the tab cancels the page batch",
            "Lobby detaches subscriptions and resource ownership during shutdown",
            "Lobby still clears effects, cache, event listeners and pooled objects after a release failure",
            "Online lobby reads a protected profile with the handed-off session",
            "Reconnect isolation Only the new account receives its first live score update",
            "Online recovery avoids duplicate credit and keeps the new subscription live",
            "Startup rejects corrupt v3 and reads retained v1")), "业务路径缺少配套断言")
        require(all(f"PASS: Release protected login {i} {mode} reached the server exactly once" in hot
                    for i, mode in enumerate(LOGIN_MODES, 1)), "受保护登录缺少单次到达断言")
        require(all("PASS: " + witness in hot for witness in (
            "Release download resumes a partial file across owners with exact byte progress",
            "Release download aborts a stalled response on inactivity",
            "Release download keeps a slow stream alive while it makes progress",
            "Release set never acknowledges a server rollback when persistence is blocked",
            "Release set keeps the server rollback across two offline restarts",
            "Release protection keeps the sequence floor across offline restarts",
            "Release protection never restores a withdrawn set when the safe copy is corrupt",
            "Release protection quarantines repeated startup failures and recovers the healthy runtime",
            "Release set restores both committed pointers from a backup after truncation",
            "Release repairs corrupt selectors with a verified package and preserves the sequence floor",
            "Release Lua instruction limit stops a looping candidate and retains the live VM",
            "Release Lua heap limit rejects a growing table without committing it",
            "Release Lua result validation rejects fractional rewards before committing",
            "Release executes the first Lua patch in ToLua",
            "Release set reopens all v2 groups offline after rejected updates",
            "Release set rolls back table Bundle and Lua together offline")), "缺少下载、回退或 Lua 断言")
        actual = set(startup + hot)
        require(len(actual) == STARTUP_COUNT + HOT_COUNT and (expected is None or actual == expected), "两端证据不一致")
        expected = actual
    return expected


def compare_contract(data, contract):
    """Bind the archived startup and hot-update witnesses to both pinned suites."""
    expected = desktop(data)
    for side in ("editor", "player"):
        selected = []
        for kind in ("startup", "smoke"):
            name = side + "-" + kind
            stage, = [s for s in contract["stages"] if s["name"] == name]
            report, = stage["reports"]
            values = ["PASS: " + item for item in report["required"]]
            if kind == "startup":
                require([r for r in values if r.startswith("PASS: Journey ")] ==
                        ["PASS: " + r for r in ORDER], "远端流程顺序不一致")
            selected.extend(r for r in values if kind == "startup" or r.startswith(HOT))
        require(len(selected) == len(expected) and set(selected) == expected, "远端断言与归档不一致")


def usb(run, build_report, phone, expected):
    """Consume the operator-reviewed pair, never a modified CI android.json."""
    for report in (build_report, phone):
        require(set(report) == {"schemaVersion", "repository", "commit", "unityVersion",
                                "build", "deviceRun", "finishedUtc"}
                and type(report["schemaVersion"]) is int and report["schemaVersion"] == 1 and report["repository"] == DEMO
                and report["commit"] == run["revision"]
                and "Unity " + report["unityVersion"] == run["version"], "手机提交或环境不符")
    start, end = (datetime.fromisoformat(r["finishedUtc"]) for r in (build_report, phone))
    require(start.astimezone(timezone(timedelta(hours=8))).date().isoformat() >= run["date"]
            and start.utcoffset() == end.utcoffset() == timedelta(0)
            and start < end <= datetime.now(timezone.utc), "手机时间顺序错误")
    build = validate_build(run, build_report["build"])
    validate_build(run, phone["build"])
    require(build_report["deviceRun"] == {"result": "NotRun"} and build == phone["build"]
            and set(build) == {"abi", "backend", "metadata", "fixtureCount", "package", "launcher",
                               "toluaSha256", "rewardGuardSha256", "apkSha256", "bytes", "signatureVerified"}, "本地安装包不一致")
    result = phone["deviceRun"]
    require(set(result) == {"result", "device", "rounds", "installedSha256", "uninstalled"}
            and result["result"] == "Passed" and result["uninstalled"] is True
            and result["installedSha256"] == build["apkSha256"], "安装摘要或清理不完整")
    device = result["device"]
    require(set(device) == {"abi", "model", "sdk"} and device["abi"] == "arm64-v8a"
            and type(device["sdk"]) is int and device["sdk"] > 0
            and re.fullmatch(r"[\w .()+-]{1,90}", device["model"]) and device["model"].strip()
            and not re.search("generic|goldfish|ranchu|emulator|sdk_gphone|vbox|cuttlefish",
                              device["model"], re.I), "设备元数据不合格")
    rounds = result["rounds"]
    require(isinstance(rounds, list) and len(rounds) == 2, "需要两轮")
    for row in rounds:
        values = row["assertions"]
        require(set(row) == {"nonce", "pid", "stopped", "assertions"}
                and re.fullmatch("[a-f0-9]{32}", row["nonce"])
                and type(row["pid"]) is int and row["pid"] > 0 and row["stopped"] is True,
                "缺少进程、启动标识或强停确认")
        require(isinstance(values, list) and len(values) == len(expected) == STARTUP_COUNT + HOT_COUNT and set(values) == expected
                and [s for s in values if s.startswith("PASS: Journey ")] == ["PASS: " + s for s in ORDER],
                "真机启动、业务顺序或热更断言不一致")
    require(all(rounds[0][k] != rounds[1][k] for k in ("nonce", "pid")), "手机复用旧轮次")
    return {"model": device["model"], "sdk": device["sdk"],
            "date": end.astimezone(timezone(timedelta(hours=8))).date().isoformat()}


def pair(run, build, phone, expected):
    reports = [p.read_bytes().replace(b"\r\n", b"\n") for p in (build, phone)]
    local, mobile = map(json.loads, reports)
    result = usb(run, local, mobile, expected)
    return result, {"build_sha256": digest(reports[0]), "phone_sha256": digest(reports[1])}


def check(root, run):
    raw = (root / DESKTOP).read_bytes().replace(b"\r\n", b"\n")
    data = json.loads(raw)
    require(data["result"] == "Passed" and data["commit"] == run["revision"] and digest(raw) == run["results_sha256"],
            "流程来源不符")
    expected = desktop(data)
    text = (root / GUIDE).read_text(encoding="utf-8")
    job, = run["topics"]["4.3.3"]["jobs"]
    base = "https://github.com/" + DEMO
    require(f"{base}/actions/runs/{run['run_id']}/job/{job}" in text
            and f"{base}/blob/{run['revision']}/documents/cross-module-regression.md#从登录到连续重玩" in text
            and all(f"## {title}\n" in text for title in (*PATHS, "真机复测")), "专题缺流程或版本链接")
    if "device_pair" not in run:
        require(not any((root / p).exists() for p in (LOCAL, PHONE)), "存在未登记的真机记录")
        return None
    info, hashes = pair(run, root / LOCAL, root / PHONE, expected)
    ci = json.loads((root / ANDROID_REPORT).read_bytes())
    local = json.loads((root / LOCAL).read_bytes())
    for key in ("toluaSha256", "rewardGuardSha256"):
        require(ci["build"][key] == local["build"][key], f"真机原生库与固定提交不一致 {key}")
    require(run["device_pair"] == dict(hashes, physical_usb=True, date=info["date"])
            and run["device_pair"]["physical_usb"] is True, "真机登记或摘要不符")
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path)
    parser.add_argument("--phone", type=Path)
    args = parser.parse_args()
    if bool(args.build) != bool(args.phone):
        parser.error("--build 和 --phone 必须成对指定")
    runs = json.loads(Path(__file__).with_name("runtime_evidence.json").read_bytes())
    run, = (r for r in runs if r["repository"] == DEMO and r.get("kind") == "ci")
    if args.phone:
        expected = desktop(json.loads((ROOT / DESKTOP).read_bytes()))
        info, hashes = pair(run, args.build, args.phone, expected)
        print("仅预检，需人工确认 USB 真机与来源后登记", info, hashes)
    else:
        info = check(ROOT, run)
        print(f"Editor + Player · 5 条路径 · 各 {STARTUP_COUNT} + {HOT_COUNT} 项。USB", info or "NotRun")


if __name__ == "__main__":
    main()
