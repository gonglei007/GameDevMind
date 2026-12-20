#!/usr/bin/env python3
"""单库 GM 演练。actor 由可信调用方提供，权限由服务端角色表决定。"""
import json
import re
import sqlite3
from enum import Enum
from threading import RLock


class Permission(Enum):
    PLAYER = 0
    MODERATOR = 1
    GM = 2
    ADMIN = 3
    DEVELOPER = 4


DEMO_ROLES = {
    "客服": Permission.MODERATOR, "运营": Permission.GM,
    "甲": Permission.ADMIN, "乙": Permission.ADMIN, "丙": Permission.ADMIN,
    "开发": Permission.DEVELOPER,
}
ADMIN = {Permission.ADMIN}
OPS = ADMIN | {Permission.GM}
READ = OPS | {Permission.MODERATOR}
COMMANDS = {
    "lookup_player": READ, "online_count": READ, "list_commands": READ,
    "ban_player": OPS, "unban_player": OPS, "broadcast": ADMIN,
    "add_gold": OPS, "add_item": OPS, "approve": ADMIN, "reject": ADMIN,
    "deliver": OPS, "inspect": OPS,
}


class Denied(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Denied(message)


def positive(value):
    number = str(value)
    require(re.fullmatch(r"[1-9][0-9]{0,8}", number), "必须是 1 到 999999999 的整数")
    return int(number)


class GMSystem:
    """一个实例使用一个连接。多个实例可共享同一 SQLite 文件。"""

    def __init__(self, database=":memory:", roles=None):
        self.roles = dict(DEMO_ROLES if roles is None else roles)
        self.lock = RLock()
        self.db = sqlite3.connect(database, timeout=10, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS players(
                id INTEGER PRIMARY KEY, name TEXT, gold INTEGER, banned INTEGER DEFAULT 0);
            INSERT OR IGNORE INTO players(id,name,gold) VALUES
                (1001,'勇者小明',5000),(1002,'法师小红',3200),(1003,'刺客小黑',15000);
            CREATE TABLE IF NOT EXISTS inventory(
                player INTEGER, item INTEGER, quantity INTEGER, PRIMARY KEY(player,item));
            CREATE TABLE IF NOT EXISTS tickets(
                id TEXT PRIMARY KEY, applicant TEXT, action TEXT, player INTEGER,
                item INTEGER, quantity INTEGER, reason TEXT, state TEXT);
            CREATE TABLE IF NOT EXISTS approvals(
                ticket TEXT, reviewer TEXT, PRIMARY KEY(ticket,reviewer));
            CREATE TABLE IF NOT EXISTS grants(
                ticket TEXT PRIMARY KEY, receipt TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS audit(
                id INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP, actor TEXT,
                command TEXT, ticket TEXT, success INTEGER, detail TEXT);
            CREATE TABLE IF NOT EXISTS announcements(message TEXT);
        """)

    def close(self):
        self.db.close()

    def _player(self, raw):
        row = self.db.execute("SELECT * FROM players WHERE id=?", (positive(raw),)).fetchone()
        require(row, "玩家不存在")
        player = dict(row)
        player["items"] = dict(self.db.execute(
            "SELECT item,quantity FROM inventory WHERE player=?", (player["id"],)))
        return player

    def execute(self, gm_name, permission, command_name, args, *, ticket="", reason=""):
        """补发命令只创建工单。审批与执行只接受原工单号，不接收重填的金额。"""
        # BEGIN IMMEDIATE serializes competing connections before the first read.
        with self.lock, self.db:
            self.db.execute("BEGIN IMMEDIATE")
            try:
                role = self.roles.get(gm_name)
                require(role is permission and role in COMMANDS.get(command_name, ()), "权限不足或命令未知")
                require(isinstance(args, (list, tuple)), "参数格式错误")
                result = self._dispatch(gm_name, role, command_name, tuple(args), ticket, reason)
                error = None
            except Denied as exc:
                # 业务拒绝均发生在修改之前。其他异常由连接上下文回滚整个事务。
                error = str(exc)
                result = None
            self.db.execute(
                "INSERT INTO audit(actor,command,ticket,success,detail) VALUES(?,?,?,?,?)",
                (gm_name, command_name, str(ticket), error is None,
                 error or (str(result) if ticket else "完成")))
            return {"success": error is None, "result": result, "error": error}

    def _dispatch(self, actor, role, command, args, ticket, reason):
        if command in {"add_gold", "add_item", "approve", "reject", "deliver", "inspect"}:
            require(isinstance(ticket, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", ticket),
                    "缺少有效业务工单号")
            row = self.db.execute("SELECT * FROM tickets WHERE id=?", (ticket,)).fetchone()
            if command in {"add_gold", "add_item"}:
                require(len(args) == (2 if command == "add_gold" else 3), "补发参数错误")
                require(isinstance(reason, str) and 0 < len(reason.strip()) <= 200, "请填写补发原因")
                player = self._player(args[0])["id"]
                item = positive(args[1]) if command == "add_item" else 0
                require(item in (0, 2001, 2002, 2003), "物品不存在")
                fields = (actor, command, player, item, positive(args[-1]), reason.strip())
                if row:
                    require(tuple(row[k] for k in ("applicant", "action", "player", "item", "quantity", "reason")) == fields, "工单已绑定其他申请内容")
                    return row["state"]
                self.db.execute("INSERT INTO tickets VALUES(?,?,?,?,?,?,?,'pending')", (ticket, *fields))
                return "pending"

            require(row and not args and not reason, "请仅提供已有工单号")
            if command == "inspect":
                return dict(row, reviewers=self._reviewers(ticket))
            if command == "deliver":
                return self._deliver(actor, row)
            require(row["applicant"] != actor, "禁止自批")
            require(row["state"] == "pending", "工单不在待审批状态")
            if command == "reject":
                self.db.execute("UPDATE tickets SET state='rejected' WHERE id=?", (ticket,))
                return "rejected"
            reviewers = self._reviewers(ticket)
            require(actor not in reviewers, "不能重复审批")
            self.db.execute("INSERT INTO approvals VALUES(?,?)", (ticket, actor))
            if reviewers:
                self.db.execute("UPDATE tickets SET state='approved' WHERE id=?", (ticket,))
                return "approved"
            return "pending"

        require(not ticket and not reason, "普通命令不接受补发参数")
        if command == "list_commands":
            return sorted(k for k, roles in COMMANDS.items() if role in roles)
        if command == "online_count":
            return "模拟在线人数 3"
        if command == "broadcast":
            require(len(args) == 1 and str(args[0]).strip(), "请输入公告")
            self.db.execute("INSERT INTO announcements VALUES(?)", args)
            return "已发送"
        require(len(args) == 1 or (command == "ban_player" and len(args) == 2), "玩家参数错误")
        player = self._player(args[0])
        if command == "lookup_player":
            return player
        require(command in {"ban_player", "unban_player"}, "未知命令")
        self.db.execute("UPDATE players SET banned=? WHERE id=?", (command == "ban_player", player["id"]))
        return "已封禁" if command == "ban_player" else "已解封"

    def _reviewers(self, ticket):
        return [r[0] for r in self.db.execute("SELECT reviewer FROM approvals WHERE ticket=?", (ticket,))]

    def _deliver(self, actor, row):
        require(actor == row["applicant"], "仅申请人可执行")
        ticket = row["id"]
        if row["state"] == "delivered":
            receipt = self.db.execute("SELECT receipt FROM grants WHERE ticket=?", (ticket,)).fetchone()
            return json.loads(receipt[0])
        reviewers = self._reviewers(ticket)
        require(row["state"] == "approved" and len(reviewers) == 2 and
                all(self.roles.get(r) in ADMIN and r != actor for r in reviewers), "需要两名有效审批人")
        player, item, quantity = row["player"], row["item"], row["quantity"]
        if row["action"] == "add_gold":
            self.db.execute("UPDATE players SET gold=gold+? WHERE id=?", (quantity, player))
        else:
            self.db.execute("""INSERT INTO inventory VALUES(?,?,?)
                ON CONFLICT(player,item) DO UPDATE SET quantity=quantity+excluded.quantity""",
                (player, item, quantity))
        receipt = dict(ticket=ticket, player=player, action=row["action"], item=item, quantity=quantity)
        self.db.execute("INSERT INTO grants VALUES(?,?)", (ticket, json.dumps(receipt)))
        self.db.execute("UPDATE tickets SET state='delivered' WHERE id=?", (ticket,))
        return receipt

    def get_recent_logs(self, count=20):
        with self.lock:
            return [dict(r) for r in self.db.execute("SELECT * FROM audit ORDER BY id DESC LIMIT ?", (count,))]

    def audit_report(self):
        return "\n".join(f"{r['actor']} {r['command']} {r['ticket']} {r['success']} {r['detail']}"
                         for r in reversed(self.get_recent_logs()))


def run_demo():
    gm = GMSystem()
    try:
        for actor, command in [("运营", "add_gold"), ("甲", "approve"), ("乙", "approve"),
                               ("运营", "deliver"), ("运营", "deliver")]:
            create = command == "add_gold"
            gm.execute(actor, gm.roles[actor], command, [1002, 10] if create else [],
                       ticket="T-7", reason="结算漏发" if create else "")
        print(gm.audit_report())
        print(gm.execute("客服", Permission.MODERATOR, "lookup_player", [1002])["result"])
    finally:
        gm.close()


if __name__ == "__main__":
    run_demo()
