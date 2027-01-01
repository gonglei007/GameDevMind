"""背包降容演练。SQLite 实际执行迁移，界面、版本、设备和帧时均为构造输入。"""
from contextlib import closing
from dataclasses import dataclass
from itertools import product
from math import isfinite
import sqlite3


# 三位依次为覆盖安装、窄屏、后台恢复。测试帐号在所有路径都有 81 件物品。
MATRIX = tuple("".join(bits) for bits in product("01", repeat=3))
PAIRWISE = ("000", "011", "101", "110")
SMOOTH = (14,) * 100
SPIKE = SMOOTH[:-1] + (64,)


def fixture(db, count):
    if type(count) is not int or not 0 <= count <= 100:
        raise ValueError("invalid prior inventory")
    with db:
        db.execute("CREATE TABLE bag(id INTEGER PRIMARY KEY, qty INTEGER NOT NULL)")
        db.execute("CREATE TABLE pending(id INTEGER PRIMARY KEY, qty INTEGER NOT NULL)")
        db.execute("INSERT INTO bag VALUES(1, ?)", (count,))


def migrate(db, interrupt=False):
    """单角色、单物品。把超出部分和背包余额一起提交，已迁移再次执行无变化。"""
    with db:
        db.execute("BEGIN IMMEDIATE")
        qty, = db.execute("SELECT qty FROM bag WHERE id=1").fetchone()
        if qty > 80:
            db.execute("UPDATE bag SET qty=80 WHERE id=1")
            if interrupt:
                raise RuntimeError("interrupted before pending")
            db.execute("INSERT INTO pending VALUES(1, ?)", (qty - 80,))


def ledger(db):
    return db.execute("""SELECT bag.qty, COALESCE(pending.qty, 0)
                         FROM bag LEFT JOIN pending USING(id) WHERE bag.id=1""").fetchone()


def display(balance, path, stale_cache):
    # 构造旧界面缺陷。仅升级后恢复的窄屏分支仍显示缓存中的待领数 0。
    bag, pending = balance
    if stale_cache and path == "111":
        pending = 0
    return bag, pending


@dataclass(frozen=True)
class Trace:
    build: str
    path: str
    balance: tuple
    visible: tuple
    frames: tuple


def replay(build, stale_cache=False, spike=False):
    rows = []
    for path in MATRIX:
        with closing(sqlite3.connect(":memory:")) as db:
            fixture(db, 81)
            migrate(db)
            migrate(db)  # 再次登录
            balance = ledger(db)
            visible = display(balance, path, stale_cache)
            frames = SPIKE if spike and path == "111" else SMOOTH
            rows.append(Trace(build, path, balance, visible, frames))
    return rows


def metrics(frames):
    """固定 100 帧窗口，用最近秩定义 P99。"""
    if len(frames) != 100 or any(type(x) not in (int, float) or not isfinite(x) or x <= 0
                                 for x in frames):
        raise ValueError("invalid frame window")
    return sum(frames) / len(frames), sorted(frames)[98], max(frames)


def check(row):
    # 预期由 81 件的业务样例独立给定，不调用迁移函数推算。
    errors = []
    if row.balance != (80, 1):
        errors.append("ledger")
    if row.visible != row.balance:
        errors.append("display")
    try:
        _, p99, longest = metrics(row.frames)
    except ValueError:
        errors.append("window")
    else:
        if p99 > 1000 / 60 or longest > 50:
            errors.append("frame")
    return errors


def assess(build, rows, blockers):
    """对照预先约定的范围，返回阻断原因。空列表只表示可送审。"""
    if not isinstance(build, str) or not build.strip():
        raise ValueError("build required")
    issues = []
    seen = set()
    for row in rows:
        if row.build != build:
            issues.append("wrong-build:" + row.path)
            continue
        if row.path not in MATRIX or row.path in seen:
            issues.append("unexpected:" + row.path)
            continue
        seen.add(row.path)
        issues.extend(error + ":" + row.path for error in check(row))
    issues.extend("missing:" + key for key in MATRIX if key not in seen)
    if not isinstance(blockers, list) or blockers:
        issues.append("blockers")
    return issues


def run():
    before = replay("rc1", stale_cache=True)
    subset = [r for r in before if r.path in PAIRWISE]
    print("pairwise", sum(not check(r) for r in subset), "/", len(subset))
    print("rc1", assess("rc1", before, ["UI-17"]))
    print("rc2", assess("rc2", replay("rc2", spike=True), []), metrics(SPIKE))
    print("rc3", assess("rc3", replay("rc3"), []) or "ready-for-review")


if __name__ == "__main__":
    run()
