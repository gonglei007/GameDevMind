"""单日首开队列，金额为整元。输入与保留组都为教学构造。"""
import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class Click:
    key: str
    install: str
    creative: str
    hour: int
    received: int


def fixture():
    # 只提供能与首开匹配的候选点击。媒体总点击数来自单独的汇总。
    media = {
        "A": dict(impressions=10000, clicks=400, spend=600, production=120),
        "B": dict(impressions=10000, clicks=200, spend=600, production=120),
    }
    opens = {"x": 30}
    wins, clicks, ledger = [], [], []
    for ad, n, won, paid in [("A", 40, 10, 6), ("B", 50, 25, 9)]:
        for i in range(n):
            uid = f"i{len(opens):02}"
            opens[uid] = 30
            clicks.append(Click("c" + uid, uid, ad, 28, 55 if uid == "i41" else 29))
            if i < won:
                wins.append(uid)
            ledger.append(dict(install=uid, gross=120 if i < paid else 0,
                               refund=120 if i == 1 else 0, fee=20 if i < 6 else 0,
                               service=3 if ad == "A" else (2 if i < 10 else 1)))
    clicks += [Click("earlier", "i41", "A", 22, 23),
               Click("old", "x", "A", 5, 6), Click("future", "x", "B", 31, 32),
               Click("ci01", "i01", "A", 28, 45)]
    ledger.append(dict(install="x", gross=0, refund=0, fee=0, service=0))
    return dict(media=media, opens=opens, clicks=clicks, wins=wins, ledger=ledger)


def attribute(opens, clicks, cutoff, window=24):
    """发生在首开前 window 小时内。接收截点右开，同刻冲突留待核对。"""
    if window <= 0 or any(hour >= cutoff for hour in opens.values()):
        raise ValueError("invalid window or incomplete cohort")
    seen = {}
    candidates = {uid: [] for uid in opens}
    for click in clicks:
        if click.received >= cutoff:
            continue
        fields = click.install, click.creative, click.hour
        if click.received < click.hour or seen.setdefault(click.key, fields) != fields:
            raise ValueError(f"invalid click: {click.key}")
        if click.install not in opens:
            raise ValueError("unknown install")
        first = opens[click.install]
        if first - window <= click.hour < first:
            candidates[click.install].append(click)
    owners = {}
    for uid, choices in candidates.items():
        latest = max((c.hour for c in choices), default=None)
        ads = {c.creative for c in choices if c.hour == latest}
        if len(ads) > 1:
            raise ValueError(f"ambiguous last click: {uid}")
        owners[uid] = next(iter(ads), "unknown")
    return owners


def ratio(x, y):
    return x / y if y else None


def economics(spend, production, gross, refund, fee, service):
    costs = (spend, production, gross, refund, fee, service)
    if any(type(c) is not int or c < 0 for c in costs) or refund > gross:
        raise ValueError("invalid ledger")
    contribution = gross - refund - fee - service
    investment = spend + production
    return dict(contribution=contribution, investment=investment,
                gross_roas=ratio(gross, spend), roi=ratio(contribution - investment, investment),
                balance=contribution - investment)


def report(data, cutoff, observed_days=7, *, window=24):
    if observed_days < 7:
        raise ValueError("D0-D6 incomplete")
    owners = attribute(data["opens"], data["clicks"], cutoff, window)
    ledger = {r["install"]: r for r in data["ledger"]}
    if len(ledger) != len(data["ledger"]) or set(ledger) != set(owners):
        raise ValueError("need one D0-D6 statement per install")
    for item in ledger.values():
        amounts = [item[k] for k in ("gross", "refund", "fee", "service")]
        if any(type(v) is not int or v < 0 for v in amounts) or item["refund"] > item["gross"]:
            raise ValueError("invalid statement")
    if "unknown" in data["media"] or any(c.creative not in data["media"] for c in data["clicks"]):
        raise ValueError("unknown creative")
    wins = set(data["wins"])
    if not wins <= set(owners):
        raise ValueError("unknown winner")
    groups = {}
    for ad in [*data["media"], "unknown"]:
        ids = {uid for uid, assigned in owners.items() if assigned == ad}
        amounts = {key: sum(ledger[i][key] for i in ids)
                   for key in ("gross", "refund", "fee", "service")}
        result = dict(opens=len(ids), wins=len(wins & ids), **amounts)
        if ad != "unknown":
            m = data["media"][ad]
            spend, clicks = m["spend"], m["clicks"]
            if not len(ids) <= clicks <= m["impressions"]:
                raise ValueError("inconsistent media counts")
            result.update(ctr=ratio(clicks, m["impressions"]), open_rate=ratio(len(ids), clicks),
                          cpo=ratio(spend, len(ids)), cpw=ratio(spend, result["wins"]),
                          **economics(spend, m["production"], **amounts))
        groups[ad] = result
    if sum(row["opens"] for row in groups.values()) != len(owners):
        raise ValueError("unknown creative")
    return dict(cutoff=cutoff, owners=owners, groups=groups)


def holdout(treated_n, treated_value, control_n, control_value, extra_cost):
    if min(treated_n, control_n, extra_cost) <= 0:
        raise ValueError("need two groups and incremental cost")
    baseline = control_value * treated_n / control_n
    lift = treated_value - baseline
    return dict(baseline=baseline, lift=lift, incremental_roi=(lift - extra_cost) / extra_cost)


def checkpoints(data):
    """只存网页需要核对的读数，完整明细仍随原回放归档。"""
    routes = []
    for cutoff, window in [(48, 24), (55, 24), (56, 24), (72, 24), (55, 8), (55, 7), (56, 2)]:
        run = report(data, cutoff, window=window)
        groups = run["groups"]
        routes.append(dict(cutoff=cutoff, window=window, owner=run["owners"]["i41"],
                           opens=[g["opens"] for g in groups.values()],
                           balances=[groups[k]["balance"] for k in ("A", "B")],
                           other=economics(0, 0, **{k: groups["unknown"][k] for k in
                                                   ("gross", "refund", "fee", "service")})["contribution"]))
    groups = report(data, 72)["groups"]
    funnel, costs = [], []
    for ad, media in data["media"].items():
        row = groups[ad]
        funnel.append([media["impressions"], media["clicks"], row["opens"], row["wins"], row["cpw"]])
        amounts = {k: row[k] for k in ("gross", "refund", "fee", "service")}
        for spend in (media["spend"], row["contribution"] - media["production"]):
            costs.append(dict(ad=ad, spend=spend, production=media["production"], **amounts,
                              **economics(spend, media["production"], **amounts)))
    trials = []
    for n, value in [(500, 225), (1000, 450), (500, 180), (1000, 360)]:
        trials.append(dict(n=n, value=value, **holdout(1000, 1080, n, value, 720)))
    return dict(funnel=funnel, routes=routes, costs=costs, trials=trials)


def replay():
    data = fixture()
    # 固定同一份成熟账单，仅重算归因截止时间，再做一个独立的保留组算例。
    inputs = dict(treated_n=1000, treated_value=1080, control_n=500, control_value=225,
                  extra_cost=720)
    return dict(data={**data, "clicks": [asdict(c) for c in data["clicks"]]},
                first=report(data, 48), revised=report(data, 72), checks=checkpoints(data),
                separate_trial=dict(inputs=inputs, **holdout(**inputs)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    parser.add_argument("--check", type=Path, help="核对网页的固定样例")
    parser.add_argument("--save-checks", type=Path, help="另存固定样例到新文件")
    args = parser.parse_args()
    result = replay()
    checks = json.dumps(result["checks"], indent=2) + "\n"
    if args.check and args.check.read_text(encoding="utf-8") != checks:
        parser.error("replay differs from " + str(args.check))
    if args.save_checks:
        with args.save_checks.open("x", encoding="utf-8") as target:
            target.write(checks)
    for version in ("first", "revised"):
        print(version, json.dumps(result[version]["groups"], sort_keys=True))
    print("separate_trial", result["separate_trial"])
    if args.out:
        with args.out.open("x", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
            f.write("\n")
