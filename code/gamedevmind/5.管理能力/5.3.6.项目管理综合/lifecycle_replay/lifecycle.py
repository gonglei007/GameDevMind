"""双人修桥的评审演练。只操作虚构输入与临时文件。"""
import argparse
from dataclasses import dataclass, field
import json
from pathlib import Path
from tempfile import TemporaryDirectory


def prototype(pairs):
    """每对只记一次。R 换位再开，F 仅通关，X 未通关。"""
    if len(pairs) != 8 or any(p not in {"R", "F", "X"} for p in pairs):
        raise ValueError("need eight complete observations")
    return dict(pairs=len(pairs), cleared=len(pairs) - pairs.count("X"),
                replayed=pairs.count("R"), slice_trial=pairs.count("R") >= 4)


def scope(budget, shared, per_level, target):
    if any(type(n) is not int or n < 0 for n in (budget, shared, per_level, target)) or not per_level:
        raise ValueError("invalid effort")
    count = min(target, max(0, budget - shared) // per_level)
    return dict(requested_days=shared + target * per_level, levels=count,
                days_left=budget - shared - count * per_level if count else budget)


def launch(build, region, results, isolated):
    """一份冻结的测试矩阵。键中保留构建与区服，乙区有旧档。"""
    if not build or region not in ("A", "B"):
        raise ValueError("unknown scope")
    required = ["play", "resume", "settle", "fallback"]
    if region == "B":
        required.append("upgrade")
    blocked = [k for k in required if results.get((build, region, k)) is not True]
    if isolated is not True:
        blocked.append("isolation")
    return blocked


def forecast(stock, accepted, promised):
    weeks = []
    for week, incoming in enumerate(accepted, 1):
        if any(type(n) is not int or n < 0 for n in (stock, incoming, promised)):
            raise ValueError("invalid supply")
        available = stock + incoming
        shipped = min(available, promised)
        stock = available - shipped
        weeks.append(dict(week=week, shipped=shipped, stock=stock, short=promised - shipped))
    return weeks


def round_trip(preserve):
    """新版写入承重，旧版移动桥板并保存，新版复读。"""
    new_save = dict(position=2, load_limit=8)
    old_save = json.loads(json.dumps(new_save))
    if not preserve:
        old_save = {"position": old_save["position"]}
    old_save["position"] += 1
    restored = json.loads(json.dumps(old_save))
    return restored == {"position": 3, "load_limit": 8}


@dataclass
class Sunset:
    """单渠道。受理清单和处置凭据分开，调用顺序代表事件顺序。"""
    sales: bool = True
    online: bool = True
    owner: str = ""
    conflicts: set = field(default_factory=set)
    orders: dict = field(default_factory=dict)

    def accept(self, order):
        if not isinstance(order, str) or not order.strip():
            raise ValueError("missing order")
        if order in self.orders:
            return "known"
        if not self.sales:
            return "rejected"
        self.orders[order] = None
        return "accepted"

    def stop_sales(self, *, notice, renewal_checked):
        if notice is not True or renewal_checked is not True:
            raise ValueError("review notice and renewal first")
        self.sales = False

    def offline(self, *, support, owner):
        if self.sales or support is not True or not owner.strip():
            raise ValueError("need external support and handover")
        self.owner = owner
        self.online = False

    def record(self, order, receipt):
        if order not in self.orders or not isinstance(receipt, str) or not receipt.strip():
            self.conflicts.add(order)
            raise ValueError("check order and receipt")
        previous = self.orders[order]
        if previous == receipt:
            return "duplicate"
        if previous or receipt in self.orders.values():
            self.conflicts.add(order)
            raise ValueError("review conflicting receipt")
        self.orders[order] = receipt
        return "recorded"

    def review(self, archive, *, complete, support, disputes):
        if self.conflicts or self.sales or self.online or complete is not True or support is not True or disputes != []:
            return "hold"
        if None in self.orders.values():
            return "pending"
        restored = json.loads(archive.read_text(encoding="utf-8"))
        return "review" if restored == self.orders else "mismatch"


def replay():
    rounds = [prototype(p) for p in ("RRRFFFXX", "RRRRRFFX")]
    matrix = {("B2", r, k): True for r in ("A", "B")
              for k in ("play", "resume", "settle", "fallback")}
    matrix["B1", "B", "upgrade"] = True
    blocks = {r: launch("B2", r, matrix, True) for r in ("A", "B")}
    sunset = Sunset()
    sunset.accept("O1")
    sunset.accept("O2")
    sunset.record("O1", "V1")
    sunset.stop_sales(notice=True, renewal_checked=True)
    rejected = sunset.accept("O3")
    sunset.offline(support=True, owner="support-team")
    with TemporaryDirectory() as tmp:
        archive = Path(tmp) / "orders.json"

        def snapshot():
            archive.write_text(json.dumps(sunset.orders), encoding="utf-8")

        def verify():
            return sunset.review(archive, complete=True, support=True, disputes=[])

        snapshot()
        checks = [verify()]
        sunset.record("O2", "V2")
        retry = sunset.record("O2", "V2")
        checks.append(verify())
        snapshot()
        checks.append(verify())
    return dict(trials=rounds, scope=scope(16, 6, 4, 3), blocked=blocks,
                weeks=forecast(3, [1] * 4, 2), compatible=[round_trip(False), round_trip(True)],
                sunset=dict(new_order=rejected, retry=retry, checks=checks))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    text = json.dumps(replay(), ensure_ascii=False, indent=2)
    if args.out:
        with args.out.open("x", encoding="utf-8") as f:
            f.write(text + "\n")
    print(text)
