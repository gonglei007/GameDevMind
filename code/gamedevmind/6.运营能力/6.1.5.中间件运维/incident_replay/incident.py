"""在两个独立的 SQLite 库中回放同一批虚构比赛。时钟为离散步骤。"""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

LAB = Path(__file__).resolve().parents[3] / "3.研发能力/3.2.1.服务端底层架构/server_recovery"
sys.path.insert(0, str(LAB))
from arena import Arena
from drills import Alarm, steps_to_clear


CAPACITY = {"c7": 4, "c8": 1}
ROLES = ("red", "blue")


def snapshot(arena, group, tick, config, alarm):
    for role in ROLES:
        arena.admit(f"{role}-{tick}", role, 1, 5, tick)
    settled = arena.settle(tick, 2)
    confirmed = arena.consume(CAPACITY[config])
    pending, oldest, consistent = arena.observe(tick)
    # 一行是一名角色在步末的一次对照，未出现的展示记录保留为 null。
    views = [dict(role=role, truth=[rev, total], shown=None if shown is None else [shown, score])
             for role, rev, total, shown, score in arena.db.execute("""
                 SELECT s.role,s.revision,s.total,b.revision,b.total
                 FROM scores s LEFT JOIN board b ON s.role=b.role ORDER BY s.role""")]
    return dict(tick=tick, group=group, build="r42", config=config, budget=CAPACITY[config],
                settled=len(settled), confirmed=confirmed, pending=pending, oldest=oldest,
                consistent=consistent, alert=alarm.sample(pending, oldest, consistent),
                views=views)


def decision(history):
    """恢复评审要求最近两个连续步骤都有同版对照、持续输入和核账结果。"""
    if len(history) < 2:
        return "hold"
    previous, current = history[-2:]
    ticks = (previous.get("tick"), current.get("tick"))
    if any(type(t) is not int or t < 0 for t in ticks) or ticks[1] != ticks[0] + 1:
        return "hold"
    for step in (previous, current):
        for group in ("control", "canary"):
            row = step.get(group)
            if not isinstance(row, dict):
                return "hold"
            required = dict(group=group, tick=step["tick"], build="r42", config="c7",
                            budget=CAPACITY["c7"], settled=len(ROLES), pending=0, oldest=0)
            if any(type(row.get(k)) is not type(v) or row[k] != v for k, v in required.items()):
                return "hold"
            confirmed = row.get("confirmed")
            if type(confirmed) is not int or not len(ROLES) <= confirmed <= CAPACITY["c7"]:
                return "hold"
            if step is current and confirmed != len(ROLES):
                return "hold"
            if row.get("consistent") is not True or type(row.get("alert")) is not bool:
                return "hold"
            # 排空当步告警仍可能处于保持期，最后一个观察点必须已解除。
            if step is current and row["alert"]:
                return "hold"
            # 每人每步一场、每场一分。防止两张表同时停更。
            expected = [step["tick"] + 1] * 2
            views = row.get("views")
            if not isinstance(views, list) or len(views) != len(ROLES):
                return "hold"
            if any(not isinstance(v, dict) or v.get("truth") != expected
                   or v.get("shown") != expected for v in views):
                return "hold"
            if {v.get("role") for v in views} != set(ROLES):
                return "hold"
    return "review"


def impact(history, group):
    samples = mismatches = 0
    roles = set()
    for step in history:
        for view in step[group]["views"]:
            samples += 1
            if view["truth"] != view["shown"]:
                mismatches += 1
                roles.add(view["role"])
    return {"samples": samples, "mismatches": mismatches, "roles": sorted(roles)}


def replay(rollback=4):
    if type(rollback) is not int or not 0 <= rollback <= 8:
        raise ValueError("rollback must be a step from 0 through 8")
    history = []
    with TemporaryDirectory() as tmp:
        alarms = {"control": Alarm(), "canary": Alarm()}
        for tick in range(8):
            step = {"tick": tick}
            for group, alarm in alarms.items():
                config = "c8" if group == "canary" and tick < rollback else "c7"
                # 每一步重新打开数据库，待确认记录必须能跨连接恢复。
                with closing(Arena(Path(tmp) / (group + ".db"))) as arena:
                    row = snapshot(arena, group, tick, config, alarm)
                    previous = history[-1][group]["pending"] if history else 0
                    if row["pending"] != previous + row["settled"] - row["confirmed"]:
                        raise ValueError("unexplained queue delta")
                    step[group] = row
            history.append(step)
            step["gate"] = decision(history)

    first = next((s["tick"] for s in history if s["canary"]["alert"]), None)
    reviews = [s["tick"] for s in history if s["gate"] == "review"]
    estimate = None
    if 0 < rollback < len(history):
        estimate = steps_to_clear(history[rollback - 1]["canary"]["pending"], len(ROLES), CAPACITY["c7"])
    return {"timeline": history, "rollback": rollback if rollback < 8 else None,
            "first_alarm": first, "first_review": reviews[0] if reviews else None,
            "estimated_drain_steps": estimate,
            "control": impact(history, "control"), "canary": impact(history, "canary")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rollback", type=int, default=4, help="0 为全程正常，8 为不回退")
    parser.add_argument("--out", type=Path, help="只写入新文件")
    args = parser.parse_args()
    report = replay(args.rollback)
    if args.out:
        with args.out.open("x", encoding="utf-8") as out:
            json.dump(report, out, indent=2)
            out.write("\n")
    print("tick config settled confirmed pending oldest alert gate")
    for step in report["timeline"]:
        row = step["canary"]
        print(*(row[k] for k in ("tick", "config", "settled", "confirmed", "pending", "oldest", "alert")),
              step["gate"])
    print(json.dumps({k: v for k, v in report.items() if k != "timeline"}, sort_keys=True))
