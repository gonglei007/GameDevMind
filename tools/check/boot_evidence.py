"""Rebuild ownership and listener state from five attempts in one Windows Player."""
from hashlib import sha256
import json
from pathlib import Path
import re

from receipt_evidence import timestamp

RAW = Path("docs/工程实践/验证记录/Unity-Boot.json")
GUIDE = Path("docs/工程专题/Unity客户端启动与退出恢复实测.md")
STEP = "Verify startup prerequisites, rollback, late session and host teardown in Windows Player"
SCOPE = "启动依赖与退出恢复"
TOPICS = {"3.1.1": ("player-boot", "五次启动、两次迟到、两种退出、九次观测")}
# Observation, description, attempt, state, stage, completed steps, acquisitions, releases.
POINTS = [
    ("invalid", "配置版本错误", 1, "Failed", "config", 0, "", ""),
    ("rollback", "大厅创建后异常", 2, "Failed", "lobby", 2, "csl", "lsc"),
    ("waiting", "等待会话", 3, "Running", "session", 1, "c", ""),
    ("cancel", "主动取消", 3, "Cancelled", "session", 1, "", "c"),
    ("ready", "重试成功", 4, "Succeeded", "", 3, "csl", "c"),
    ("late", "旧会话返回", 3, "Cancelled", "session", 1, "s", "s"),
    ("exit", "销毁已启动宿主", 4, "Succeeded", "", 3, "", "ls"),
    ("closing", "新宿主等待会话", 5, "Running", "session", 1, "c", ""),
    ("closed", "销毁后返回", 5, "Cancelled", "session", 1, "s", "cs"),
]
NAMES = {"c": "config", "s": "session", "l": "lobby"}


def require(ok, reason):
    if not ok:
        raise ValueError("启动恢复 · " + reason)


def replay(data):
    require(set(data) == {"run", "unity", "graphics", "samples", "revision", "startedUtc", "finishedUtc"}
            and re.fullmatch("[a-f0-9]{32}", data["run"]) and data["graphics"] == "Direct3D11", "环境与字段")
    rows = data["samples"]
    require(len(rows) == len(POINTS), "观测数量")
    live = []
    stale = destroyed = transfers = 0
    for row, (point, label, attempt, state, stage, completed, add, remove) in zip(rows, POINTS):
        live.extend(f"{attempt}.{NAMES[k]}" for k in add)
        released = [f"{attempt}.{NAMES[k]}" for k in remove]
        for key in released:
            live.remove(key)
        responders = [k for k in live if not k.endswith(".config")]
        destroyed += point in ("exit", "closed")
        stale += point in ("late", "closed")
        transfers += point == "ready"
        calls = list(NAMES.values())[:completed + 1]
        error = {"invalid": "InvalidDataException", "rollback": "InvalidOperationException"}.get(point, "")
        expected = dict(point=point, completed=completed, error=error, state=state, stage=stage,
                        entered=",".join(calls), released=",".join(released), objects=len(live),
                        listeners=len(responders), responses=",".join(responders), ownersDestroyed=destroyed,
                        transfers=transfers, staleRejected=stale, cancellations=stale)
        require(row == expected and all(type(row[k]) is type(v) for k, v in expected.items()), label)
    return rows


def table(data):
    lines = ["| 尝试与观测 | 完成阶段 | 本次释放 | 存活 / 订阅 |", "|---|---:|---|---:|"]
    for row, (_, label, number, *_) in zip(replay(data), POINTS):
        freed = row["released"].replace(",", " → ") or "无"
        lines.append(f"| {number} · {label} | {row['completed']}/3 | {freed} | {row['objects']} / {row['listeners']} |")
    return "\n".join(lines)


def verify(root, run, after, before):
    raw = (root / RAW).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == run["boot_sha256"], "记录摘要")
    data = json.loads(raw)
    require(data["revision"] == run["revision"] and data["unity"] == "6000.7.0f1"
            and "Unity " + data["unity"] == run["version"], "来源")
    require(timestamp(after) <= timestamp(data["startedUtc"]) < timestamp(data["finishedUtc"]) <= timestamp(before),
            "作业时间")
    jobs = run["topics"]["4.3.3"]["jobs"]
    require(run["topics"].get("3.1.1") == dict(jobs=jobs, stage="player-boot", scope=SCOPE, step=STEP), "作业步骤")
    # Retain the previous Editor witness when moving the topic to the dedicated Player report.
    stages = json.loads((root / RAW.with_name("Unity-Demo.json")).read_bytes())["stages"]
    witness = "PASS: Scope scene commit destroys a replaced asset exactly once after the last hold"
    require(any(witness in r.get("assertions", []) for s in stages if s["name"] == "editor-startup"
                for r in s["reports"]), "既有 Editor 启动断言")
    guide = (root / GUIDE).read_text(encoding="utf-8-sig")
    base = f"https://github.com/{run['repository']}"
    source = f"{base}/blob/{run['revision']}"
    for token in (table(data), f"](../工程实践/验证记录/{RAW.name})",
                  f"]({base}/actions/runs/{run['run_id']}/job/{jobs[0]})",
                  f"]({source}/unity_project/Assets/FrameworkShowcase/ClientBootRecoveryPlayer.cs)",
                  f"]({source}/tools/ci/boot.py)", f"]({source}/documents/player-boot.md#复现)"):
        require(token in guide, "专题或回链")
    return data["samples"]


if __name__ == "__main__":
    print(table(json.loads((Path(__file__).resolve().parents[2] / RAW).read_bytes())))
