"""Verify the two Unity Editor sessions and their published asset trace."""
from hashlib import sha256
import json
from pathlib import Path
import re

from receipt_evidence import timestamp

RAW = Path("docs/工程实践/验证记录/Unity-Import.json")
GUIDE = Path("docs/工程专题/Unity资源导入与错误恢复实测.md")
STEP = "Verify Unity texture import, rollback and prefab binding after Editor restart"
SCOPE = "资源导入与错误恢复"
TOPICS = {"4.2.2": ("editor-import", "两次启动、六次读回、一次回滚与一次重试")}
STAGES = {"original": "初始导入", "rejected": "尺寸拒收", "replaced": "覆盖后", "restored": "恢复后",
          "reopened": "重开后", "published": "重试成功"}


def require(ok, reason):
    if not ok:
        raise ValueError(f"资源导入 · {reason}")


def replay(data):
    for key, expected in {"writes": 2, "restores": 1, "rejectedWidth": 8, "rejectedHeight": 4}.items():
        require(type(data[key]) is int and data[key] == expected, key)
    require(data["cleaned"] is True, "清理")
    rows = data["samples"]
    require([row["stage"] for row in rows] == list(STAGES), "观测顺序")
    ids = [data["run"], data["folderGuid"], rows[0]["guid"]]
    require(len(set(ids)) == 3 and all(re.fullmatch("[0-9a-f]{32}", key) for key in ids), "标识")
    old, new = rows[0]["sha256"], rows[2]["sha256"]
    require(old != new and all(re.fullmatch("[0-9a-f]{64}", key) for key in (old, new)), "新旧摘要")
    for row in rows:
        updated = row["stage"] in ("replaced", "published")
        require(row["sha256"] == (new if updated else old), "PNG 字节")
        require(row["pixel"] == ("00FF00FF" if updated else "FF0000FF"), "采样颜色")
        require(row["guid"] == ids[-1] and row["linked"] is True, "预制体引用")
        require(all(type(row[k]) is int and row[k] == 4 for k in ("width", "height")), "目标尺寸")
    return rows


def table(data):
    lines = ["| 进程 | 观测点 | PNG 摘要前 12 位 | 左下角像素 | 预制体指向 |", "| --- | --- | --- | --- | --- |"]
    for i, row in enumerate(replay(data)):
        color = "红" if row["pixel"] == "FF0000FF" else "绿"
        lines.append(f"| {1 if i < 4 else 2} | {STAGES[row['stage']]} | `{row['sha256'][:12]}` | {color} | 原 GUID |")
    return "\n".join(lines)


def verify(root, run, after, before):
    raw = (root / RAW).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == run["import_sha256"], "记录摘要")
    data = json.loads(raw)
    require(data["revision"] == run["revision"] and "Unity " + data["unity"] == run["version"], "来源")
    require(timestamp(after) <= timestamp(data["startedUtc"]) < timestamp(data["finishedUtc"]) <= timestamp(before),
            "作业时间")
    jobs = run["topics"]["4.3.3"]["jobs"]
    topic = run["topics"].get("4.2.2", {})
    require(topic.get("jobs") == jobs and topic.get("stage") == TOPICS["4.2.2"][0]
            and topic.get("step") == STEP and topic.get("scope") == SCOPE, "作业步骤")
    guide = (root / GUIDE).read_text(encoding="utf-8-sig")
    base = f"https://github.com/{run['repository']}"
    source = f"{base}/blob/{run['revision']}"
    for token in (table(data), f"](../工程实践/验证记录/{RAW.name})",
                  f"]({base}/actions/runs/{run['run_id']}/job/{jobs[0]})",
                  f"]({source}/unity_project/Assets/FrameworkShowcase/Editor/ImportRecovery.cs)",
                  f"]({source}/tools/ci/import_recovery.py)", f"]({source}/documents/editor-import.md#复现)"):
        require(token in guide, "专题或回链")
    return data["samples"]


if __name__ == "__main__":
    print(table(json.loads((Path(__file__).resolve().parents[2] / RAW).read_bytes())))
