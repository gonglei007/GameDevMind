"""两版新手引导的构造数据。小时从 UTC+8 注册日零点起算，金额为分。"""
import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class Event:
    key: str
    user: str
    kind: str
    at: int
    received: int
    cents: int = 0
    order: str = ""


def fixture():
    # 固定名册模拟一次来源失衡的分流，不能用它推断因果。
    roster, events = {}, []
    for arm, organic, seen, returned in (("A", 2, 8, 4), ("B", 8, 6, 7)):
        for i in range(1, 11):
            uid = f"{arm}{i}"
            roster[uid] = (arm, "organic" if i <= organic else "ad")
            if i <= seen:
                events.append(Event("seen-" + uid, uid, "seen", 10, 11))
            if i <= returned:
                events.append(Event("login-" + uid, uid, "login", 25, 51 if uid == "B7" else 26))
    events.extend([
        Event("again", "A1", "login", 28, 29),
        Event("today", "B9", "login", 23, 24),
        Event("late-day", "B10", "login", 48, 49),
        Event("p1", "A1", "pay", 15, 16, 600, "o1"),
        Event("p2", "A3", "pay", 19, 20, 600, "o2"),
        Event("p3", "B1", "pay", 18, 19, 1200, "o3"),
        Event("p4", "B1", "pay", 20, 21, 600, "o4"),
        Event("retry", "B1", "pay", 18, 22, 1200, "o3"),
        Event("r1", "B1", "refund", 40, 53, 900, "o3"),
        Event("seen-A1", "A1", "seen", 10, 13),
    ])
    return roster, events


def record(index, key, value):
    if index.setdefault(key, value) != value:
        raise ValueError(f"conflict: {key}")


def account_rows(roster, events, cutoff):
    """入库截点和业务窗口均为右开。事件键、订单键和帐号分别去重。"""
    if cutoff < 48:
        raise ValueError("D1 still open")
    rows = {u: dict(user=u, arm=a, source=s, seen=False, d1=False, gross=0, refunded=0)
            for u, (a, s) in roster.items()}
    if any(a not in ("A", "B") or s not in ("organic", "ad") for a, s in roster.values()):
        raise ValueError("unexpected group or source")
    unique, payments, refunds = {}, {}, {}
    for e in events:
        if e.received >= cutoff:
            continue
        if e.user not in rows or not 0 <= e.at <= e.received:
            raise ValueError("invalid user or time")
        record(unique, e.key, (e.user, e.kind, e.at, e.cents, e.order))
    for key, (u, kind, at, cents, order) in unique.items():
        if at >= 48:
            continue
        if kind == "login":
            rows[u]["d1"] |= at >= 24
        elif kind == "seen":
            rows[u]["seen"] |= at < 24
        elif kind in ("pay", "refund") and order and type(cents) is int and cents > 0:
            if kind == "pay":
                record(payments, order, (u, cents, at))
            else:
                # 本样本中退款事件键就是唯一退款单号。
                refunds[key] = (order, u, cents, at)
        else:
            raise ValueError("invalid event")
    for u, cents, _ in payments.values():
        rows[u]["gross"] += cents
    totals = {}
    for order, u, cents, at in refunds.values():
        totals[order] = totals.get(order, 0) + cents
        payment = payments.get(order)
        if not payment or u != payment[0] or totals[order] > payment[1] or at < payment[2]:
            raise ValueError("unmatched refund")
        rows[u]["refunded"] += cents
    return [rows[u] for u in sorted(rows)]


def summarize(rows):
    strata = {}
    for source in ("organic", "ad"):
        group = [r for r in rows if r["source"] == source]
        n, back = len(group), sum(r["d1"] for r in group)
        strata[source] = dict(n=n, back=back, rate=back / n if n else None)
    n = len(rows)
    gross = sum(r["gross"] for r in rows)
    net = gross - sum(r["refunded"] for r in rows)
    back = sum(r["d1"] for r in rows)
    rates = [s["rate"] for s in strata.values()]
    return dict(n=n, seen=sum(r["seen"] for r in rows), back=back, sources=strata,
                d1=back / n if n else None, equal_mix=None if None in rates else sum(rates) / 2,
                payers=sum(r["gross"] > 0 for r in rows), gross=gross, net=net,
                net_per_assigned=net / n if n else None)


def standardized(group, organic_percent):
    """按共同来源权重计算回访率，不填补没有样本的来源。"""
    if type(organic_percent) is not int or not 0 <= organic_percent <= 100:
        raise ValueError("invalid mix")
    rates = group["sources"]
    organic, ad = rates["organic"]["rate"], rates["ad"]["rate"]
    if organic is None or ad is None:
        return None
    return (organic_percent * organic + (100 - organic_percent) * ad) / 100


def checkpoints(roster, events):
    """记录名册、滑块的逐小时读数以及五种共同权重。"""
    timeline = []
    for cutoff in range(48, 73):
        rows = account_rows(roster, events, cutoff)
        b = summarize([r for r in rows if r["arm"] == "B"])
        timeline.append([cutoff, b["back"], b["gross"], b["net"], b["payers"]])

    final = account_rows(roster, events, 72)
    people = {r["user"]: [r["source"], r["seen"], r["d1"]] for r in final}
    arms = [[r for r in final if r["arm"] == arm] for arm in ("A", "B")]
    groups = [summarize(arm) for arm in arms]
    visible = [summarize([r for r in arm if r["seen"]])["d1"] for arm in arms]
    mix = [[w, *(standardized(g, w) for g in groups)] for w in (0, 20, 50, 80, 100)]
    return dict(people=people, visible=visible, timeline=timeline, mix=mix)


def replay():
    roster, events = fixture()
    result = dict(roster=roster, events=[asdict(e) for e in events])
    for name, cutoff in (("early", 48), ("revised", 72)):
        rows = account_rows(roster, events, cutoff)
        groups = {a: summarize([r for r in rows if r["arm"] == a]) for a in ("A", "B")}
        result[name] = dict(cutoff=cutoff, accounts=rows, groups=groups)
    result["checks"] = checkpoints(roster, events)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    parser.add_argument("--check", type=Path, help="核对交互实验固定读数")
    parser.add_argument("--save-checks", type=Path, help="另存交互实验读数到新文件")
    args = parser.parse_args()
    report = replay()
    checks = json.dumps(report["checks"], indent=2) + "\n"
    if args.check and args.check.read_text(encoding="utf-8") != checks:
        parser.error("growth replay differs from " + str(args.check))
    if args.save_checks:
        with args.save_checks.open("x", encoding="utf-8") as target:
            target.write(checks)
    for version in ("early", "revised"):
        print(version, json.dumps(report[version]["groups"], sort_keys=True))
    if args.out:
        with args.out.open("x", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
            f.write("\n")
