"""Replay the two GGResource release orders and verify their published source."""
from hashlib import sha256
import json
from pathlib import Path
import re

from receipt_evidence import timestamp

RAW = Path("docs/工程实践/验证记录/Unity-Leases.json")
GUIDE = Path("docs/工程专题/Unity共享资源与异步取消实测.md")
STEP = "Verify shared resource leases, cancelled waits and late asset delivery"
SCOPE = "共享资源与异步取消"
TOPICS = {"4.1.4": ("resource-leases", "两轮异步取消、迟到交付与反向释放")}


def require(ok, detail):
    if not ok:
        raise ValueError(f"共享资源 · {detail}")


def replay(data):
    trials = data["trials"]
    require(isinstance(trials, list) and len(trials) == 2, "释放顺序不完整")
    for row, first in zip(trials, ("map", "quest")):
        require(row["first"] == first and row["order"] == "RCXNL", "时序")
        for field in ("pending", "shared", "oldGone", "current", "survivor",
                      "copyGone", "originalAlive", "unloaded"):
            require(row[field] is True, f"{first} {field}")
        for field, n in (("reads", 2), ("cancelled", 0), ("obsolete", 0), ("oldDone", 0),
                         ("done", 1), ("map", 1), ("quest", 1), ("entries", 0)):
            require(type(row[field]) is int and row[field] == n, f"{first} {field}")
        # A repeated return consumes no additional handle.
        owners = {name for name in ("map", "quest") if row[name]}
        for key, closed in (("holds", None), ("remaining", first), ("finalHolds", "quest" if first == "map" else "map")):
            owners.discard(closed)
            require(type(row[key]) is int and row[key] == len(owners), f"{first} {key}")
    return trials


def table(data):
    rows = ["| 先归还 | 异步读取 | 地图 / 任务栏回调 | 已取消 / 旧组回调 | 持有数 | 最终缓存 |",
            "| --- | --- | --- | --- | --- | --- |"]
    for row in replay(data):
        label = "地图" if row["first"] == "map" else "任务栏"
        rows.append(f"| {label} | {row['reads']} | {row['map']} / {row['quest']} "
                    f"| {row['cancelled']} / {row['obsolete']} | {row['holds']} → {row['remaining']} "
                    f"→ {row['finalHolds']} | {row['entries']} |")
    return "\n".join(rows)


def verify(root, run, after, before):
    raw = (root / RAW).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == run["leases_sha256"], "摘要")
    data = json.loads(raw)
    require(data["revision"] == run["revision"] and data["graphics"] == "Direct3D11"
            and "Unity " + data["unity"] == run["version"] and re.fullmatch("[a-f0-9]{32}", data["run"]), "来源")
    require(timestamp(after) <= timestamp(data["startedUtc"]) < timestamp(data["finishedUtc"]) <= timestamp(before),
            "时间顺序")
    jobs = run["topics"]["4.3.3"]["jobs"]
    topic = run["topics"].get("4.1.4", {})
    require(topic.get("jobs") == jobs and topic.get("stage") == TOPICS["4.1.4"][0]
            and topic.get("step") == STEP and topic.get("scope") == SCOPE, "作业步骤")
    guide = (root / GUIDE).read_text(encoding="utf-8-sig")
    base = f"https://github.com/{run['repository']}"
    code = f"{base}/blob/{run['revision']}"
    for token in (table(data), f"](../工程实践/验证记录/{RAW.name})",
                  f"]({base}/actions/runs/{run['run_id']}/job/{jobs[0]})",
                  f"]({code}/unity_project/Assets/FrameworkShowcase/LeasePlayer.cs)",
                  f"]({code}/tools/ci/leases.py)"):
        require(token in guide, "专题数据或来源")
    return data["trials"]


if __name__ == "__main__":
    print(table(json.loads((Path(__file__).resolve().parents[2] / RAW).read_bytes())))
