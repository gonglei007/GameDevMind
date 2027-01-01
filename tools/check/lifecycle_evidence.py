"""Replay the archived Unity room visits independently of the Demo gate."""
from hashlib import sha256
import json
from pathlib import Path
import re

from receipt_evidence import timestamp

RAW = Path("docs/工程实践/验证记录/Unity-Lifecycle.json")
GUIDE = Path("docs/工程专题/Unity场景生命周期与状态恢复实测.md")
STEP = "Verify additive scene lifecycle, actor reuse and checkpoint restoration"
SCOPE = "场景生命周期与状态恢复"
TOPICS = {"4.1.3": ("lifecycle-rooms", "六次卸载、同一角色复用与两次回访恢复")}


def require(ok, detail):
    if not ok:
        raise ValueError(f"场景生命周期 · {detail}")


def expect(row, phase, **fields):
    for field, value in fields.items():
        require(type(row.get(field)) is type(value) and row[field] == value, f"{phase} {field}")


def replay(data):
    baseline = data["before"]
    require(type(baseline) is int and baseline > 0, "场景基线")
    expect(data, "宿主", created=1, after=baseline, hostActive=True, pooled=0, listeners=0,
           destroyed=True, actorEvents="AESD" + "ED"*5 + "X")
    visits = data["visits"]
    require(isinstance(visits, list) and len(visits) == 6, "访问次数")
    for index, visit in enumerate(visits):
        # The third visit must derive from the first visit of this round alone.
        previous = visits[index - 2] if index % 3 == 2 else None
        x, hp = (previous["savedX"], previous["savedHp"]) if previous else (0, 100)
        n = index + 1
        expect(visit, f"第 {n} 次", key=("ABA", "BAB")[index//3][index%3], round=index//3+1,
               ticket=n, events="LRHU", roots=1, loaded=baseline+1, after=baseline, rootGone=True,
               sameInstance=True, parked=True, idle=1, hits=1, idleHits=0, idleX=0, idleHp=0,
               idleBlocked=True, staleBlocked=index != 0, restored=previous is not None,
               x=x, hp=hp, dx=n, savedX=x+n, savedHp=hp-5*n)
    return visits


def table(data):
    rows = ["| 轮次 | 房间 | 租用序号 | 入场 (X, HP) | 离场 (X, HP) | 来源 |",
            "| --- | --- | --- | --- | --- | --- |"]
    for v in replay(data):
        source = "回访恢复" if v["restored"] else "初始值"
        rows.append(f"| {v['round']} | {v['key']} | {v['ticket']} | ({v['x']}, {v['hp']}) "
                    f"| ({v['savedX']}, {v['savedHp']}) | {source} |")
    return "\n".join(rows)


def verify(root, run, after, before):
    raw = (root / RAW).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == run["lifecycle_sha256"], "摘要")
    data = json.loads(raw)
    expect(data, "环境", revision=run["revision"], graphics="Direct3D11", unity=run["version"].removeprefix("Unity "))
    require(re.fullmatch("[a-f0-9]{32}", data["run"]), "运行标识")
    require(timestamp(after) <= timestamp(data["startedUtc"]) < timestamp(data["finishedUtc"]) <= timestamp(before),
            "时间顺序")
    jobs = run["topics"]["4.3.3"]["jobs"]
    expect(run["topics"].get("4.1.3", {}), "登记", jobs=jobs, step=STEP, scope=SCOPE, stage=TOPICS["4.1.3"][0])
    guide = (root / GUIDE).read_text(encoding="utf-8-sig")
    base = f"https://github.com/{run['repository']}"
    code = f"{base}/blob/{run['revision']}"
    for token in (table(data), f"](../工程实践/验证记录/{RAW.name})",
                  f"]({base}/actions/runs/{run['run_id']}/job/{jobs[0]})",
                  f"]({code}/unity_project/Assets/FrameworkShowcase/LifecyclePlayer.cs)",
                  f"]({code}/unity_project/Assets/FrameworkShowcase/LifecycleActor.cs)",
                  f"]({code}/tools/ci/lifecycle.py)"):
        require(token in guide, "专题数据或来源")
    return data["visits"]


if __name__ == "__main__":
    print(table(json.loads((Path(__file__).resolve().parents[2] / RAW).read_bytes())))
