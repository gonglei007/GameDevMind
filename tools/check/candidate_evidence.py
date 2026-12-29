"""Reconcile a simulated review with Unity admission and the bundle actually reopened."""
from hashlib import sha256
import json
from pathlib import Path
import re

from receipt_evidence import timestamp

RAW = Path("docs/工程实践/验证记录/Unity-Candidate.json")
GUIDE = Path("docs/工程专题/Unity候选资源复核与交付隔离实测.md")
STEP = "Verify candidate approval, Unity admission and isolated bundle delivery"
SCOPE = "候选资源复核与交付隔离"
TOPICS = {"4.1.2": ("editor-candidate", "十次观测、三次构建、混入备注拒收、重开读回")}
# Immutable hashes of the two 8x8 PNG test inputs and their decoded RGBA pixels.
PNG = {"a": "51490b00845ed2df527d71ef2445e506a397091b8eeba76ec0b773275dee315d",
       "b": "626afd42bd800efb92fdc1152eb07c9ff88fb9f18cd6b75d07a128f2202ca100"}
RGBA = {"a": "d8519e0fb157e1a6bfdb3a6d5b9aab06d3882053bb0a191bac917e99d6670b99",
        "b": "67b31f2c6ccb2fa8c8ef788376cd6cb4793098f954dbb6caa5d3ee626ead3476"}
ORIGIN = {k: sha256(("fixture-origin-" + k).encode()).hexdigest() for k in PNG}
ORIGIN[""] = ""
CASES = {
    "draft": ("初稿待审", "a", "a", "a", "pending"),
    "first": ("初稿获批", "a", "a", "a", "published"),
    "edited": ("只换图", "b", "a", "a", "content-changed"),
    "reused": ("只换来源", "a", "b", "a", "source-changed"),
    "unknown": ("来源为空", "a", "", "a", "no-source"),
    "unsigned": ("复核人空白", "b", "b", "b", "no-reviewer"),
    "waiting": ("新稿待审", "b", "b", "b", "pending"),
    "leak": ("新稿获批，混入备注", "b", "b", "b", "blocked"),
    "fixed": ("去掉备注重建", "b", "b", "b", "published"),
    "reopen": ("重开工程", "b", "b", "b", "reopened"),
}


def require(ok, why):
    if not ok:
        raise ValueError("候选图复核 · " + why)


def replay(data):
    require(set(data) == {"unity", "revision", "run", "folderGuid", "cleaned", "samples",
                          "startedUtc", "finishedUtc"} and data["cleaned"] is True, "清理或报告字段")
    rows = data["samples"]
    require([r["stage"] for r in rows] == list(CASES), "顺序")
    guid = rows[1]["guid"]
    ids = {data["run"], data["folderGuid"], guid}
    require(len(ids) == 3 and all(re.fullmatch("[0-9a-f]{32}", i) and int(i, 16) for i in ids), "资产标识")
    path = "assets/candidateprobe_" + data["run"] + "/"
    imported = live = ""
    for row in rows:
        stage = row["stage"]
        label, image, origin, review, outcome = CASES[stage]
        signed = stage != "unsigned"
        state = "pending" if stage in ("draft", "waiting") else "approved"
        assets = []
        if stage in ("first", "leak", "fixed", "reopen"):
            imported = PNG[image]
            assets = [path + "skill.png"]
            if stage == "leak":
                assets.insert(0, path + "review.txt")
        if stage in ("first", "fixed"):
            require(re.fullmatch("[0-9a-f]{64}", row["live"]) and int(row["live"], 16)
                    and row["live"] != live, "包未更新")
            live = row["live"]
        expected = dict(stage=stage, content=PNG[image], origin=ORIGIN[origin],
                        reviewContent=PNG[review], reviewOrigin=ORIGIN[review], state=state,
                        reviewer=signed, result=outcome, guid=guid if imported else "",
                        imported=imported, live=live, entries=assets, pixels=RGBA[image] if assets else "")
        require(row == expected and row["reviewer"] is signed, label)
    return rows


def table(data):
    rows = replay(data)
    lines = ["| 观测 | 入库图 | 本次读到的包内资源 | 生效包 |", "| --- | --- | --- | --- |"]
    for row in rows:
        image = next((k.upper() for k, v in PNG.items() if row["imported"] == v), "无")
        assets = ["未打包", "仅图标", "图标和备注"][len(row["entries"])]
        version = ("A" if row["live"] == rows[1]["live"] else "B") if row["live"] else "无"
        lines.append(f"| {CASES[row['stage']][0]} | {image} | {assets} | {version} |")
    return "\n".join(lines)


def verify(root, run, after, before):
    raw = (root / RAW).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == run["candidate_sha256"], "记录摘要")
    data = json.loads(raw)
    require(data["revision"] == run["revision"] and "Unity " + data["unity"] == run["version"], "来源")
    require(timestamp(after) <= timestamp(data["startedUtc"]) < timestamp(data["finishedUtc"]) <= timestamp(before),
            "作业时间")
    jobs = run["topics"]["4.3.3"]["jobs"]
    topic = run["topics"].get("4.1.2", {})
    require(topic.get("jobs") == jobs and topic.get("stage") == TOPICS["4.1.2"][0]
            and topic.get("step") == STEP and topic.get("scope") == SCOPE, "作业步骤")
    guide = (root / GUIDE).read_text(encoding="utf-8-sig")
    base = f"https://github.com/{run['repository']}"
    source = f"{base}/blob/{run['revision']}"
    for token in (table(data), f"](../工程实践/验证记录/{RAW.name})",
                  f"]({base}/actions/runs/{run['run_id']}/job/{jobs[0]})",
                  f"]({source}/unity_project/Assets/FrameworkShowcase/Editor/CandidateArtReviewProbe.cs)",
                  f"]({source}/tools/ci/candidate_probe.py)", f"]({source}/documents/editor-candidate.md#复现)"):
        require(token in guide, "专题或回链")
    return data["samples"]


if __name__ == "__main__":
    print(table(json.loads((Path(__file__).resolve().parents[2] / RAW).read_bytes())))
