"""Short-lived service workers. Communicate through PostgreSQL and two Redis sockets."""
import json
import os
import sys

import psycopg2
import redis


def connect(root):
    return psycopg2.connect(host=root, user="lab", dbname="postgres", connect_timeout=3,
                            options="-c statement_timeout=5000 -c lock_timeout=200")


def client(root, name):
    return redis.Redis(unix_socket_path=f"{root}/{name}", decode_responses=True,
                       socket_timeout=2, socket_connect_timeout=1)


SCHEMA = """
CREATE TABLE sessions (player text PRIMARY KEY, epoch int NOT NULL);
CREATE TABLE moves (seq int PRIMARY KEY, points int NOT NULL);
CREATE TABLE checkpoint (seq int PRIMARY KEY, total int NOT NULL);
CREATE TABLE outbox (id text PRIMARY KEY, points int NOT NULL CHECK(points>0));
CREATE TABLE wallet (player text PRIMARY KEY, balance int NOT NULL, ver int NOT NULL);
INSERT INTO wallet VALUES ('R1',0,0);
CREATE TABLE receipt (id text PRIMARY KEY REFERENCES outbox, points int NOT NULL,
                      balance int NOT NULL, ver int UNIQUE NOT NULL);
CREATE TABLE quarantine (delivery text PRIMARY KEY, id text NOT NULL, points int NOT NULL);
"""


def gateway(db, crash=False):
    with db, db.cursor() as c:
        c.execute("""INSERT INTO sessions VALUES ('R1',1) ON CONFLICT(player)
                     DO UPDATE SET epoch=sessions.epoch+1 RETURNING epoch""")
        epoch, = c.fetchone()
    if crash:
        os._exit(70)
    return epoch


def room(db, epoch, seq, points, phase):
    # A single simulated room, checkpoint at move 1; move 2 ends the game.
    with db, db.cursor() as c:
        c.execute("SELECT epoch FROM sessions WHERE player='R1' FOR SHARE")
        if c.fetchone() != (epoch,):
            return "stale"
        c.execute("INSERT INTO moves VALUES (%s,%s) ON CONFLICT DO NOTHING", (seq, points))
        c.execute("SELECT points FROM moves WHERE seq=%s", (seq,))
        if c.fetchone() != (points,):
            return "conflict"
        if seq == 1:
            c.execute("INSERT INTO checkpoint VALUES (1,%s) ON CONFLICT DO NOTHING", (points,))
        if phase == "finish":
            c.execute("""SELECT total+sum(points) FROM checkpoint c JOIN moves m
                         ON m.seq>c.seq GROUP BY total""")
            total, = c.fetchone()
            c.execute("INSERT INTO outbox VALUES ('S1/M1/R1',%s) ON CONFLICT DO NOTHING", (total,))
            return total
    if phase == "crash":
        os._exit(71)
    return "saved"


def publish(db, bus):
    with db, db.cursor() as c:
        c.execute("SELECT id,points FROM outbox LEFT JOIN receipt USING(id,points) "
                  "WHERE receipt.ver IS NULL ORDER BY id")
        return [bus.xadd("awards", {"id": key, "points": value}) for key, value in c.fetchall()]


def settle(db, msg_id, key, amount, fault):
    with db, db.cursor() as c:
        # Serialize for this wallet, then read the receipt under READ COMMITTED.
        c.execute("SELECT balance,ver FROM wallet WHERE player='R1' FOR UPDATE")
        balance, ver = c.fetchone()
        c.execute("SELECT points FROM outbox WHERE id=%s", (key,))
        if c.fetchone() != (amount,):
            c.execute("INSERT INTO quarantine VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                      (msg_id, key, amount))
            return ["conflict"]
        c.execute("SELECT balance,ver FROM receipt WHERE id=%s", (key,))
        prior = c.fetchone()
        if prior:
            return ["replay", *prior]
        balance += amount
        ver += 1
        c.execute("UPDATE wallet SET balance=%s,ver=%s WHERE player='R1'", (balance, ver))
        if fault == "mid":
            os._exit(72)
        c.execute("INSERT INTO receipt VALUES (%s,%s,%s,%s)", (key, amount, balance, ver))
    if fault == "committed":
        os._exit(73)
    return ["granted", balance, ver]


def consume(db, bus, name, claim=None, fault=None):
    if claim:
        # Immediate takeover only after the harness has observed the old worker exit.
        entries = bus.xclaim("awards", "workers", name, 0, [claim])
    else:
        entries = bus.xreadgroup("workers", name, {"awards": ">"}, count=1)[0][1]
    (msg_id, event), = entries
    try:
        result = settle(db, msg_id, event["id"], int(event["points"]), fault)
    except psycopg2.errors.LockNotAvailable as error:
        return [msg_id, error.pgcode]
    if bus.xack("awards", "workers", msg_id) != 1:
        raise RuntimeError("lost delivery ownership")
    return [msg_id, *result]


def project(cache, balance, ver):
    # Reject delayed rank snapshots atomically.
    return cache.eval("""
        local v = redis.call('HGET',KEYS[1],'ver')
        if v and tonumber(v) >= tonumber(ARGV[2]) then return 0 end
        redis.call('HSET',KEYS[1],'balance',ARGV[1],'ver',ARGV[2])
        return 1
    """, 1, "rank:R1", balance, ver)


def rank(db, cache, minimum):
    try:
        balance, ver = cache.hmget("rank:R1", "balance", "ver")
        if ver is not None and int(ver) >= minimum:
            return ["hit", int(balance), int(ver)]
    except (redis.ConnectionError, redis.TimeoutError):
        pass
    with db, db.cursor() as c:
        c.execute("SELECT balance,ver FROM wallet WHERE player='R1'")
        balance, ver = c.fetchone()
    if ver < minimum:
        return ["pending"]
    try:
        project(cache, balance, ver)
        return ["refill", balance, ver]
    except (redis.ConnectionError, redis.TimeoutError):
        return ["database", balance, ver]


if __name__ == "__main__":
    root, role, args = sys.argv[1:]
    db = connect(root)
    bus, cache = client(root, "stream"), client(root, "cache")
    services = {"gateway": (gateway, db), "room": (room, db), "publish": (publish, db, bus),
                "consume": (consume, db, bus), "rank": (rank, db, cache), "project": (project, cache)}
    fn, *handles = services[role]
    print(json.dumps(fn(*handles, *json.loads(args))))
