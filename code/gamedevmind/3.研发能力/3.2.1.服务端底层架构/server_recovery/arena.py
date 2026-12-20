"""单赛季、每场一个获奖者。SQLite 保存受理记录、权威结果、榜单快照和邮件。"""
from pathlib import Path
import sqlite3


def check_tick(tick):
    if type(tick) is not int or tick < 0:
        raise ValueError("时间步必须是非负整数")


class Arena:
    def __init__(self, path: Path, limit=6):
        if type(limit) is not int or limit < 1:
            raise ValueError("受理上限必须为正整数")
        self.limit = limit
        self.db = sqlite3.connect(path, timeout=15)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS jobs(
                seq INTEGER PRIMARY KEY, match TEXT UNIQUE NOT NULL, role TEXT NOT NULL,
                gain INTEGER NOT NULL, coins INTEGER NOT NULL, queued INTEGER NOT NULL, done INTEGER);
            CREATE TABLE IF NOT EXISTS scores(
                role TEXT PRIMARY KEY, revision INTEGER NOT NULL, total INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS outbox(
                match TEXT PRIMARY KEY, role TEXT NOT NULL, revision INTEGER NOT NULL,
                total INTEGER NOT NULL, created INTEGER NOT NULL, ack INTEGER NOT NULL DEFAULT 0,
                UNIQUE(role,revision));
            CREATE TABLE IF NOT EXISTS board(
                role TEXT PRIMARY KEY, revision INTEGER NOT NULL, total INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS mail(
                match TEXT PRIMARY KEY, role TEXT NOT NULL, coins INTEGER NOT NULL, claimed INTEGER);
            CREATE TABLE IF NOT EXISTS receipts(
                match TEXT PRIMARY KEY, role TEXT NOT NULL, coins INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS wallets(role TEXT PRIMARY KEY, coins INTEGER NOT NULL);
        """)

    def close(self):
        self.db.close()

    def backlog(self):
        return self.db.execute("SELECT count(*) FROM jobs WHERE done IS NULL").fetchone()[0]

    def admit(self, match, role, gain, coins, tick):
        """重投先查原单。busy 表示未受理，权威对局方必须保留原结果。"""
        check_tick(tick)
        if (not all(isinstance(k, str) and k.strip() for k in (match, role))
                or not all(type(n) is int and 0 < n <= 1000000 for n in (gain, coins))):
            raise ValueError("对局、角色或奖励非法")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            old = self.db.execute("SELECT role,gain,coins,done FROM jobs WHERE match=?", (match,)).fetchone()
            if old:
                if old[:3] != (role, gain, coins):
                    raise ValueError("对局内容冲突")
                return "queued" if old[3] is None else "settled"
            if self.backlog() >= self.limit:
                return "busy"
            self.db.execute("INSERT INTO jobs(match,role,gain,coins,queued) VALUES(?,?,?,?,?)",
                            (match, role, gain, coins, tick))
            return "queued"

    def settle(self, tick, budget):
        """一次调用最多推进 budget 个任务，每场分别提交。"""
        check_tick(tick)
        if type(budget) is not int or budget < 0:
            raise ValueError("结算预算非法")
        completed = []
        for _ in range(budget):
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                job = self.db.execute("""SELECT match,role,gain,coins,queued FROM jobs
                    WHERE done IS NULL ORDER BY seq LIMIT 1""").fetchone()
                if not job:
                    break
                match, role, gain, coins, queued = job
                if tick < queued:
                    raise ValueError("结算早于受理")
                self.db.execute("""INSERT INTO scores VALUES(?,1,?)
                    ON CONFLICT(role) DO UPDATE SET revision=revision+1,total=total+excluded.total""",
                    (role, gain))
                self.db.execute("INSERT INTO mail(match,role,coins) VALUES(?,?,?)", (match, role, coins))
                self.db.execute("""INSERT INTO outbox(match,role,revision,total,created)
                    SELECT ?,role,revision,total,? FROM scores WHERE role=?""", (match, tick, role))
                self.db.execute("UPDATE jobs SET done=? WHERE match=?", (tick, match))
            completed.append(match)
        return completed

    def deliver(self, match, *, lose_ack=False):
        """发送不可变的完整分数，先提交展示视图，再单独确认。"""
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            event = self.db.execute("SELECT role,revision,total FROM outbox WHERE match=?",
                                    (match,)).fetchone()
            if not event:
                raise ValueError("事件不存在")
            role, revision, total = event
            old = self.db.execute("SELECT revision,total FROM board WHERE role=?", (role,)).fetchone()
            if old and old[0] == revision and old[1] != total:
                raise ValueError("同版异值，停止确认")
            if not old or old[0] < revision:
                self.db.execute("INSERT OR REPLACE INTO board VALUES(?,?,?)", event)
        if not lose_ack:
            with self.db:
                self.db.execute("UPDATE outbox SET ack=1 WHERE match=?", (match,))

    def consume(self, budget):
        if type(budget) is not int or budget < 0:
            raise ValueError("消费预算非法")
        batch = self.db.execute("""SELECT match FROM outbox WHERE ack=0
            ORDER BY created,rowid LIMIT ?""", (budget,)).fetchall()
        for (match,) in batch:
            self.deliver(match)
        return len(batch)

    def observe(self, tick):
        check_tick(tick)
        pending, oldest = self.db.execute(
            "SELECT count(*),min(created) FROM outbox WHERE ack=0").fetchone()
        truth = set(self.db.execute("SELECT * FROM scores"))
        shown = set(self.db.execute("SELECT * FROM board"))
        return pending, 0 if oldest is None else tick - oldest, truth == shown

    def claim(self, role, match, tick):
        """仅使用已认证角色和邮件键。金额取自冻结邮件，重试返回既有回执。"""
        check_tick(tick)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute("SELECT role,coins,claimed FROM mail WHERE match=?", (match,)).fetchone()
            if not row or row[0] != role:
                raise ValueError("无可领取的邮件")
            if row[2] is not None:
                receipt = self.db.execute("SELECT role,coins FROM receipts WHERE match=?", (match,)).fetchone()
                if receipt != row[:2]:
                    raise ValueError("已领状态与回执不符")
            else:
                self.db.execute("INSERT INTO receipts VALUES(?,?,?)", (match, role, row[1]))
                self.db.execute("""INSERT INTO wallets VALUES(?,?)
                    ON CONFLICT(role) DO UPDATE SET coins=coins+excluded.coins""", (role, row[1]))
                self.db.execute("UPDATE mail SET claimed=? WHERE match=?", (tick, match))
            return {"match": match, "role": role, "coins": row[1]}

    def balance(self, role):
        row = self.db.execute("SELECT coins FROM wallets WHERE role=?", (role,)).fetchone()
        return row[0] if row else 0
