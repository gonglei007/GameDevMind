"""在隔离副本上验证已确认的跨服发奖。仅适用于下列冻结的两场比赛。"""
from collections import Counter
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "settlement"))
from settlement import Settlement


# 模拟赛后独立留存、已复核的清单。不能用待查库自身生成期望值。
RESULTS = [("M1", 1, "A"), ("M2", 1, "B")]
EXPECTED = {
    ("M1", "A", "R1", "gold"): 10,
    ("M1", "B", "R2", "gold"): 3,
    ("M2", "A", "R1", "gold"): 3,
    ("M2", "B", "R2", "gold"): 10,
}
GAP = ("M2", "A", "R1", "gold")


def copy_db(source, path):
    with path.open("xb"):
        pass
    with closing(sqlite3.connect(path)) as target:
        source.backup(target)


def prepare(root):
    """原库全部到账。候选中心与 B 到 M2，A 只有 M1。"""
    live, candidate = root / "live", root / "candidate"
    live.mkdir()
    candidate.mkdir()
    with closing(Settlement(live)) as service:
        for match, version, winner in RESULTS:
            service.finish(match, version, winner, {"A": "R1", "B": "R2"})
            for job in service.pending():
                service.deliver(*job)
            region = "A" if match == "M1" else "B"
            with closing(service.shard(region)) as shard:
                copy_db(shard, candidate / f"{region}.db")
        copy_db(service.db, candidate / "matches.db")
    return candidate


def audit(service):
    """先核对中心，再按键查回执，最后从全部入账推导零期初库存。"""
    results = service.db.execute("SELECT match,version,winner FROM results ORDER BY match").fetchall()
    tasks = service.db.execute("SELECT match,region,role,reward,amount,ack FROM outbox").fetchall()
    if results != RESULTS or sorted(tasks) != sorted((*k, v, 1) for k, v in EXPECTED.items()):
        raise ValueError("中心记录与已确认清单不符")
    seen = set()
    for region in ("A", "B"):
        with closing(service.shard(region)) as shard:
            totals = Counter()
            for match, role, reward, amount in shard.execute("SELECT match,role,reward,amount FROM receipts"):
                key = (match, region, role, reward)
                if key not in EXPECTED or amount != EXPECTED[key] or key in seen:
                    raise ValueError("额外或冲突回执")
                seen.add(key)
                totals[role, reward] += amount
            stock = shard.execute("SELECT role,reward,amount FROM inventory ORDER BY role,reward").fetchall()
            if stock != sorted((*k, v) for k, v in totals.items()):
                raise ValueError("库存与回执不符")
    return EXPECTED.keys() - seen


def rehearse(candidate):
    # 只重放已知备份边界后的那一笔，任何其他差异都中止。
    with closing(Settlement(candidate)) as service:
        missing = audit(service)
        if missing == {GAP}:
            service.deliver(*GAP[:2])
        elif missing:
            raise ValueError("缺口超出已知备份范围")
    with closing(Settlement(candidate)) as reopened:
        if audit(reopened):
            raise ValueError("重开后仍有缺口")
    return len(missing)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        path = prepare(Path(tmp))
        with closing(Settlement(path)) as db:
            print("pending", db.pending(), "missing", sorted(audit(db)))
        print("replayed", rehearse(path), "again", rehearse(path))
        with closing(Settlement(path)) as db:
            for name in ("A", "B"):
                with closing(db.shard(name)) as shard:
                    print(name, shard.execute("SELECT role,reward,amount FROM inventory").fetchall())
