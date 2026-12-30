"""一个角色、一个背包格和一个武器位。所有写操作独占本次事务。"""
import sqlite3
from bisect import bisect_right

THRESHOLDS = (0, 100, 250, 450)
COST = 60


def init(db):
    db.executescript("""
        CREATE TABLE hero(role TEXT PRIMARY KEY, xp INTEGER NOT NULL,
                          gold INTEGER NOT NULL CHECK(gold >= 0));
        CREATE TABLE quest(id TEXT PRIMARY KEY, owner TEXT NOT NULL, version TEXT NOT NULL,
                           xp INTEGER NOT NULL, gold INTEGER NOT NULL, done INTEGER NOT NULL);
        CREATE TABLE ledger(id TEXT, action TEXT, xp INTEGER NOT NULL, gold INTEGER NOT NULL,
                            receipt TEXT NOT NULL, PRIMARY KEY(id, action));
        CREATE TABLE sword(id TEXT PRIMARY KEY, place TEXT NOT NULL
                           CHECK(place IN ('mail','bag','hand')),
                           rank INTEGER NOT NULL CHECK(rank IN (0,1)));
        CREATE UNIQUE INDEX slot ON sword(place) WHERE place != 'mail';
        INSERT INTO hero VALUES('R',90,20);
        INSERT INTO quest VALUES('Q2','R','v1',170,50,1);
        INSERT INTO sword VALUES('starter','bag',0);
    """)


def apply(db, role, quest, action):
    """每个任务固定一把剑。只能领取、穿戴和升到一阶各一次。"""
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("""SELECT q.xp,q.gold,h.gold FROM quest q JOIN hero h ON h.role=q.owner
                            WHERE q.id=? AND q.owner=? AND q.done=1""", (quest, role)).fetchone()
        if not row:
            raise ValueError("invalid quest")
        xp, gold, cash = row
        old = db.execute("SELECT receipt FROM ledger WHERE id=? AND action=?",
                         (quest, action)).fetchone()
        if old:
            return old[0]
        full = db.execute("SELECT 1 FROM sword WHERE place='bag'").fetchone()
        dx = dg = 0
        if action == "grant":
            receipt = "mail" if full else "bag"
            db.execute("INSERT INTO sword VALUES(?,?,0)", (quest, receipt))
            dx, dg = xp, gold
        elif action in ("collect", "equip"):
            src, receipt = ("mail", "bag") if action == "collect" else ("bag", "hand")
            if receipt == "bag" and full:
                raise ValueError("bag full")
            if db.execute("SELECT 1 FROM sword WHERE place=?", (receipt,)).fetchone():
                raise ValueError("slot occupied")
            if not db.execute("UPDATE sword SET place=? WHERE id=? AND place=?",
                              (receipt, quest, src)).rowcount:
                raise ValueError("wrong location")
        elif action == "upgrade1":
            if cash < COST:
                raise ValueError("insufficient gold")
            if not db.execute("""UPDATE sword SET rank=1
                                 WHERE id=? AND place='hand' AND rank=0""", (quest,)).rowcount:
                raise ValueError("need equipped base sword")
            dg, receipt = -COST, "rank1"
        else:
            raise ValueError("unknown action")
        db.execute("UPDATE hero SET xp=xp+?, gold=gold+? WHERE role=?", (dx, dg, role))
        db.execute("INSERT INTO ledger VALUES(?,?,?,?,?)", (quest, action, dx, dg, receipt))
        return receipt


def stats(db):
    xp, gold = db.execute("SELECT xp,gold FROM hero").fetchone()
    level = bisect_right(THRESHOLDS, xp)
    hand = db.execute("SELECT rank FROM sword WHERE place='hand'").fetchone()
    attack = 10 + 2 * (level - 1) + (4 + 3 * hand[0] if hand else 0)
    return xp, level, gold, attack


def clear_starter(db):
    # 夹具模拟丢弃初始武器，无出售收益。
    with db:
        db.execute("DELETE FROM sword WHERE id='starter' AND place='bag'")


def cohort(wallets, reward):
    """每人已穿戴一把未强化的剑，能支付就强化一次。只算一个周期。"""
    balances = [cash + reward for cash in wallets]
    upgrades = sum(cash >= COST for cash in balances)
    return upgrades, len(wallets) * reward - upgrades * COST


def run():
    db = sqlite3.connect(":memory:")
    try:
        init(db)
        print("start", stats(db))
        for action in ("grant", "grant", "collect", "equip", "upgrade1", "upgrade1"):
            receipt = apply(db, "R", "Q2", action)
            print(action, receipt, stats(db))
            if action == "grant":
                clear_starter(db)
        print("flows", db.execute("SELECT sum(xp),sum(gold) FROM ledger").fetchone())
    finally:
        db.close()
    for wallets in ([0, 20, 80, 100], [20, 20, 20, 140], [20, 0, 80, 100]):
        print("cohort", wallets, cohort(wallets, 50), cohort(wallets, 80))


if __name__ == "__main__":
    run()
