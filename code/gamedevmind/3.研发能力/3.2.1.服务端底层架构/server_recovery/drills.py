"""运行五个演练。逻辑步用于固定负载，数据库与本机 TCP 均实际执行。"""
from contextlib import closing
from math import ceil
from pathlib import Path
from tempfile import TemporaryDirectory

from arena import Arena
from loopback import request


def room_run(path, rooms, slow=False):
    """八步固定输入，每房间每步结束一场。满载时上游保留被拒结果。"""
    accepted, rejected = set(), []
    peak = 0
    with closing(Arena(path)) as arena:
        for tick in range(8):
            for room in range(rooms):
                key = f"{room}-{tick}"
                state = arena.admit(key, f"R{room}", 1, 10, tick)
                if state == "busy":
                    rejected.append(key)
                else:
                    accepted.add(key)
            peak = max(peak, arena.backlog())
            arena.settle(tick, 1 if slow and 2 <= tick < 6 else 3)
        remaining = arena.backlog()
    # 关闭原服务连接，在同一文件重新打开。只恢复已持久受理的任务。
    with closing(Arena(path)) as restarted:
        restarted.settle(8, 6)
        done = restarted.db.execute("SELECT match,done-queued FROM jobs WHERE done IS NOT NULL").fetchall()
        mail = {m for m, in restarted.db.execute("SELECT match FROM mail")}
        if {m for m, _ in done} != accepted or mail != accepted:
            raise RuntimeError("受理、完成、邮件集合不一致")
        waits = sorted(wait for _, wait in done)
        return dict(accepted=len(accepted), busy=len(rejected), peak=peak,
                    p99=waits[ceil(.99 * len(waits)) - 1], before_reopen=remaining,
                    pending=restarted.backlog())


def steps_to_clear(pending, arrivals, consumed):
    if pending == 0:
        return 0
    if consumed <= arrivals:
        return None
    return ceil(pending / (consumed - arrivals))


class Alarm:
    """示例规则：积压达到 4 或最老等待达到 2 步时告警。恢复需连续两次空队列且分数相符。"""

    def __init__(self):
        self.active = False
        self.healthy = 0

    def sample(self, pending, oldest, consistent):
        if pending >= 4 or oldest >= 2 or (pending == 0 and not consistent):
            self.active = True
        self.healthy = self.healthy + 1 if pending == 0 and consistent else 0
        if self.healthy >= 2:
            self.active = False
        return self.active


def drain_run(arena):
    alarm = Alarm()
    history = []
    for tick in range(8):
        # 每步新增两场，前四步只能消费一条，恢复后最多消费四条。
        for role in ("red", "blue"):
            arena.admit(f"{role}-{tick}", role, 1, 5, tick)
        arena.settle(tick, 2)
        processed = arena.consume(1 if tick < 4 else 4)
        snapshot = arena.observe(tick)
        history.append((tick, processed, *snapshot, alarm.sample(*snapshot)))
    return history


def journey(path):
    with closing(Arena(path)) as arena:
        for i in (1, 2):
            arena.admit(f"M{i}", "R1", i * 10, 10, i)
        arena.settle(2, 2)
        arena.deliver("M2", lose_ack=True)
        arena.deliver("M1")
        lag = arena.observe(3)
        arena.consume(2)
        shown = arena.db.execute("SELECT revision,total FROM board WHERE role='R1'").fetchone()
        before = request(arena, "R1", "M1", "before_commit")[0], arena.balance("R1")
        after = request(arena, "R1", "M1", "after_commit")[0], arena.balance("R1")
        replay = request(arena, "R1", "M1")[0], arena.balance("R1")
        return lag, shown, before, after, replay


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for rooms, slow in ((2, False), (3, False), (5, False), (3, True)):
            print("rooms", rooms, "slow", slow, room_run(root / f"{rooms}-{slow}.db", rooms, slow))
        print("pending/age/equal, board, before, after, retry", journey(root / "session.db"))
        with closing(Arena(root / "queue.db")) as arena:
            print("tick processed pending oldest consistent alarm")
            for sample in drain_run(arena):
                print(*sample)
