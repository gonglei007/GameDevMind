"""Reconstruct per-page delivery and ownership from both Win64 loader trials."""
from hashlib import sha256
import json
from pathlib import Path
import re

from receipt_evidence import timestamp

RAW = Path("docs/工程实践/验证记录/Unity-Scopes.json")
GUIDE = Path("docs/工程专题/Unity实现替换与作用域隔离实测.md")
STEP = "Verify interchangeable loaders, client scopes and teardown after a release fault"
SCOPE = "实现替换与作用域隔离"
TOPICS = {"4.3.1": ("client-scopes", "双向替换、三页隔离、正常与异常清理")}
PACKAGE = "com.gonglei.ggframework.ggclient.runtime"
REVISION = "284b9b17d03226c0cd9bedf2b5a51b06eb379ca0"
SOURCE = f"https://github.com/gonglei007/GGFramework-GGClient/blob/{REVISION}/ClientRuntime/Runtime"
STAGES = ("open", "close", "replace", "stop")
LABELS = ("打开两页", "关闭左页", "替换会话", "停止客户端")
PAGES = ("left", "right", "next")
SHOP = (
    "Shop batch uses CsAsync for limited icon dispatch",
    "Shop batch holds two pending reads and queues six",
    "Shop batch continues after a missing icon without a phantom hold",
    "Shop batch retry releases the old copies and owns all eight icons",
    "Shop batch serial mode peaks at one",
    "Shop batch four slots complete with independent icon holds",
    "Shop batch cancellation stops queued work and releases partial results",
    "Shop batch exit isolates late callbacks from the reopened catalog",
)


def require(ok, reason):
    if not ok:
        raise ValueError(f"客户端作用域 · {reason}")


def check_lock(lock):
    runtime = lock["dependencies"].get(PACKAGE, {})
    require(runtime.get("source") == "git" and runtime.get("hash") == REVISION and runtime.get("version") ==
            "https://github.com/gonglei007/GGFramework-GGClient.git?path=/ClientRuntime#runtime-v0.1.3",
            "ClientRuntime 来源")


def count(row, key, expected):
    require(type(row[key]) is int and row[key] == expected, key)


SMOKE_PHASES = (
    "play-mode core optional-core shop effects resources bundles groups files dns legacy-http "
    "legacy-download legacy-package hot-update budget navigation channel auth ownership websocket "
    "http lua complete"
).split()


def shop_timing(data):
    stage, = (s for s in data["stages"] if s["name"] == "editor-smoke")
    rows = stage.get("smokeTiming", [])
    require([row["phase"] for row in rows] == SMOKE_PHASES, "Editor 计时阶段")
    observations = stage["reports"][0]["assertions"]
    start = total = hot = 0
    for row in rows:
        require(all(type(row[k]) is int and row[k] >= 0 for k in
                    ("totalMs", "phaseMs", "gapMs", "hotMs", "leftMs", "checks", "delta")), "计时字段")
        require(abs(row["totalMs"] - total - row["phaseMs"]) <= 1 and row["gapMs"] <= row["phaseMs"] + 1
                and hot <= row["hotMs"] <= 240000, "阶段耗时")
        end = row["checks"]
        require(end - start == row["delta"] and end <= len(observations), "断言增量")
        if row["phase"] == "shop":
            require(all("PASS: " + item in observations[start:end] for item in SHOP), "商店断言跨阶段")
            shop = row
        start, total, hot = end, row["totalMs"], row["hotMs"]
    require(start == len(observations), "累计断言")
    return shop


def check_shop(data, contract=None):
    """Keep optional shop coverage separate from the mobile startup/hot-update suite."""
    for name in ("editor-smoke", "player-smoke"):
        def report(source):
            stage, = [s for s in source["stages"] if s["name"] == name]
            only, = stage["reports"]
            return only

        archive = report(data)
        groups = [archive["requiredEvidence"], [a.removeprefix("PASS: ") for a in archive["assertions"]]]
        if contract is not None:
            groups.append(report(contract)["required"])
        for group in groups:
            require(sorted(line for line in group if line.startswith("Shop batch ")) == sorted(SHOP),
                    name + " 商店异步断言缺失、替换或重复")


def replay(data):
    trials = data["trials"]
    require(isinstance(trials, list) and len(trials) == 2, "缺少双向替换")
    for fault, trial in enumerate(trials):
        sources = ["memory", "file"]
        require([trial["first"], trial["second"]] == (sources[::-1] if fault else sources), "读取顺序")
        require(trial["firstResult"] == trial["secondResult"] == "fire/flame", "技能内容")
        for key in ("memoryReads", "fileReads", "rejected"):
            count(trial, key, 2)
        for key in ("isolated", "replaced", "invalidated", "stopped"):
            require(trial[key] is True, key)
        count(trial, "errors", fault)
        count(trial, "releases", len(PAGES))
        count(trial, "ignored", len(PAGES))
        require(trial["order"] == "left,right,guard,left,module", "清理顺序")
        rows = trial["samples"]
        require([row["stage"] for row in rows] == list(STAGES), "时点")
        # One broadcast per observation. Reconstruct totals from the expected live set,
        # independently of the Player validator's fixed counter snapshots.
        hits = dict.fromkeys(PAGES, 0)
        for row, active in zip(rows, [("left", "right"), ("right",), ("next",), ()]):
            for page in active:
                hits[page] += 1
            for page, expected in hits.items():
                count(row, page, expected)
            count(row, "listeners", len(active))
            count(row, "objects", len(active))
            require(row["displayed"] == ("fire/flame" if "left" in active or "next" in active else ""), "左页内容")
    return trials


def table(data):
    trials = replay(data)
    lines = ["| 采样时点 | 订阅 / 对象 | 旧左 · 旧右 · 新左 |", "| --- | --- | --- |"]
    for label, row in zip(LABELS, trials[0]["samples"]):
        hits = " · ".join(str(row[p]) for p in PAGES)
        lines.append(f"| {label} | {row['listeners']} / {row['objects']} | {hits} |")
    return "\n".join(lines)


def verify(root, run, after, before):
    raw = (root / RAW).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == run["scopes_sha256"], "记录摘要")
    data = json.loads(raw)
    require(data["revision"] == run["revision"] and "Unity " + data["unity"] == run["version"]
            and data["graphics"] == "Direct3D11" and re.fullmatch("[a-f0-9]{32}", data["run"]), "来源")
    require(timestamp(after) <= timestamp(data["startedUtc"]) < timestamp(data["finishedUtc"]) <= timestamp(before),
            "作业时间")
    jobs = run["topics"]["4.3.3"]["jobs"]
    topic = run["topics"].get("4.3.1", {})
    require(topic.get("jobs") == jobs and topic.get("stage") == TOPICS["4.3.1"][0]
            and topic.get("step") == STEP and topic.get("scope") == SCOPE, "作业步骤")
    desktop = json.loads((root / RAW.with_name("Unity-Demo.json")).read_bytes())
    check_shop(desktop)
    shop_timing(desktop)
    guide = (root / GUIDE).read_text(encoding="utf-8-sig")
    base = f"https://github.com/{run['repository']}"
    source = f"{base}/blob/{run['revision']}"
    for token in (table(data), f"](../工程实践/验证记录/{RAW.name})",
                  f"]({base}/actions/runs/{run['run_id']}/job/{jobs[0]})",
                  f"]({source}/unity_project/Assets/FrameworkShowcase/ScopesPlayer.cs)",
                  f"]({source}/unity_project/Assets/FrameworkShowcase/ShowcaseSmoke.Shop.cs)",
                  f"]({source}/tools/ci/scopes.py)", f"]({source}/documents/player-scopes.md#复现)",
                  f"]({SOURCE}/GameClient.cs)", f"]({SOURCE}/ClientScope.cs)"):
        require(token in guide, "专题或回链")
    return data["trials"]


if __name__ == "__main__":
    print(table(json.loads((Path(__file__).resolve().parents[2] / RAW).read_bytes())))
