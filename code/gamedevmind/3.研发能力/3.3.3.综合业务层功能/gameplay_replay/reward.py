"""单库任务奖励。每份奖励占一个背包槽或一封邮件，按任务实例查原去向。"""


def init(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS heroes(
            role TEXT PRIMARY KEY, free INTEGER NOT NULL CHECK(free >= 0));
        CREATE TABLE IF NOT EXISTS quests(
            instance TEXT PRIMARY KEY, role TEXT NOT NULL, item TEXT NOT NULL,
            completed INTEGER NOT NULL CHECK(completed IN (0,1)));
        CREATE TABLE IF NOT EXISTS grants(
            instance TEXT PRIMARY KEY, role TEXT NOT NULL, item TEXT NOT NULL,
            route TEXT NOT NULL CHECK(route IN ('bag','mail')));
    """)


def claim(db, role, instance):
    """grants 是物品归属表，同时用作回执。调用前须提交建档事务。"""
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("""SELECT q.item,h.free FROM quests q JOIN heroes h ON h.role=q.role
                            WHERE q.instance=? AND q.role=? AND q.completed=1""",
                         (instance, role)).fetchone()
        if row is None:
            raise ValueError("quest not claimable")
        item, free = row
        old = db.execute("SELECT role,item,route FROM grants WHERE instance=?", (instance,)).fetchone()
        if old:
            if old[:2] != (role, item):
                raise ValueError("grant mismatch")
            return old[2]
        route = "bag" if free else "mail"
        if free:
            db.execute("UPDATE heroes SET free=free-1 WHERE role=?", (role,))
        db.execute("INSERT INTO grants VALUES (?,?,?,?)", (instance, role, item, route))
        return route
