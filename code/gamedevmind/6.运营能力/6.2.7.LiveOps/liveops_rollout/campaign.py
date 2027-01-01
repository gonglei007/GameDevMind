"""演练约定每角色每个活动日一次，按固定 UTC+8 日历，单个活动一个账本。"""
from datetime import timedelta
import sqlite3

from operations import EAST, instant, named


def connect(path):
    db = sqlite3.connect(path, timeout=10)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS grants (
            role TEXT, day TEXT, amount INTEGER NOT NULL, PRIMARY KEY(role, day));
        CREATE TABLE IF NOT EXISTS requests (
            role TEXT, request TEXT, day TEXT, PRIMARY KEY(role, request));
        CREATE TABLE IF NOT EXISTS scores (
            match_id TEXT PRIMARY KEY, role TEXT NOT NULL, points INTEGER NOT NULL);
    """)
    return db


def claim(db, role, request, target, now, start, end):
    """请求绑定首次成功的目标日。历史回执可以重查，过期目标不能新领。"""
    if not all(map(named, (role, request, target))) or instant(start) >= instant(end):
        raise ValueError("invalid campaign")
    today = instant(now).astimezone(EAST).date().isoformat()
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT day FROM requests WHERE role=? AND request=?", (role, request)).fetchone()
        if row and row[0] != target:
            return "conflict"
        grant = db.execute("SELECT amount FROM grants WHERE role=? AND day=?", (role, target)).fetchone()
        if row and not grant:
            return "review"
        if not grant:
            if not start <= now < end or target != today:
                return "closed"
            db.execute("INSERT INTO grants VALUES (?,?,10)", (role, target))
        if not row:
            db.execute("INSERT INTO requests VALUES (?,?,?)", (role, request, target))
        return "receipt" if grant else "granted"


def score(db, results, match_id, role, points):
    """results 为独立的服务端赛果样本。调用者无权用上报值覆盖赛果。"""
    if (not named(match_id) or not named(role) or type(points) is not int
            or points < 0 or results.get(match_id) != (role, points)):
        return "review"
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT role,points FROM scores WHERE match_id=?", (match_id,)).fetchone()
        if row:
            return "repeat" if row == (role, points) else "review"
        db.execute("INSERT INTO scores VALUES (?,?,?)", (match_id, role, points))
        return "credited"


def retention(events, day, as_of, zone=EAST):
    """事件元组为（事件 ID、账号、类型、发生时间、入库时间）。按截至时点已知的最早注册分组。"""
    instant(as_of)
    seen, first, active = {}, {}, set()
    for key, account, kind, at, arrived in events:
        if instant(arrived) > as_of:
            continue
        if not named(key) or not named(account) or instant(at) > arrived or kind not in ("new", "login"):
            raise ValueError("invalid event")
        payload = account, kind, at
        if key in seen and seen[key] != payload:
            raise ValueError("event conflict")
        seen[key] = payload
        local = at.astimezone(zone).date()
        if kind == "new":
            first[account] = min(first.get(account, local), local)
        elif local == day + timedelta(days=1):
            active.add(account)
    cohort = {account for account, registered in first.items() if registered == day}
    return len(cohort & active), len(cohort)
