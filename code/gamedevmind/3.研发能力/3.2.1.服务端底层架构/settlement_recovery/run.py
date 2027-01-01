"""Run only against private, disposable Linux Unix sockets. No host service is stopped."""
import argparse
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from datetime import datetime, timezone
from pathlib import Path

import psycopg2
import redis

from workers import SCHEMA, client, connect
from verify import verify


@contextmanager
def daemon(command, ready):
    process = subprocess.Popen(command, stdout=subprocess.DEVNULL)
    try:
        for _ in range(150):
            if process.poll() is not None:
                raise RuntimeError(f"{command[0]} exited {process.returncode}")
            try:
                if ready():
                    break
            except (redis.ConnectionError, psycopg2.OperationalError):
                pass
            time.sleep(.05)
        else:
            raise TimeoutError(command[0])
        yield process
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def start_redis(stack, root, name):
    conn = client(root, name)
    proc = stack.enter_context(daemon(
        ["redis-server", "--port", "0", "--unixsocket", f"{root}/{name}",
         "--dir", root, "--save", "", "--appendonly", "no"], conn.ping))
    stack.callback(conn.close)
    return proc, conn


def init(stack, root):
    bindir = os.environ.get("PG_BINDIR") or subprocess.check_output(
        ["pg_config", "--bindir"], text=True).strip()
    pg = Path(bindir)
    subprocess.run([pg / "initdb", "-U", "lab", "-D", root + "/data", "--no-locale",
                    "-E", "UTF8", "-A", "trust"], check=True, timeout=30, stdout=subprocess.DEVNULL)

    def ready():
        connect(root).close()
        return True

    stack.enter_context(daemon([pg / "postgres", "-D", root + "/data", "-h", "", "-k", root,
                                "-c", "log_min_messages=fatal"], ready))
    db = connect(root)
    stack.callback(db.close)
    with db, db.cursor() as c:
        c.execute(SCHEMA)
    return db


def state(db):
    with db, db.cursor() as c:
        c.execute("SELECT balance,ver FROM wallet WHERE player='R1'")
        wallet = list(c.fetchone())
        c.execute("SELECT id,points,balance,ver FROM receipt ORDER BY ver")
        return [wallet, [list(row) for row in c.fetchall()]]


def run(stack, root):
    db = init(stack, root)
    _, bus = start_redis(stack, root, "stream")
    cache_proc, cache = start_redis(stack, root, "cache")
    bus.xgroup_create("awards", "workers", "0", mkstream=True)
    result = dict(revision=os.environ.get("LAB_REVISION", "unversioned"),
                  utc=datetime.now(timezone.utc).isoformat(), platform=platform.system(),
                  python=platform.python_version(), postgres=db.server_version,
                  redis=bus.info()["redis_version"], psycopg2=psycopg2.__version__,
                  redis_py=redis.__version__)

    def call(role, *args, crash=0):
        child = subprocess.run([sys.executable, Path(__file__).with_name("workers.py"), root,
                                role, json.dumps(args)], stdout=subprocess.PIPE, timeout=12)
        if child.returncode != crash:
            raise RuntimeError((role, args, child.returncode))
        return child.returncode if crash else json.loads(child.stdout)

    def pending():
        return [[m["message_id"], m["times_delivered"]] for m in
                bus.xpending_range("awards", "workers", "-", "+", 10)]

    result["gateway"] = [call("gateway", True, crash=70), call("gateway"),
                         call("room", 1, 1, 99, "save")]
    result["room"] = [call("room", 2, 1, 4, "save"),
                      call("room", 2, 2, 6, "crash", crash=71),
                      call("room", 2, 2, 7, "finish"), call("room", 2, 2, 6, "finish")]
    msg, = call("publish")
    with db, db.cursor() as c:
        c.execute("SELECT * FROM wallet FOR UPDATE")
        result["timeout"] = [call("consume", "busy"), pending()]
    result["rollback"] = [call("consume", "before", msg, "mid", crash=72), state(db), pending()]
    result["unknown"] = [call("consume", "after", msg, "committed", crash=73), state(db), pending()]
    result["takeover"] = [call("consume", "restart", msg), state(db), pending(), call("publish")]
    result["warm"] = call("rank", 1)

    cache_proc.kill()
    result["cacheExit"] = cache_proc.wait(5)
    result["offline"] = [call("rank", 1)]
    with db, db.cursor() as c:
        c.execute("INSERT INTO outbox VALUES ('S1/M2/R1',20)")
    ids = call("publish") + call("publish")
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda name: call("consume", name), ["peer1", "peer2"]))
    result["parallel"] = [ids, results, state(db)]
    result["offline"].append(call("rank", 2))
    bad = bus.xadd("awards", {"id": "S1/M2/R1", "points": 200})
    result["conflict"] = [bad, call("consume", "audit")]
    start_redis(stack, root, "cache")
    result["rebuild"] = [call("project", 10, 1), call("rank", 2), call("project", 10, 1),
                         call("rank", 2), call("rank", 3)]
    with db, db.cursor() as c:
        c.execute("SELECT * FROM quarantine")
        quarantined = [list(row) for row in c.fetchall()]
        c.execute("SELECT * FROM outbox ORDER BY id")
        outbox = [list(row) for row in c.fetchall()]
    result["final"] = [outbox, state(db), pending(), quarantined, call("publish")]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    for name in list(os.environ):
        if name.startswith("PG") and name != "PG_BINDIR":
            del os.environ[name]
    with tempfile.TemporaryDirectory(prefix="settle-", dir="/tmp") as tmp, ExitStack() as stack:
        data = run(stack, tmp)
        verify(data)
    raw = json.dumps(data, indent=2) + "\n"
    if str(args.output) == "-":
        sys.stdout.write(raw)
    else:
        args.output.write_text(raw, encoding="utf8")
    print("PASS", data["platform"], data["postgres"], data["redis"], data["final"], file=sys.stderr)
