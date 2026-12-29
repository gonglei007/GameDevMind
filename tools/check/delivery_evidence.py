"""Rebuild per-prefab signatures and compare them with the accepted file on disk."""
from hashlib import sha256
import json
from pathlib import Path
import re

from receipt_evidence import timestamp

RAW = Path("docs/工程实践/验证记录/Unity-Delivery.json")
GUIDE = Path("docs/工程专题/Unity资源依赖与交付验收实测.md")
STEP = "Verify content dependencies, change impact and delivery acceptance after Editor restart"
SCOPE = "资源依赖与交付验收"
TOPICS = {"4.1.1": ("editor-delivery", "三入口、九次观测、漏交与错绑拦截、重开复验")}
STAGES = {
    "baseline": ("基线", "ABC", "accepted"), "outside": ("草稿", "", "review"),
    "private": ("私有材质", "A", "review"), "shared": ("共享图", "AB", "review"),
    "settings": ("导入参数", "AB", "review"), "omitted": ("漏交", "", "missing"),
    "misbound": ("错绑", "B", "binding"), "fixed": ("修复", "B", "accepted"),
    "reopened": ("重开", "", "review"),
}
FILES = "A.prefab B.prefab C.prefab A.mat B.mat C.mat Shared.png Solo.png Draft.png".split()


def require(ok, reason):
    if not ok:
        raise ValueError(f"数字内容生产 · {reason}")


def digest(lines):
    return sha256("\n".join(lines).encode()).hexdigest()


def replay(data):
    rows, stamps = data["samples"], data["stamps"]
    require([row["stage"] for row in rows] == list(STAGES) and data["cleaned"] is True, "观测顺序或清理")
    versions, used = [], set()
    accepted = None
    for i, row in enumerate(rows):
        stage = row["stage"]
        _, expected, verdict = STAGES[stage]
        refs = row["versions"]
        require(len(refs) == len(FILES) and all(type(j) is int and 0 <= j < len(stamps) for j in refs), "版本索引")
        used.update(refs)
        assets = {stamps[j]["name"]: stamps[j] for j in refs}
        require(list(assets) == FILES, "资源顺序")
        ids = [data["run"], data["folderGuid"]] + [x["guid"] for x in assets.values()]
        require(len(set(ids)) == len(ids) and all(re.fullmatch("[a-f0-9]{32}", g) and int(g, 16) for g in ids), "标识")
        require(all(re.fullmatch("[a-f0-9]{64}", x[k]) for x in assets.values() for k in ("source", "meta")), "摘要")
        if versions:
            diff = {(name, k) for name in FILES for k in ("guid", "source", "meta")
                    if assets[name][k] != versions[-1][name][k]}
            edit = {"outside": "Draft.png", "private": "A.mat", "shared": "Shared.png",
                    "settings": "Shared.png", "misbound": "B.mat", "fixed": "B.mat"}.get(stage)
            require(diff == ({(edit, "meta" if stage == "settings" else "source")} if edit else set()), "变更范围")
        versions.append(assets)
        signatures, slots, paths = [], [], []
        for name in "ABC":
            texture = "Solo.png" if name == "C" or (stage == "misbound" and name == "B") else "Shared.png"
            deps = sorted([name + ".prefab", name + ".mat", texture])
            paths.append(",".join(deps))
            slots.append(assets[texture]["guid"])
            signatures.append(digest("|".join(assets[p][k] for k in ("name", "guid", "source", "meta")) for p in deps))
        require(row["paths"] == paths and row["slots"] == slots, "递归依赖或实际绑定")
        require(row["fingerprints"] == signatures, "入口摘要")
        require(row["pixel"] == ("FF0000FF" if i < 3 else "00FF00FF"), "导入像素")
        impact = "".join(k for j, k in enumerate("ABC") if not i or rows[i-1]["fingerprints"][j] != signatures[j])
        require(impact == row["changed"] == expected, "受影响入口")
        require(row["missing"] == ("Shared.png" if stage == "omitted" else "") and row["verdict"] == verdict, "验收")
        if verdict == "accepted":
            accepted = digest(signatures)
        require(row["live"] == accepted, "已验收清单")
    require(used == set(range(len(stamps))) and versions[4] == versions[7], "恢复或多余记录")
    require(rows[0]["live"] != accepted, "未更新交付")
    return rows


def table(data):
    lines = ["| 观测 | 变化入口 | 验收动作 | 生效清单 |", "| --- | --- | --- | --- |"]
    actions = {"review": "核对", "accepted": "写入", "missing": "拒绝缺件", "binding": "拒绝错绑"}
    for row in replay(data):
        label, _, _ = STAGES[row["stage"]]
        changed = "、".join(row["changed"]) or "无"
        version = "初版" if row["live"] == data["samples"][0]["live"] else "新版"
        lines.append(f"| {label} | {changed} | {actions[row['verdict']]} | {version} |")
    return "\n".join(lines)


def verify(root, run, after, before):
    raw = (root / RAW).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == run["delivery_sha256"], "记录摘要")
    data = json.loads(raw)
    require(data["revision"] == run["revision"] and "Unity " + data["unity"] == run["version"], "来源")
    require(timestamp(after) <= timestamp(data["startedUtc"]) < timestamp(data["finishedUtc"]) <= timestamp(before),
            "作业时间")
    jobs = run["topics"]["4.3.3"]["jobs"]
    topic = run["topics"].get("4.1.1", {})
    require(topic.get("jobs") == jobs and topic.get("stage") == TOPICS["4.1.1"][0]
            and topic.get("step") == STEP and topic.get("scope") == SCOPE, "作业步骤")
    guide = (root / GUIDE).read_text(encoding="utf-8-sig")
    base = f"https://github.com/{run['repository']}"
    source = f"{base}/blob/{run['revision']}"
    for token in (table(data), f"](../工程实践/验证记录/{RAW.name})",
                  f"]({base}/actions/runs/{run['run_id']}/job/{jobs[0]})",
                  f"]({source}/unity_project/Assets/FrameworkShowcase/Editor/DeliveryProbe.cs)",
                  f"]({source}/tools/ci/delivery_probe.py)", f"]({source}/documents/editor-delivery.md#复现)"):
        require(token in guide, "专题或回链")
    return data["samples"]


if __name__ == "__main__":
    print(table(json.loads((Path(__file__).resolve().parents[2] / RAW).read_bytes())))
