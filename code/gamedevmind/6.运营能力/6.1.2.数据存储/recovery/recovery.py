"""隔离的 SQLite 备份和业务日志重放。所有演练输入都在临时目录创建。"""
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from time import perf_counter


def balance(db):
    return db.execute("SELECT coins FROM wallet WHERE role='R1'").fetchone()[0]


def apply(db, event):
    seq, key, amount = event
    old = db.execute("SELECT seq,amount FROM journal WHERE id=?", (key,)).fetchone()
    if old:
        if old != (seq, amount):
            raise ValueError("同一事件内容冲突")
        return
    db.execute("INSERT INTO journal VALUES(?,?,?)", event)
    db.execute("UPDATE wallet SET coins=coins+? WHERE role='R1'", (amount,))


def snapshot(source, target):
    # 独占新路径。失败的副本不能当成已验收产物，不能覆盖既有库。
    with target.open("xb"):
        pass
    with closing(sqlite3.connect(target)) as replica:
        source.backup(replica)
        if replica.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise ValueError("快照损坏")


def fixture(root):
    backup = root / "baseline.db"
    with closing(sqlite3.connect(root / "incident.db")) as live:
        live.executescript("""
            CREATE TABLE wallet(role TEXT PRIMARY KEY, coins INTEGER NOT NULL CHECK(coins>=0));
            CREATE TABLE journal(seq INTEGER PRIMARY KEY, id TEXT UNIQUE, amount INTEGER NOT NULL);
            INSERT INTO wallet VALUES('R1',100);
        """)
        snapshot(live, backup)
        for event in [(1, "A", 20), (2, "B", -50), (3, "C", 30)]:
            with live:
                apply(live, event)
        return backup, live.execute("SELECT * FROM journal ORDER BY seq").fetchall()


def restore(backup, target, events, *, last_seq, bad_id, confirmed):
    """基线位点为 0。last_seq 从独立清单取得，confirmed 为人工核准的后续流水。"""
    if [row[0] for row in events] != list(range(1, last_seq + 1)):
        raise ValueError("业务日志缺段或乱序")
    ids = [row[1] for row in events]
    if len(ids) != len(set(ids)) or bad_id not in ids:
        raise ValueError("事件重复或无法确定误写位置")
    cut = ids.index(bad_id)
    if events[cut + 1:] != confirmed:
        raise ValueError("后续合法交易未逐笔核准")
    with closing(sqlite3.connect(backup.resolve().as_uri() + "?mode=ro", uri=True)) as source:
        if source.execute("SELECT count(*) FROM journal").fetchone()[0] != 0 or balance(source) != 100:
            raise ValueError("备份不在起始位点")
        snapshot(source, target)
    with closing(sqlite3.connect(target)) as db:
        with db:
            for event in events[:cut]:
                apply(db, event)
            before = balance(db)
            for event in confirmed:
                apply(db, event)
            actual = db.execute("SELECT * FROM journal ORDER BY seq").fetchall()
            if actual != events[:cut] + confirmed or balance(db) != 100 + sum(e[2] for e in actual):
                raise ValueError("差异未消除")
        return before, balance(db)


def drill(root):
    backup, events = fixture(root)
    start = perf_counter()
    target = root / "isolated.db"
    before, final = restore(backup, target, events, last_seq=3, bad_id="B",
                            confirmed=[(3, "C", 30)])
    with closing(sqlite3.connect(target)) as db:
        with db:
            apply(db, (3, "C", 30))
        if (before, final, balance(db)) != (120, 150, 150):
            raise ValueError("余额核对失败")
    return before, final, round((perf_counter() - start) * 1000, 2)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        print("误写前、补偿后、隔离恢复与复核耗时(ms)", drill(Path(tmp)))
