"""换号、建单重试与原单补查。固定测试身份，单设备，单商品，零期初，无消费。"""
from contextlib import closing
from dataclasses import dataclass, replace
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "artile-sample-code/06-operations/06-payment"))
from payment_verify import PaymentSystem, example


# 模拟已由服务端核验的渠道身份。测试票据没有认证能力。
IDENTITIES = {"ticket-1": "U1", "ticket-2": "U2"}
ROLES = {("U1", "A"): "R1", ("U1", "C"): "R3", ("U2", "B"): "R2"}


@dataclass(frozen=True)
class Session:
    user: str
    region: str
    role: str


class Device:
    """服务端保存当前会话对象。用对象身份模拟代次，不能序列化为实际登录凭证。"""

    def __init__(self):
        self.current = self.attempt = None

    def begin(self):
        self.current = None
        self.attempt = object()
        return self.attempt

    def complete(self, attempt, ticket, region):
        if attempt is None or attempt is not self.attempt:
            return None
        self.attempt = None
        user = IDENTITIES.get(ticket)
        role = ROLES.get((user, region))
        if role:
            self.current = Session(user, region, role)
        return self.current

    def active(self, session):
        return session is not None and session is self.current


class Shop(PaymentSystem):
    def __init__(self, path, lookup, device):
        super().__init__(path, lookup)
        self.device = device
        self.db.execute("""CREATE TABLE IF NOT EXISTS requests(
            user TEXT NOT NULL, intent TEXT NOT NULL, oid TEXT UNIQUE NOT NULL,
            region TEXT NOT NULL, role TEXT NOT NULL, PRIMARY KEY(user,intent))""")

    def order(self, session, intent):
        if not self.device.active(session):
            raise PermissionError("会话已失效")
        if not isinstance(intent, str) or not intent.strip():
            raise ValueError("缺少购买意图")
        destination = (session.region, session.role)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            old = self.db.execute("""SELECT oid,region,role FROM requests
                WHERE user=? AND intent=?""", (session.user, intent)).fetchone()
            if old:
                if old[1:] != destination:
                    raise ValueError("收件人冲突")
                return old[0]
            oid = uuid4().hex
            self.db.execute("INSERT INTO requests VALUES(?,?,?,?,?)",
                            (session.user, intent, oid, *destination))
            # 基类使用同一个 SQLite 连接，退出 create_order 时一并提交两行。
            self.create_order(oid, *destination)
            return oid

    def status(self, session, oid):
        if not self.device.active(session):
            raise PermissionError("会话已失效")
        row = self.db.execute("""SELECT o.state FROM orders o JOIN requests r ON r.oid=o.id
            WHERE o.id=? AND r.user=? AND r.region=? AND r.role=?
            AND o.region=r.region AND o.role=r.role""",
            (oid, session.user, session.region, session.role)).fetchone()
        if not row:
            raise PermissionError("不可查看该订单")
        return row[0]

    def check_recipients(self):
        """仅覆盖本演练的已发订单，零期初且没有消费。停写后使用。"""
        expected = {}
        for region, role, units, state, gr, who, got, recipient_region, recipient in self.db.execute("""
                SELECT o.region,o.role,o.units,o.state,g.region,g.role,g.units,r.region,r.role
                FROM orders o LEFT JOIN grants g ON o.id=g.order_id
                LEFT JOIN requests r ON r.oid=o.id"""):
            if (region, role) != (recipient_region, recipient):
                raise ValueError("建单归属不符")
            if state != "delivered" and got is None:
                continue
            if state != "delivered" or (region, role, units) != (gr, who, got):
                raise ValueError("发放明细不符")
            key = (region, role)
            expected[key] = expected.get(key, 0) + units
        actual = self.db.execute("SELECT region,role,units FROM wallets ORDER BY region,role").fetchall()
        if actual != sorted((*key, value) for key, value in expected.items()):
            raise ValueError("角色库存不符")


def run():
    device = Device()
    bill = {}
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "shop.db"
        with closing(Shop(path, bill.get, device)) as shop:
            a = device.complete(device.begin(), "ticket-1", "A")
            oid = shop.order(a, "click-7")  # 丢弃建单响应
            paid = replace(example(), order_id=oid)
        with closing(Shop(path, bill.get, device)) as shop:
            print("same order", shop.order(a, "click-7") == oid)
            b = device.complete(device.begin(), "ticket-2", "B")
            print("show old callback", device.active(a))
            bill[paid.key] = replace(paid, status="pending")
            print("lookup", shop.handle_callback(paid.key))
            bill[paid.key] = paid  # 模拟渠道账单先可查，付款通知还在路上
            print("paid without grant", len(shop.reconcile([paid])[0]))
            print("support", shop.handle_callback(paid.key))
            print("notification", shop.handle_callback(paid.key))
            print("current", b.user, "wallets", shop.db.execute("SELECT * FROM wallets").fetchall())
            print("differences", tuple(map(len, shop.reconcile([paid]))))
            shop.check_recipients()
            print("recipients ok")


if __name__ == "__main__":
    run()
