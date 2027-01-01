"""Replay identical lost replies against two policies. Use disposable SQLite files only."""
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "3.2.1.服务端底层架构/server_recovery"),
                str(HERE.parent / "settlement")]
from arena import Arena
from loopback import request
from settlement import Settlement


def require(ok, message):
    if not ok:
        raise ValueError(message)


def reconnect(root, repair, fault="lost_response"):
    path = root / "arena.db"
    with closing(Arena(path)) as service:
        service.admit("M", "R", 5, 10, 0)
        service.settle(1, 1)
        result = request(service, "R", "M", fault)
        require(result == ("eof" if fault == "lost_response" else "timeout", None), "fault not reached")
        before = service.balance("R")
    # A reply was lost. A second TCP connection must still refer to the same business.
    with closing(Arena(path)) as fresh:
        key = "M" if repair else "M-replacement"
        if not repair:
            fresh.admit(key, "R", 5, 10, 2)
            fresh.settle(3, 1)
        require(request(fresh, "R", key) == ("ok", {"role": "R", "match": key, "coins": 10}),
                "retry was not acknowledged")
    with closing(Arena(path)) as audit:
        keys = [r[0] for r in audit.db.execute("SELECT match FROM receipts WHERE role='R' ORDER BY match")]
        return dict(reply=result[0], committed=before, balance=audit.balance("R"), receipts=keys)


def cross_region(root, repair):
    owners = {"A": "R1", "B": "R2"}
    with closing(Settlement(root)) as service:
        service.finish("M1", 1, "A", owners)
        require(service.deliver("M1", "A", lose_ack=True) == "unconfirmed", "ack was delivered")
        require(service.deliver("M1", "B", offline=True) == "offline", "B was online")
        require(service.pending() == [("M1", "A"), ("M1", "B")], "unexpected pending set")
    with closing(Settlement(root)) as retry:
        # A new delivery ID is not a new match. Replay the same authoritative result.
        retry.finish("M1" if repair else "M1-retry", 1, "A", owners)
        for job in reversed(retry.pending()):
            retry.deliver(*job)
        retry.deliver("M1", "A")  # late duplicate after the queue drained
    with closing(Settlement(root)) as audit:
        rows = {}
        for region, role in owners.items():
            with closing(audit.shard(region)) as db:
                wallet = db.execute("SELECT role, reward, amount FROM inventory").fetchall()
                require(len(wallet) == 1 and wallet[0][:2] == (role, "gold"), "wrong payee")
                ledger = db.execute("SELECT match, amount FROM receipts ORDER BY match").fetchall()
                require(sum(value for _, value in ledger) == wallet[0][2], "wallet and ledger differ")
                rows[region] = wallet[0][2]
        return dict(rows, results=audit.db.execute("SELECT count(*) FROM results").fetchone()[0],
                    pending=len(audit.pending()), wins=audit.standings()[0][2])


EXPECTED = {
    "Reconnect": {
        "broken": dict(reply="eof", committed=10, balance=20, receipts=["M", "M-replacement"]),
        "repaired": dict(reply="eof", committed=10, balance=10, receipts=["M"]),
    },
    "CrossRegion": {
        "broken": dict(A=20, B=6, results=2, pending=0, wins=2),
        "repaired": dict(A=10, B=3, results=1, pending=0, wins=1),
    },
}


def verify(rows):
    for key, pair in EXPECTED.items():
        require(rows[key]["broken"] != pair["repaired"], f"{key}: fault escaped detection")
        require(rows[key]["broken"] == pair["broken"], f"{key}: unexpected fault")
        require(rows[key]["repaired"] == pair["repaired"], f"{key}: regression")


def exercise():
    rows = {}
    for name, scenario in (("Reconnect", reconnect), ("CrossRegion", cross_region)):
        rows[name] = {}
        for policy in ("broken", "repaired"):
            with TemporaryDirectory() as tmp:
                rows[name][policy] = scenario(Path(tmp), policy == "repaired")
    verify(rows)
    return rows


if __name__ == "__main__":
    revision = os.getenv("LAB_REVISION") or subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=HERE, text=True).strip()
    print(json.dumps(dict(revision=revision, platform=platform.system(), python=platform.python_version(),
                          sqlite=sqlite3.sqlite_version, rows=exercise(), utc=datetime.now(timezone.utc).isoformat()),
                     indent=2))
