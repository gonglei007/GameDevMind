"""Replay Unity's asset moves independently of the Editor assertions."""
from hashlib import sha256
import json
from pathlib import Path
import re

from receipt_evidence import timestamp

RAW = Path("docs/工程实践/验证记录/Unity-Rename.json")
GUIDE = Path("docs/工程专题/Unity批量改名与引用保持实测.md")
STEP = "Verify Editor batch rename, GUID bindings and recovery across restarts"
SCOPE = "批量改名与引用保持"
TOPICS = {"4.2.1": ("editor-rename", "三次启动、两次冲突拦截、逆序恢复与互换")}
STAGES = [
    ("initial", "保存", 0), ("duplicate", "重名", 0), ("occupied", "占用", 0),
    ("partial", "中断", 3), ("restored", "回滚", 6), ("recovered", "重开", 6),
    ("swapped", "互换", 10), ("reopened", "再开", 10),
]


def require(ok, reason):
    if not ok:
        raise ValueError(f"批量改名 · {reason}")


def replay(data):
    ids = [data[k] for k in ("run", "folderGuid", "prefabGuid", "left", "right", "reserved")]
    require(len(set(ids)) == len(ids) and all(re.fullmatch("[0-9a-f]{32}", x) and int(x, 16) for x in ids), "标识")
    require(data["cleaned"] is True, "临时目录")
    rows, steps = data["samples"], data["steps"]
    require(len(rows) == len(STAGES) and len(steps) == 10, "观测数或移动数")
    require(steps[:3] == ["A>T0", "B>T1", "T0>B"], "故障位置")
    require(steps[3:6] == [">".join(step.split(">")[::-1]) for step in reversed(steps[:3])], "逆序回滚")
    require(steps[6:] == steps[:3] + ["T1>A"], "完整重试")
    assets = {"A": data["left"], "B": data["right"], "Held": data["reserved"]}
    last = 0
    for row, (stage, _, count) in zip(rows, STAGES):
        require(row["stage"] == stage and type(row["moves"]) is int and row["moves"] == count, "顺序或写入次数")
        for move in steps[last:count]:
            source, target = move.split(">")
            require(source in assets and target not in assets, "移动冲突")
            assets[target] = assets.pop(source)
        last = count
        require(row["occupied"] == assets["Held"], "非目标资源")
        for name, slot, original in (("first", "slot0", "left"), ("second", "slot1", "right")):
            path = next(key for key, guid in assets.items() if guid == data[original])
            require(row[name] == path + ".mat" and row[slot] == data[original], "路径或材质槽")
    return rows


def table(data):
    lines = ["| 进程 | 观测 | 原 A / 原 B | 累计移动 |", "| --- | --- | --- | --- |"]
    for i, row in enumerate(replay(data)):
        phase = 1 if i < 5 else 2 if i < 7 else 3
        names = " / ".join(row[key][:-4] for key in ("first", "second"))
        lines.append(f"| {phase} | {STAGES[i][1]} | {names} | {row['moves']} |")
    return "\n".join(lines)


def verify(root, run, after, before):
    raw = (root / RAW).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == run["rename_sha256"], "记录摘要")
    data = json.loads(raw)
    require(data["revision"] == run["revision"] and "Unity " + data["unity"] == run["version"], "来源")
    require(timestamp(after) <= timestamp(data["startedUtc"]) < timestamp(data["finishedUtc"]) <= timestamp(before),
            "作业时间")
    jobs = run["topics"]["4.3.3"]["jobs"]
    topic = run["topics"].get("4.2.1", {})
    require(topic.get("jobs") == jobs and topic.get("stage") == TOPICS["4.2.1"][0]
            and topic.get("step") == STEP and topic.get("scope") == SCOPE, "作业步骤")
    guide = (root / GUIDE).read_text(encoding="utf-8-sig")
    base = f"https://github.com/{run['repository']}"
    source = f"{base}/blob/{run['revision']}"
    for token in (table(data), f"](../工程实践/验证记录/{RAW.name})",
                  f"]({base}/actions/runs/{run['run_id']}/job/{jobs[0]})",
                  f"]({source}/unity_project/Assets/FrameworkShowcase/Editor/RenameProbe.cs)",
                  f"]({source}/tools/ci/rename_probe.py)", f"]({source}/documents/editor-rename.md#复现)"):
        require(token in guide, "专题或回链")
    return data["samples"]


if __name__ == "__main__":
    print(table(json.loads((Path(__file__).resolve().parents[2] / RAW).read_bytes())))
