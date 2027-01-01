"""一次周末首胜活动，100 个已达标角色。每个数据库只演练一期，时钟为分钟。"""
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory


def connect(path):
    db = sqlite3.connect(path, timeout=5)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS releases(
            revision INTEGER PRIMARY KEY, since INTEGER NOT NULL,
            state TEXT NOT NULL, percent INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS audience(
            role TEXT PRIMARY KEY, bucket INTEGER UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS exposure(
            event TEXT PRIMARY KEY, role TEXT NOT NULL, revision INTEGER NOT NULL,
            happened INTEGER NOT NULL, arrived INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS grants(
            role TEXT PRIMARY KEY, revision INTEGER NOT NULL, at INTEGER NOT NULL,
            amount INTEGER NOT NULL CHECK(amount=10));
    """)
    # 固定分桶夹具，便于手算。线上应使用稳定、与行为无关的随机分配。
    with db:
        db.executemany("INSERT OR IGNORE INTO audience VALUES(?,?)",
                       [(f"R{i:02}", i) for i in range(100)])
    return db


def publish(db, expected, state, minute, percent=0):
    """只容许基线、灰度、暂停、恢复基线这条发布路径。"""
    with db:
        db.execute("BEGIN IMMEDIATE")
        last = db.execute("SELECT * FROM releases ORDER BY revision DESC LIMIT 1").fetchone()
        rev, since, prev, _ = last or (0, -1, None, 0)
        if type(expected) is not int or expected != rev:
            raise ValueError("stale revision")
        path = {None: "baseline", "baseline": "pilot", "pilot": "paused", "paused": "restored"}
        if state not in path.values() or path.get(prev) != state:
            raise ValueError("invalid transition")
        if type(minute) is not int or not since < minute < 60:
            raise ValueError("bad clock")
        # 本次审批固定前 10 桶，10..19 为对照，其他角色只走基线。
        if type(percent) is not int or percent != (10 if state == "pilot" else 0):
            raise ValueError("unapproved allocation")
        db.execute("INSERT INTO releases VALUES(?,?,?,?)", (rev + 1, minute, state, percent))
        return rev + 1


def route(db, role, minute):
    row = db.execute("""SELECT revision,state,percent,bucket FROM releases CROSS JOIN audience
                        WHERE role=? AND since<=? ORDER BY revision DESC LIMIT 1""",
                     (role, minute)).fetchone()
    if not row or minute >= 60:
        return None
    revision, state, percent, bucket = row
    if state == "paused":
        return revision, "closed"
    return revision, "v2" if bucket < percent else "v1"


def claim(db, role, revision, now):
    """now 来自服务时钟。旧发布只能查已有回执，不得发起新的写入。"""
    with db:
        db.execute("BEGIN IMMEDIATE")
        old = db.execute("SELECT amount FROM grants WHERE role=?", (role,)).fetchone()
        if old:
            return "receipt", old[0]
        head = db.execute("SELECT MAX(revision) FROM releases").fetchone()[0]
        active = route(db, role, now)
        if not active or active[1] == "closed":
            return "closed", 0
        if revision != head or active[0] != head:
            return "refresh", 0
        db.execute("INSERT INTO grants VALUES(?,?,?,10)", (role, head, now))
        return "granted", 10


def record(db, event, role, revision, happened, arrived):
    """客户端可见事件，不能据此发奖。重传不改首次入库时刻。"""
    with db:
        db.execute("BEGIN IMMEDIATE")
        active = route(db, role, happened)
        if not active or active[0] != revision or active[1] == "closed" or arrived < happened:
            raise ValueError("invalid exposure")
        old = db.execute("SELECT role,revision,happened FROM exposure WHERE event=?", (event,)).fetchone()
        if old:
            if old != (role, revision, happened):
                raise ValueError("conflicting event")
            return
        db.execute("INSERT INTO exposure VALUES(?,?,?,?,?)",
                   (event, role, revision, happened, arrived))


def report(db, as_of):
    """只算第 2 次发布，按分组返回人数、可见人数、已领人数、两者交集。"""
    if not db.execute("SELECT 1 FROM releases WHERE revision=2 AND since<=?", (as_of,)).fetchone():
        return []
    return db.execute("""
        WITH seen AS (
            SELECT DISTINCT role FROM exposure WHERE revision=2 AND arrived<=?
        ), paid AS (
            SELECT role FROM grants WHERE revision=2 AND at<=?
        )
        SELECT CASE WHEN a.bucket<10 THEN 'v2' ELSE 'v1' END AS variant,
               COUNT(*), COUNT(s.role), COUNT(p.role),
               COUNT(CASE WHEN s.role IS NOT NULL AND p.role IS NOT NULL THEN 1 END)
        FROM audience a LEFT JOIN seen s USING(role) LEFT JOIN paid p USING(role)
        WHERE a.bucket<20 AND NOT EXISTS (
            SELECT 1 FROM grants g WHERE g.role=a.role AND g.revision=1
        )
        GROUP BY variant ORDER BY variant
    """, (as_of, as_of)).fetchall()


def visible(template, build):
    """故障夹具。旧构建只认识旧模板，用来独立验证漏曝光的原因。"""
    return template == "v1" or (template == "v2" and build >= 8)


def pilot(db):
    publish(db, 0, "baseline", 0)
    publish(db, 1, "pilot", 5, 10)
    for i in range(20):
        role = f"R{i:02}"
        build = 7 if i % 10 >= 6 else 8
        if visible(route(db, role, 6)[1], build) and i != 5:
            record(db, role, role, 2, 6, 7)
        if i < 5 or 10 <= i < 18:
            claim(db, role, 2, 8)


def run():
    with TemporaryDirectory() as root:
        path = Path(root) / "event.db"
        with closing(connect(path)) as db:
            pilot(db)
            print("t10", report(db, 10))
            print("build7", visible("v1", 7), visible("v2", 7))
            publish(db, 2, "paused", 11)
            print("paused", claim(db, "R00", 2, 12), claim(db, "R06", 2, 12))
            publish(db, 3, "restored", 14)
        with closing(connect(path)) as db:
            print("restored", route(db, "R06", 15), claim(db, "R06", 2, 15))
            print("retry", claim(db, "R06", 4, 16), claim(db, "R06", 4, 17))
            record(db, "R05", "R05", 2, 6, 19)
            print("t20", report(db, 20))
            print("total", db.execute("SELECT COUNT(*),SUM(amount) FROM grants").fetchone())


if __name__ == "__main__":
    run()
