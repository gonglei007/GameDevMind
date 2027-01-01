"""虚构的公会远征客服演练。分钟从首条反馈起算，公开摘要与个人记录分开。"""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory


def connect(path):
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS ticket(
            id INTEGER PRIMARY KEY, role TEXT NOT NULL, subject TEXT NOT NULL,
            opened INTEGER NOT NULL, owner TEXT, first_reply INTEGER,
            closed INTEGER, reopens INTEGER DEFAULT 0,
            UNIQUE(role,subject)
        );
        CREATE TABLE IF NOT EXISTS contact(
            ref TEXT PRIMARY KEY, ticket INTEGER REFERENCES ticket(id),
            channel TEXT NOT NULL, minute INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS history(
            ticket INTEGER, minute INTEGER, action TEXT, detail TEXT
        );
    """)
    return db


def intake(db, ref, role, subject, channel, minute):
    """仅接收已核对的角色和具体业务引用。重复投递不重复开单。"""
    if not all(isinstance(v, str) and v.strip() for v in (ref, role, subject, channel)):
        raise ValueError("missing identity")
    if type(minute) is not int or minute < 0:
        raise ValueError("invalid time")
    with db:
        old = db.execute("""SELECT t.id,t.role,t.subject,c.channel,c.minute
                            FROM contact c JOIN ticket t ON c.ticket=t.id WHERE c.ref=?""", (ref,)).fetchone()
        if old:
            if old[1:] != (role, subject, channel, minute):
                raise ValueError("conflicting contact")
            return old[0]
        db.execute("INSERT INTO ticket(role,subject,opened) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (role, subject, minute))
        ticket, opened, closed = db.execute("SELECT id,opened,closed FROM ticket WHERE role=? AND subject=?",
                                            (role, subject)).fetchone()
        if minute < opened:
            raise ValueError("out of order")
        db.execute("INSERT INTO contact VALUES (?,?,?,?)", (ref, ticket, channel, minute))
        # 同一分钟按写入顺序处理。重复投递已在上面返回。
        if closed is not None and minute >= closed:
            db.execute("UPDATE ticket SET closed=NULL,reopens=reopens+1 WHERE id=?", (ticket,))
            db.execute("INSERT INTO history VALUES (?,?,'reopen',?)", (ticket, minute, ref))
        return ticket


def handle(db, ticket, minute, action, detail):
    """detail 对应负责人、人工答复引用或核验结果引用。"""
    if type(minute) is not int or minute < 0:
        raise ValueError("invalid time")
    with db:
        row = db.execute("SELECT opened,owner,first_reply,closed FROM ticket WHERE id=?", (ticket,)).fetchone()
        last = db.execute("""
            SELECT max(minute) FROM (
                SELECT minute FROM history WHERE ticket=?
                UNION ALL SELECT minute FROM contact WHERE ticket=?
            )""", (ticket, ticket)).fetchone()[0]
        if (not row or row[3] is not None or not detail.strip()
                or minute < max(row[0], last or 0)):
            raise ValueError("invalid transition")
        if action == "assign":
            db.execute("UPDATE ticket SET owner=? WHERE id=?", (detail, ticket))
        elif action == "reply" and row[1]:
            db.execute("UPDATE ticket SET first_reply=coalesce(first_reply,?) WHERE id=?", (minute, ticket))
        elif action == "close" and row[2] is not None:
            responded = db.execute("""
                SELECT 1 FROM history WHERE ticket=? AND action='reply' AND rowid >
                    coalesce((SELECT max(rowid) FROM history WHERE ticket=? AND action='reopen'),0)
                """, (ticket, ticket)).fetchone()
            if not responded:
                raise ValueError("need new reply after reopen")
            db.execute("UPDATE ticket SET closed=? WHERE id=?", (minute, ticket))
        else:
            raise ValueError("need owner and human reply")
        db.execute("INSERT INTO history VALUES (?,?,?,?)", (ticket, minute, action, detail))


def queue(db, now, limit=10):
    last = db.execute("SELECT max(minute) FROM (SELECT minute FROM history UNION ALL SELECT minute FROM contact)").fetchone()[0]
    if limit < 0 or now < (last or 0):
        raise ValueError("not a historical snapshot")
    result = dict(contacts=db.execute("SELECT count(*) FROM contact").fetchone()[0],
                  tickets=0, open=0, on_time=0, overdue=0, waiting=0, reopens=0)
    for start, first, closed, reopens in db.execute("SELECT opened,first_reply,closed,reopens FROM ticket"):
        result["tickets"] += 1
        result["open"] += closed is None
        result["reopens"] += reopens
        if first is None:
            result["waiting"] += 1
        if (now if first is None else first) - start > limit:
            result["overdue"] += 1
        elif first is not None:
            result["on_time"] += 1
    return result


def discussion(posts):
    """来源串由版主标记。采集重试、转发和原帖有不同口径。"""
    index = {}
    for post, root in posts:
        if index.setdefault(post, root) != root:
            raise ValueError("conflicting post")
    roots = set(index.values())
    if any(index.get(root) != root for root in roots):
        raise ValueError("incomplete thread")
    return dict(posts=len(index), originals=len(roots), shares=len(index) - len(roots))


def audit(db, expected, ledger, visible, complete):
    """只读核对 G7 单一奖励。输入是每名角色的同一截止点快照。"""
    if not expected or complete is not True:
        return dict(status="unknown")
    if not set(ledger) <= set(expected) or not set(visible) <= set(expected):
        raise ValueError("unexpected role")
    if any(type(v) is not int or v <= 0 for v in expected.values()):
        raise ValueError("invalid entitlement")
    if any(type(v) is not int or v < 0 for v in ledger.values()):
        raise ValueError("invalid amount")
    if any(type(v) is not bool for v in visible.values()):
        raise ValueError("invalid visibility")
    reported = {r for r, in db.execute("SELECT role FROM ticket WHERE subject='G7'")}
    missing = {r for r in expected if r not in ledger}
    wrong = {r for r in ledger if ledger[r] != expected[r]}
    stale = {r for r in ledger if r not in wrong and visible.get(r) is not True}
    state = "reconcile" if missing or wrong else "verify" if stale else "review"
    return dict(status=state, missing=sorted(missing), silent=sorted(missing - reported),
                wrong=sorted(wrong), unverified=sorted(stale))


def bulletin(result):
    """公开侧只允许固定阶段，不输出工单、玩家或内部核对明细。"""
    stage = {"unknown": "调查中", "reconcile": "核对发放记录中",
             "verify": "复查游戏内显示中", "review": "等待恢复评审"}
    return {"activity": "公会远征", "stage": stage[result["status"]]}


def replay():
    posts = [(f"p{i}", f"p{min(i, 3)}") for i in range(1, 9)]
    expected = {f"r{i}": 10 for i in range(1, 6)}
    ledger = {"r1": 10, "r3": 10, "r5": 10}
    visible = {"r1": True, "r3": False, "r5": True}
    contacts = [("c1", "r1", "G7", "game", 0), ("c2", "r2", "G7", "game", 2),
                ("c3", "r1", "G7", "web", 3), ("c4", "r3", "G7", "game", 4),
                ("c5", "r2", "P9", "billing", 5)]
    report = dict(discussion=discussion(posts), checkpoints=[])
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "support.db"
        with closing(connect(path)) as db:
            for ref, role, subject, channel, minute in contacts:
                ticket = intake(db, ref, role, subject, channel, minute)
                if ref != "c3":
                    handle(db, ticket, minute, "assign", "billing" if subject == "P9" else "support")
                if minute == 4:
                    handle(db, 1, 4, "reply", "answer1")
            handle(db, 4, 7, "reply", "answer4")
            handle(db, 2, 8, "reply", "answer2")
            handle(db, 3, 10, "assign", "engineering")
            report["routing"] = [list(row) for row in db.execute("""
                SELECT c.ref,t.role,t.subject,c.channel,c.minute,t.id
                FROM contact c JOIN ticket t ON t.id=c.ticket ORDER BY c.minute""")]
            report["at14"] = queue(db, 14)
            report["at15"] = queue(db, 15)
            handle(db, 3, 16, "reply", "answer3")
            report["at16"] = queue(db, 16)
            report["checkpoints"].append(audit(db, expected, ledger, visible, True))
        with closing(connect(path)) as db:
            # 注入外部核账后的快照。客服脚本没有发放能力。
            ledger.update(r2=10, r4=10)
            visible.update(r2=True, r4=True)
            report["checkpoints"].append(audit(db, expected, ledger, visible, True))
            visible["r3"] = True
            report["checkpoints"].append(audit(db, expected, ledger, visible, True))
            if report["checkpoints"][-1]["status"] != "review":
                raise ValueError("not ready for review")
            # 两个独立反例，保留原账本与三次正常核对。
            report["offset"] = audit(db, expected, dict(ledger, r2=5, r4=15), visible, True)
            report["incomplete"] = audit(db, expected, ledger, visible, False)
            for ticket in (1, 2, 3):
                handle(db, ticket, 25, "close", f"verified-{ticket}")
            report["at25"] = queue(db, 25)
            intake(db, *contacts[0])
            intake(db, "c6", "r1", "G7", "web", 30)
            report["at30"] = queue(db, 30)
            report["open_subjects"] = [s for s, in db.execute(
                "SELECT subject FROM ticket WHERE closed IS NULL ORDER BY id")]
    report["public"] = [bulletin(s) for s in report["checkpoints"]]
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    parser.add_argument("--check", type=Path, help="对照交互实验的固定回放")
    args = parser.parse_args()
    text = json.dumps(replay(), ensure_ascii=False, indent=2)
    if args.check and args.check.read_text(encoding="utf-8") != text + "\n":
        parser.error("SQLite replay differs from " + str(args.check))
    if args.out:
        with args.out.open("x", encoding="utf-8") as f:
            f.write(text + "\n")
    print(text)
