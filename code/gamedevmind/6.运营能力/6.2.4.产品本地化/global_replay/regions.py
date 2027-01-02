"""虚构的两地发行演练。商店报价和服务端查单均为输入样本。"""
import argparse
from contextlib import closing
from dataclasses import asdict, dataclass, replace
from datetime import UTC, date, datetime, time, timedelta
import json
from pathlib import Path
import sqlite3
from string import Formatter
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo


ZONES = {"EU": "Europe/Berlin", "JP": "Asia/Tokyo"}
DAY = date(2026, 10, 25)
TEXT = {"de": "{count} Münzen", "ja": "コイン{count}枚", "en": "{count} coins"}


@dataclass(frozen=True)
class Release:
    market: str
    channel: str
    build: str
    package: str
    recipient: str
    sku: str
    currency: str
    minor: int
    sales: bool = True


DE = Release("DE", "store-a", "42", "de-3", "desk-eu", "pass.de", "EUR", 499)
JP = Release("JP", "store-b", "42", "ja-2", "desk-jp", "pass.jp", "JPY", 800)


def quote(release, approved, store, locale, catalog=TEXT):
    """核对示例审批快照。界面语言只能改变展示文案。"""
    if release.sales is not True or release != approved or release.market != store:
        raise ValueError("offer unavailable")
    if locale not in catalog:
        raise ValueError("missing offer translation")
    template = catalog[locale]
    fields = [(key, spec, conv) for _, key, spec, conv in Formatter().parse(template)
              if key is not None]
    if fields != [("count", "", None)]:
        raise ValueError("invalid quantity")
    return dict(text=template.format(count=100), sku=release.sku,
                currency=release.currency, minor=release.minor)


def bounds(home, day):
    zone = ZoneInfo(ZONES[home])
    return tuple(datetime.combine(d, time.min, zone).astimezone(UTC)
                 for d in (day, day + timedelta(days=1)))


def calendar(home, day):
    start, end = bounds(home, day)
    return dict(start=start.isoformat(), end=end.isoformat(), hours=(end - start) // timedelta(hours=1))


def connect(path):
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS claims(
          role TEXT, event TEXT, day TEXT, home TEXT,
          PRIMARY KEY(role, event, day)
        );
        CREATE TABLE IF NOT EXISTS orders(
          id TEXT PRIMARY KEY, role TEXT, home TEXT, channel TEXT, market TEXT,
          sku TEXT, currency TEXT, minor INTEGER, txn TEXT, UNIQUE(channel, txn)
        );
        CREATE TABLE IF NOT EXISTS grants(
          order_id TEXT PRIMARY KEY, role TEXT, home TEXT, units INTEGER
        );
    """)
    return db


def claim(db, role, home, when):
    """角色和归属区由服务端名册提供，样例只有一个首胜日。"""
    if when.utcoffset() is None:
        raise ValueError("need an instant")
    start, end = bounds(home, DAY)
    if not start <= when.astimezone(UTC) < end:
        return "closed"
    with db:
        inserted = db.execute("INSERT INTO claims VALUES (?, 'win42', ?, ?) ON CONFLICT DO NOTHING",
                              (role, DAY.isoformat(), home))
        return "claimed" if inserted.rowcount else "repeat"


def place(db, order, role, home, release, approved, store, locale):
    if home not in ZONES or not order or not role:
        raise ValueError("unknown order owner")
    item = quote(release, approved, store, locale)
    with db:
        db.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)",
                   (order, role, home, release.channel, store, item["sku"], item["currency"], item["minor"]))
    return item


@dataclass(frozen=True)
class Receipt:
    order: str
    txn: str
    channel: str
    market: str
    sku: str
    currency: str
    minor: int
    state: str


def settle(db, receipt):
    """输入假定为服务端查单结果，不能直接接收客户端上报。"""
    with db:
        row = db.execute("SELECT channel,market,sku,currency,minor,txn FROM orders WHERE id=?",
                         (receipt.order,)).fetchone()
        expected = (receipt.channel, receipt.market, receipt.sku, receipt.currency, receipt.minor)
        if not row or row[:5] != expected or type(receipt.minor) is not int or not receipt.txn.strip():
            raise ValueError("order mismatch")
        if receipt.state not in ("pending", "paid"):
            raise ValueError("review state")
        if row[5] is not None:
            if row[5] != receipt.txn:
                raise ValueError("review second transaction")
            return "repeat"
        if receipt.state == "pending":
            return "wait"
        changed = db.execute("UPDATE orders SET txn=? WHERE id=? AND txn IS NULL",
                             (receipt.txn, receipt.order))
        if not changed.rowcount:
            raise ValueError("recheck order")
        db.execute("INSERT INTO grants SELECT id,role,home,100 FROM orders WHERE id=?", (receipt.order,))
        return "granted"


def probe_day(day):
    """从前一天 14:00 UTC 到次日 00:00 UTC，每半小时对照两地日历。"""
    midnight = datetime.combine(day, time.min, UTC)
    result = {}
    for home, key in ZONES.items():
        start, end = bounds(home, day)
        zone = ZoneInfo(key)
        samples = []
        for tick in range(-20, 49):
            t = midnight + timedelta(minutes=30 * tick)
            local = t.astimezone(zone)
            samples.append(f"{local.isoformat(timespec='minutes')} {int(start <= t < end)}")
        result[home] = samples
    return result


def order_snapshot(db, outcome):
    orders = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    grants, units = db.execute("SELECT COUNT(*), coalesce(sum(units),0) FROM grants").fetchone()
    return [outcome, orders, grants, units]


def replay():
    instants = [datetime(2026, 10, 25, hour, 30, tzinfo=UTC) for hour in (0, 1)]
    receipt = Receipt("o1", "tx1", "store-a", "DE", "pass.de", "EUR", 499, "paid")
    report = dict(releases=[asdict(DE), asdict(JP)], receipt=asdict(receipt),
                  windows={home: calendar(home, DAY) for home in ZONES},
                  berlin_spring=calendar("EU", date(2026, 3, 29)))
    report["samples"] = {d.isoformat(): probe_day(d) for d in (DAY, date(2026, 3, 29))}
    report["quotes"] = {r.market: {lang: quote(r, r, r.market, lang) for lang in TEXT}
                        for r in (DE, JP)}
    steps = report["steps"] = []
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "ledger.db"
        with closing(connect(path)) as db:
            report["de_in_japanese"] = place(db, "o1", "r1", "EU", DE, DE, "DE", "ja")
            report["first"] = claim(db, "r1", "EU", instants[0])
            report["pending"] = settle(db, replace(receipt, state="pending"))
            steps.append(order_snapshot(db, report["pending"]))
        with closing(connect(path)) as db:
            report["berlin_local"] = [t.astimezone(ZoneInfo(ZONES["EU"])).isoformat() for t in instants]
            report["second"] = claim(db, "r1", "EU", instants[1])
            paused = replace(DE, sales=False)
            try:
                place(db, "o2", "r1", "EU", paused, DE, "DE", "de")
            except ValueError as exc:
                report["new_order"] = str(exc)
            steps.append(order_snapshot(db, report["new_order"]))
            report["jp"] = quote(JP, JP, "JP", "ja")
            report["paid"] = settle(db, receipt)
            steps.append(order_snapshot(db, report["paid"]))
            report["retry"] = settle(db, receipt)
            steps.append(order_snapshot(db, report["retry"]))
            report["grants"] = [list(r) for r in db.execute("SELECT * FROM grants ORDER BY order_id")]
            try:
                settle(db, replace(receipt, txn="tx2"))
            except ValueError as exc:
                steps.append(order_snapshot(db, str(exc)))
            report["claims"] = db.execute("SELECT COUNT(*) FROM claims").fetchone()[0]
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    parser.add_argument("--check", type=Path, help="核对已提交的交互实验回放")
    args = parser.parse_args()
    data = json.dumps(replay(), ensure_ascii=False, indent=2)
    if args.check and args.check.read_text(encoding="utf-8") != data + "\n":
        parser.error("regional replay differs from " + str(args.check))
    if args.out:
        with args.out.open("x", encoding="utf-8") as f:
            f.write(data + "\n")
    print(data)
