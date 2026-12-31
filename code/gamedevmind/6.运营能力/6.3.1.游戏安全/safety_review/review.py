"""仅使用虚构输入。单企业、单服、固定商品，模拟服务准入、充值占额与材料复核。"""
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "6.2.7.LiveOps/liveops_rollout"))
from campaign import connect, score
from checks import disclosure
from operations import EAST, instant, named


NOW = datetime(2026, 12, 18, 20, 30, tzinfo=EAST)
# 只提供本次演练所需的已核日历样本，不推算真实节假日或调休。
CALENDAR = {"2026-12-17": False, "2026-12-18": True}
DAILY = 6000  # 项目演练值，单位分，不代表法规给出统一日限额。


@dataclass(frozen=True)
class Profile:
    subject: str
    age: int
    verified: bool = True
    guardian: bool = False


def admission(profile, now):
    local = instant(now).astimezone(EAST)
    if (not named(profile.subject) or profile.verified is not True
            or type(profile.age) is not int or profile.age < 0):
        return "verify"
    if profile.age >= 18:
        return "allow"
    if profile.age < 14 and profile.guardian is not True:
        return "guardian"
    day = CALENDAR.get(local.date().isoformat())
    if day is None:
        return "calendar"
    return "allow" if day and local.hour == 20 else "closed"


def open_book(path):
    db = connect(path)
    db.execute("""CREATE TABLE IF NOT EXISTS charges(
        oid TEXT PRIMARY KEY, subject TEXT NOT NULL, day TEXT NOT NULL,
        cents INTEGER NOT NULL CHECK(cents>0),
        state TEXT NOT NULL CHECK(state IN ('held','paid','void')))""")
    return db


def usage(db, subject, day):
    return db.execute("""SELECT COALESCE(SUM(CASE WHEN day=? THEN cents ELSE 0 END),0),
                                COALESCE(SUM(cents),0)
                         FROM charges WHERE subject=? AND substr(day,1,7)=?
                         AND state IN ('held','paid')""", (day, subject, day[:7])).fetchone()


def reserve(db, profile, oid, cents, now):
    """假设归属与报价已由服务端确认，仅演练未成年人充值，成人转其他流程。"""
    if not named(oid) or type(cents) is not int or cents <= 0:
        raise ValueError("invalid order")
    status = admission(profile, now)
    if status != "allow":
        return status
    if profile.age >= 18:
        return "adult_policy"
    if profile.age < 8:
        return "no_purchase"
    day = now.astimezone(EAST).date().isoformat()
    single, monthly = (5000, 20000) if profile.age < 16 else (10000, 40000)
    with db:
        db.execute("BEGIN IMMEDIATE")
        old = db.execute("SELECT subject,cents,state FROM charges WHERE oid=?", (oid,)).fetchone()
        if old:
            if old[:2] != (profile.subject, cents):
                raise ValueError("order conflict")
            return old[2]
        used_day, used_month = usage(db, profile.subject, day)
        if cents > single:
            return "single_limit"
        if used_day + cents > DAILY:
            return "day_limit"
        if used_month + cents > monthly:
            return "month_limit"
        db.execute("INSERT INTO charges VALUES(?,?,?,?,'held')", (oid, profile.subject, day, cents))
        return "held"


def resolve(db, oid, result):
    """仅接收模拟查单结论。超时保持占额，互相矛盾的终态转人工。"""
    if result not in ("paid", "void", "unknown"):
        raise ValueError("invalid result")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT state FROM charges WHERE oid=?", (oid,)).fetchone()
        if not row:
            return "review"
        state = row[0]
        if result == "unknown" or state == result:
            return state
        if state != "held":
            return "review"
        db.execute("UPDATE charges SET state=? WHERE oid=?", (result, oid))
        return result


def seed(db):
    # 前期已核对流水，3 次各 40 元和 2 次各 20 元，最后一次是今天。
    with db:
        db.executemany("INSERT INTO charges VALUES(?, 'P', ?, ?, 'paid')",
                       [(f"prior-{d}", f"2026-12-{d:02}", n)
                        for d, n in ((4, 4000), (5, 4000), (6, 4000), (11, 2000), (18, 2000))])


def review_scores(db):
    results = {"match1": ("R1", 8)}
    return [score(db, results, "match1", "R1", n) for n in (8, 8, 80)]


def missing(scope, observed, records, now):
    """原清单额外按接收方分区。缺少接收方或出现未观测的记录时要求重核。"""
    if not observed or any(not named(dest) or not rows for dest, rows in observed.items()):
        raise ValueError("recipient required")
    grouped = {dest: [] for dest in observed}
    for target, dest, *rest in records:
        if dest not in grouped:
            raise ValueError("unmatched recipient")
        grouped[dest].append((target, *rest))
    pending = []
    for dest, rows in observed.items():
        for item in disclosure(scope, rows, grouped[dest], now):
            pending.append((dest, *item))
    return sorted(pending)


def run():
    player = Profile("P", 15)
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "lab.db"
        with closing(open_book(path)) as db:
            seed(db)
            print("entry", admission(player, NOW), admission(player, NOW.replace(hour=21)))
            print("score", *review_scores(db))
            print("orders", reserve(db, player, "A", 3000, NOW),
                  reserve(db, player, "B", 3000, NOW), resolve(db, "A", "unknown"))
        with closing(open_book(path)) as db:
            print("reopen", resolve(db, "A", "paid"), resolve(db, "A", "paid"),
                  usage(db, "P", "2026-12-18"))
    scope = ("demo-market", "build-7")
    flow = ("stats-v2", "region", "metrics")
    record = (scope, "ops", flow, "team", "review-7", NOW, NOW + timedelta(days=1))
    observed = {"ops": [flow], "partner": [flow]}
    print("pending", missing(scope, observed, [record], NOW))


if __name__ == "__main__":
    run()
