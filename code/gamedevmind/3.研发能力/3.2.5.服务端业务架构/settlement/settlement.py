"""结果库和两个角色库独立提交。进程内调用模拟跨区消息。"""
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory


class Settlement:
    def __init__(self, root):
        self.root = root
        self.db = sqlite3.connect(root / "matches.db", timeout=10)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS results(
                match TEXT PRIMARY KEY, version INTEGER, winner TEXT);
            CREATE TABLE IF NOT EXISTS outbox(
                match TEXT, region TEXT, role TEXT, reward TEXT, amount INTEGER,
                ack INTEGER DEFAULT 0, PRIMARY KEY(match,region,role,reward));
        """)
        for region in ("A", "B"):
            with closing(self.shard(region)) as shard:
                shard.executescript("""
                    CREATE TABLE IF NOT EXISTS receipts(
                        match TEXT, role TEXT, reward TEXT, amount INTEGER,
                        PRIMARY KEY(match,role,reward));
                    CREATE TABLE IF NOT EXISTS inventory(
                        role TEXT, reward TEXT, amount INTEGER, PRIMARY KEY(role,reward));
                """)

    def shard(self, region):
        if region not in ("A", "B"):
            raise ValueError("未知区服")
        return sqlite3.connect(self.root / f"{region}.db", timeout=10)

    def close(self):
        self.db.close()

    def finish(self, match, version, winner, players):
        # 教学约束：每个区服各有一名选手，归属来自冻结的参赛快照。
        if (not isinstance(match, str) or not match.strip() or type(version) is not int or version < 1
                or set(players) != {"A", "B"} or winner not in players
                or any(not isinstance(r, str) or not r.strip() for r in players.values())):
            raise ValueError("结果或归属不明，转人工复核")
        rewards = [(k, players[k], "gold", 10 if k == winner else 3) for k in ("A", "B")]
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            old = self.db.execute("SELECT version,winner FROM results WHERE match=?", (match,)).fetchone()
            if old:
                rows = self.db.execute("""SELECT region,role,reward,amount FROM outbox
                    WHERE match=? ORDER BY region""", (match,)).fetchall()
                if old != (version, winner) or rows != rewards:
                    raise ValueError("结算冲突，保留原结果并人工复核")
                return
            self.db.execute("INSERT INTO results VALUES(?,?,?)", (match, version, winner))
            self.db.executemany("""INSERT INTO outbox(match,region,role,reward,amount)
                VALUES(?,?,?,?,?)""", [(match, *row) for row in rewards])

    def pending(self):
        return self.db.execute("SELECT match,region FROM outbox WHERE ack=0 ORDER BY match,region").fetchall()

    def deliver(self, match, region, *, offline=False, lose_ack=False):
        row = self.db.execute("SELECT role,reward,amount FROM outbox WHERE match=? AND region=?",
                              (match, region)).fetchone()
        if not row:
            raise ValueError("无对应结算")
        if offline:
            return "offline"
        role, reward, amount = row
        # 即使中心已确认，也允许重复消息到达，检验消费端的本地约束。
        with closing(self.shard(region)) as shard, shard:
            shard.execute("BEGIN IMMEDIATE")
            old = shard.execute("SELECT amount FROM receipts WHERE match=? AND role=? AND reward=?",
                                (match, role, reward)).fetchone()
            if old and old != (amount,):
                raise ValueError("历史回执冲突，停止投递")
            if not old:
                shard.execute("INSERT INTO receipts VALUES(?,?,?,?)", (match, role, reward, amount))
                shard.execute("""INSERT INTO inventory VALUES(?,?,?)
                    ON CONFLICT(role,reward) DO UPDATE SET amount=amount+excluded.amount""",
                    (role, reward, amount))
        if lose_ack:
            return "unconfirmed"
        with self.db:
            self.db.execute("UPDATE outbox SET ack=1 WHERE match=? AND region=?", (match, region))
        return "confirmed"

    def standings(self):
        return self.db.execute("""SELECT o.region,o.role,count(*) FROM results r
            JOIN outbox o ON r.match=o.match AND r.winner=o.region
            GROUP BY o.region,o.role ORDER BY count(*) DESC,o.region,o.role""").fetchall()


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        with closing(Settlement(Path(tmp))) as service:
            service.finish("M1", 1, "A", {"A": "R1", "B": "R2"})
            service.deliver("M1", "A", lose_ack=True)
            service.deliver("M1", "B", offline=True)
            print("未确认", service.pending())
            for job in reversed(service.pending()):
                service.deliver(*job)
            print("复核后", service.pending(), "胜场", service.standings())
