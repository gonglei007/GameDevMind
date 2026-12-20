"""单服单库演练。旧版按请求去重只用于复现缺陷，版本对照使用独立空库。"""
from contextlib import closing
from pathlib import Path
import sqlite3


def connect(path):
    db = sqlite3.connect(path, timeout=5)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS events (
            id TEXT PRIMARY KEY, active INTEGER NOT NULL, notice TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS grants (
            event TEXT, role TEXT, token TEXT, amount INTEGER NOT NULL,
            PRIMARY KEY(event, role, token));
        INSERT OR IGNORE INTO events VALUES ('spring', 1, 'open'), ('summer', 1, 'open');
    """)
    return db


def stop(db, event):
    with db:
        if not db.execute("UPDATE events SET active=0, notice='closed' WHERE id=?", (event,)).rowcount:
            raise ValueError("unknown event")


def claim(db, event, role, attempt, *, mode="once"):
    if mode not in ("request", "once") or not all(
            isinstance(k, str) and k.strip() for k in (event, role, attempt)):
        raise ValueError("invalid request")
    # once 以活动、角色去重。request 仅作错误对照。
    token = attempt if mode == "request" else "single"
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT active FROM events WHERE id=?", (event,)).fetchone()
        if row is None:
            raise ValueError("unknown event")
        receipts = db.execute("""SELECT amount FROM grants WHERE event=? AND role=?
                                 AND (?='once' OR token=?)""", (event, role, mode, token)).fetchall()
        if len(receipts) > 1:
            return "review", 0
        if receipts:
            return "receipt", receipts[0][0]
        if not row[0]:
            return "closed", 0
        db.execute("INSERT INTO grants VALUES (?, ?, ?, 10)", (event, role, token))
        return "granted", 10


def balance(db, role):
    return db.execute("SELECT COALESCE(SUM(amount),0) FROM grants WHERE role=?", (role,)).fetchone()[0]


def replay(mode):
    with closing(connect(":memory:")) as db:
        first = claim(db, "spring", "R1", "a", mode=mode)
        retry = claim(db, "spring", "R1", "b", mode=mode)
        return first[0], retry[0], balance(db, "R1")


def shutdown_replay(path: Path):
    with closing(connect(path)) as db:
        claim(db, "spring", "R1", "a")
        stop(db, "spring")
    with closing(connect(path)) as db:
        state = db.execute("SELECT active,notice FROM events WHERE id='spring'").fetchone()
        return (state, claim(db, "spring", "R2", "b"), claim(db, "spring", "R1", "c"),
                balance(db, "R1"), balance(db, "R2"))
