"""单渠道、CNY、每帐号一个角色。日序号从 0 开始，输入模拟渠道已核实的事实。"""
from contextlib import closing
from dataclasses import dataclass, replace
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "artile-sample-code/06-operations/06-payment"))
from payment_verify import PaymentSystem, example


@dataclass(frozen=True)
class Charge:
    user: str
    day: int
    kind: str
    cents: int
    currency: str = "CNY"


@dataclass(frozen=True)
class Access:
    user: str
    version: int
    start: int
    end: int
    renew: bool
    revoked: bool = False


def remember(rows, key, value):
    if not key:
        raise ValueError("missing id")
    if key in rows and rows[key] != value:
        raise ValueError("conflicting event")
    rows[key] = value


class Ledger:
    """教学报表在内存中重建。充值交付另用 PaymentSystem 文件库。"""
    def __init__(self):
        self.charges = {}
        self.refunds = {}
        self.access = {}
        self.ads = {}
        self.rewards = {}

    def charge(self, tx, row):
        if (row.currency != "CNY" or row.kind not in ("pack", "start", "renew")
                or type(row.cents) is not int or row.cents <= 0 or not row.user):
            raise ValueError("invalid charge")
        remember(self.charges, tx, row)

    def refund(self, tx, day, cents):
        # 每笔交易只允许一次全额退款。保留原收款和原交付记录。
        paid = self.charges.get(tx)
        if not paid or day < paid.day or type(cents) is not int or cents != paid.cents:
            raise ValueError("review refund")
        remember(self.refunds, tx, (day, cents))

    def update(self, contract, row):
        # version 是服务端归一化后的快照版本，不是回调到达次序。
        if not contract or not row.user or row.version < 1 or row.start >= row.end:
            raise ValueError("invalid snapshot")
        old = self.access.get(contract)
        if old:
            if old.user != row.user or (old.version == row.version and old != row):
                raise ValueError("conflicting subscription")
            if old.version >= row.version:
                return
        self.access[contract] = row

    def allowed(self, contract, user, day):
        row = self.access.get(contract)
        return bool(row and row.user == user and not row.revoked and row.start <= day < row.end)

    def impression(self, key, user, day, micros, currency="CNY"):
        if type(micros) is not int or micros < 0 or currency != "CNY" or not user:
            raise ValueError("invalid impression")
        remember(self.ads, key, (user, day, micros))

    def reward(self, key, user):
        # 已核实的激励事件，每笔给一次复活机会。展示收入另记。
        if not user:
            raise ValueError("unknown player")
        remember(self.rewards, key, user)

    def metrics(self, begin, end, active, viewers, starters):
        """内购按活跃帐号过滤，广告按全部展示计算。金额以元计，零分母留空。"""
        (_, visits, _, buyers, payers), _, (count, micros) = self.report(
            begin, end, active, viewers, starters)
        gross = sum(p.cents for p in self.charges.values()
                    if begin <= p.day < end and p.user in active)
        return {
            "store_conversion": Fraction(buyers, visits) if visits else None,
            "payer_share": Fraction(payers, len(active)) if active else None,
            "arpu": Fraction(gross, 100 * len(active)) if active else None,
            "arppu": Fraction(gross, 100 * payers) if payers else None,
            "ecpm": Fraction(micros * 1000, 1_000_000 * count) if count else None,
        }

    def report(self, begin, end, active, viewers, starters):
        """同一窗口内的去重帐号集合。样例假定所有商城交易均可回连到购买意图。"""
        if begin >= end or not starters <= viewers <= active:
            raise ValueError("invalid cohort")
        paid = [p for p in self.charges.values() if begin <= p.day < end]
        buyers = {p.user for p in paid if p.kind != "renew"}
        if not buyers <= starters:
            raise ValueError("unattributed purchase")
        payers = {p.user for p in paid} & active
        gross = sum(p.cents for p in paid)
        refunds = sum(n for day, n in self.refunds.values() if begin <= day < end)
        ads = [n for _, day, n in self.ads.values() if begin <= day < end]
        return (len(active), len(viewers), len(starters), len(buyers), len(payers)), (
            len(paid), gross, refunds, gross - refunds), (len(ads), sum(ads))


def topups(path, ledger):
    # 账单指明两笔已收款。另有 U3 的未决订单，不计入收款。
    first = example()
    second = replace(first, transaction="T8", order_id="O8")
    bill = {p.key: p for p in (first, second)}
    with closing(PaymentSystem(path, bill.get)) as shop:
        for p, day in ((first, 1), (second, 3)):
            shop.create_order(p.order_id, "A", "U1")
            ledger.charge(p.transaction, Charge("U1", day, "pack", p.cents, p.currency))
            shop.handle_callback(p.key)
        shop.create_order("O9", "A", "U3")
    with closing(PaymentSystem(path, bill.get)) as shop:
        shop.handle_callback(first.key)
        if any(shop.reconcile(bill.values())):
            raise ValueError("delivery mismatch")
        return shop.db.execute("SELECT units FROM wallets WHERE region='A' AND role='U1'").fetchone()[0]


def run():
    ledger = Ledger()
    with TemporaryDirectory() as root:
        print("gems before refund", topups(Path(root) / "shop.db", ledger))
    ledger.refund("T8", 12, 600)
    ledger.charge("T9", Charge("U2", 4, "start", 1200))
    ledger.charge("T10", Charge("U5", 5, "renew", 1200))
    first = Access("U2", 1, 4, 34, True)
    ledger.update("S2", first)
    ledger.update("S2", replace(first, version=2, renew=False))
    ledger.update("S2", first)  # 旧快照迟到
    ledger.update("S5", Access("U5", 2, 5, 35, True))
    print("S2 renew, day33, day34", ledger.access["S2"].renew,
          ledger.allowed("S2", "U2", 33), ledger.allowed("S2", "U2", 34))

    for i, micros in enumerate((10000, 20000, 30000, 20000)):
        ledger.impression(f"I{i}", "U4", 6, micros)
    for key in ("W1", "W1", "W2"):
        ledger.reward(key, "U4")
    print("rewards", len(ledger.rewards))

    active = {f"U{i}" for i in range(1, 11)}
    viewers = {"U1", "U2", "U3", "U4", "U6", "U7"}
    starters = {"U1", "U2", "U3", "U6"}
    funnel, money, ads = ledger.report(0, 30, active, viewers, starters)
    print("users", funnel)
    print("payments", money)
    print("ads", ads)
    metrics = ledger.metrics(0, 30, active, viewers, starters)
    print("metrics", *(str(value) for value in metrics.values()))


if __name__ == "__main__":
    run()
