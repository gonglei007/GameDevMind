"""一次性商品示例。模拟渠道按交易号回查，不接受客户端提供的到账数量。"""
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory


@dataclass(frozen=True)
class Purchase:
    channel: str
    app: str
    environment: str
    transaction: str
    order_id: str
    product: str
    cents: int
    currency: str
    status: str

    @property
    def key(self):
        return self.channel, self.app, self.environment, self.transaction


class PaymentSystem:
    """lookup 代表服务端可信查单适配器。示例仅售一种一次性商品。"""

    def __init__(self, path, lookup):
        self.lookup = lookup
        self.db = sqlite3.connect(path, timeout=10)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS orders(
              id TEXT PRIMARY KEY, channel TEXT, app TEXT, environment TEXT,
              product TEXT, cents INTEGER, currency TEXT, region TEXT, role TEXT,
              units INTEGER, state TEXT);
            CREATE TABLE IF NOT EXISTS claims(
              channel TEXT, app TEXT, environment TEXT, tx TEXT, order_id TEXT,
              PRIMARY KEY(channel,app,environment,tx));
            CREATE TABLE IF NOT EXISTS grants(
              channel TEXT, app TEXT, environment TEXT, tx TEXT,
              order_id TEXT UNIQUE, region TEXT, role TEXT, units INTEGER,
              PRIMARY KEY(channel,app,environment,tx));
            CREATE TABLE IF NOT EXISTS wallets(
              region TEXT, role TEXT, units INTEGER, PRIMARY KEY(region,role));
            CREATE TABLE IF NOT EXISTS review(
              channel TEXT, app TEXT, environment TEXT, tx TEXT, order_id TEXT, reason TEXT,
              PRIMARY KEY(channel,app,environment,tx,order_id,reason));
        """)

    def close(self):
        self.db.close()

    def create_order(self, order_id, region, role, environment="test"):
        if not all(isinstance(v, str) and v.strip() for v in (order_id, region, role, environment)):
            raise ValueError("缺少订单或归属")
        with self.db:
            self.db.execute("""INSERT INTO orders VALUES
                (?,'demo','game',?,'gem10',600,'CNY',?,?,10,'pending')""",
                (order_id, environment, region, role))

    def close_order(self, order_id):
        with self.db:
            self.db.execute("UPDATE orders SET state='closed' WHERE id=? AND state='pending'",
                            (order_id,))

    def handle_callback(self, key):
        # 通知只触发查单。远端请求在写事务外完成，未知结果保留待查状态。
        if not isinstance(key, tuple) or len(key) != 4 or not all(isinstance(k, str) and k.strip() for k in key):
            raise ValueError("交易键不完整")
        paid = self.lookup(key)
        if paid is None or paid.status == "pending":
            return "pending"
        if paid.key != key or not isinstance(paid.order_id, str) or not paid.order_id.strip():
            raise ValueError("渠道返回与请求不符")
        oid = paid.order_id

        def review(reason):
            self.db.execute("INSERT OR IGNORE INTO review VALUES(?,?,?,?,?,?)", (*key, oid, reason))
            return reason

        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            order = self.db.execute("""SELECT channel,app,environment,product,cents,currency,
                region,role,units,state FROM orders WHERE id=?""", (oid,)).fetchone()
            if not order:
                return review("missing_order")
            if paid.status != "paid":
                return review("check_status")
            if type(paid.cents) is not int or order[:6] != (*key[:3], paid.product, paid.cents, paid.currency):
                return review("mismatch")
            owner = self.db.execute("""SELECT order_id FROM claims
                WHERE channel=? AND app=? AND environment=? AND tx=?""", key).fetchone()
            if owner and owner != (oid,):
                return review("conflict")
            if not owner:
                self.db.execute("INSERT INTO claims VALUES(?,?,?,?,?)", (*key, oid))
            existing = self.db.execute("""SELECT order_id FROM grants
                WHERE channel=? AND app=? AND environment=? AND tx=?""", key).fetchone()
            if existing:
                return "delivered" if existing == (oid,) else review("conflict")
            region, role, units, state = order[6:]
            if state == "closed":
                return review("late")
            if state != "pending":
                return review("conflict")
            self.db.execute("INSERT INTO grants VALUES(?,?,?,?,?,?,?,?)",
                            (*key, oid, region, role, units))
            self.db.execute("""INSERT INTO wallets VALUES(?,?,?)
                ON CONFLICT(region,role) DO UPDATE SET units=units+excluded.units""",
                (region, role, units))
            self.db.execute("UPDATE orders SET state='delivered' WHERE id=?", (oid,))
            return "delivered"

    def reconcile(self, bill):
        """比较同一完整窗口内已付款交易和本地发放，异常只列差异，不自动发放。"""
        remote = {}
        for p in bill:
            if p.status != "paid":
                continue
            if p.key in remote and remote[p.key] != p:
                raise ValueError("账单同键冲突")
            remote[p.key] = p
        rows = self.db.execute("""SELECT g.channel,g.app,g.environment,g.tx,g.order_id,
            o.product,o.cents,o.currency FROM grants g JOIN orders o ON o.id=g.order_id""")
        local = {r[:4]: r[4:] for r in rows}
        different = {k for k in remote.keys() & local.keys()
                     if local[k] != (remote[k].order_id, remote[k].product,
                                     remote[k].cents, remote[k].currency)}
        return remote.keys() - local.keys(), local.keys() - remote.keys(), different


def example():
    return Purchase("demo", "game", "test", "T7", "O7", "gem10", 600, "CNY", "paid")


if __name__ == "__main__":
    p = example()
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "orders.db"
        with closing(PaymentSystem(path, {p.key: p}.get)) as service:
            service.create_order("O7", "A", "R1")
            service.handle_callback(p.key)  # 响应丢失
        with closing(PaymentSystem(path, {p.key: p}.get)) as service:
            print(service.handle_callback(p.key), service.db.execute("SELECT * FROM wallets").fetchall())
            print("对账差异", service.reconcile([p]))
