"""单房间固定步演练。只预测本地状态，确认回执才进入表现记录。"""
from dataclasses import dataclass, replace
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gameplay_replay"))
from combat import Effect, choose, contact, resolve


@dataclass(frozen=True)
class Input:
    seq: int
    buttons: tuple = ()


@dataclass(frozen=True)
class State:
    tick: int = 99
    ack: int = 6
    x: int = 0
    mana: int = 6
    phase: str = "ready"
    until: int = 0
    aim: str = None
    locked: str = None
    cast: int = 0
    hp: tuple = (10, 10)  # A、B 的剩余生命
    hits: tuple = ()       # 本局累计结果，供重复快照演示


def sweep(x, start, end):
    # 目标匀速移动。切到随圆心平移的坐标系，点弹体本步向右走 10。
    return contact((x - start, 0), (x + 10 - end, 0), (0, 0), 1)


def advance(s, command, *, hurt=False, costs=None):
    if command.seq != s.ack + 1 or set(command.buttons) - {"cast", "move"}:
        raise ValueError("需要连续的合法输入")
    tick = s.tick + 1
    if costs is None:
        costs = {"A": 4, "B": 3} if tick < 105 else {"A": 1, "B": 5}
    aim = choose(s.aim, costs)
    s = replace(s, tick=tick, ack=command.seq, aim=aim)
    if s.phase == "recovery":
        if tick < s.until:
            return s
        s = replace(s, phase="ready", until=0)
    # 同步裁决先于扣费。此例受击只打断出手前的动作，没有额外硬直。
    if hurt:
        return replace(s, phase="ready", locked=None, cast=0, until=0)
    if s.phase == "windup":
        if costs.get(s.locked) is None:
            return replace(s, phase="ready", locked=None, cast=0, until=0)
        if tick < s.until:
            return s
        target = s.locked
        # 构造的当步轨迹，每次出手独立取样。只检查锁定目标。
        fraction = sweep(s.x, *{"A": (14, 14), "B": (7, 5)}[target])
        if fraction is not None:
            hp = list(s.hp)
            i = ("A", "B").index(target)
            hp[i] = max(0, hp[i] - 4)
            s = replace(s, hp=tuple(hp), hits=s.hits + ((s.cast, target, fraction),))
        return replace(s, phase="recovery", until=tick + 2, mana=s.mana - 3,
                       locked=None, cast=0)
    buttons = [b for b in command.buttons if b != "cast" or aim is not None]
    # 复用原有单步仲裁的动作和位移。多步版本将费用推迟到出手。
    action, _, dx = resolve(buttons, s.mana)
    if action == "cast":
        return replace(s, phase="windup", until=tick + 2, locked=aim, cast=command.seq)
    return replace(s, x=s.x + dx)


class Server:
    def __init__(self):
        self.state = State()
        self.accepted = {}

    def submit(self, command, **world):
        old = self.accepted.get(command.seq)
        if old is not None:
            if old != command:
                raise ValueError("同序号内容冲突")
            return self.state
        self.state = advance(self.state, command, **world)
        self.accepted[command.seq] = command
        return self.state


class Client:
    def __init__(self):
        self.confirmed = self.predicted = State()
        self.pending = []
        self.shown = []

    def send(self, command):
        self.predicted = advance(self.predicted, command)
        self.pending.append(command)

    def receive(self, snapshot):
        if snapshot.tick <= self.confirmed.tick:
            return
        if not self.confirmed.ack <= snapshot.ack <= self.predicted.ack:
            raise ValueError("无效确认范围")
        pending = [cmd for cmd in self.pending if cmd.seq > snapshot.ack]
        rebuilt = snapshot
        for command in pending:
            rebuilt = advance(rebuilt, command)
        self.confirmed, self.predicted, self.pending = snapshot, rebuilt, pending
        for cast, target, _ in snapshot.hits:
            if (cast, target) not in self.shown:
                self.shown.append((cast, target))


def run():
    server, client = Server(), Client()
    effect = Effect()
    old = effect.play()
    effect.sample(old, 3)
    for cmd in (Input(7, ("cast",)), Input(8), Input(9)):
        client.send(cmd)
        snap = server.submit(cmd, hurt=cmd.seq == 9)
    move = Input(10, ("move",))
    client.send(move)
    print("predicted", client.predicted.x, client.predicted.mana, client.predicted.hp)
    client.receive(snap)
    effect.cancel()
    print("corrected", client.predicted.x, client.predicted.mana, client.predicted.hp)
    client.receive(server.submit(move))
    current = effect.play()
    effect.sample(old, 6)
    effect.sample(current, 3)
    for cmd in (Input(11, ("cast",)), Input(12), Input(13)):
        client.send(cmd)
        state = server.submit(cmd)
        client.receive(state)
        print(state.tick, state.phase, state.aim, state.locked, state.mana)
    effect.sample(current, 6)
    effect.sample(current, 6)
    effect.cancel()
    client.receive(server.submit(cmd))
    client.receive(snap)
    print("hit", state.hits, "hp", state.hp)
    print("confirmed", len(client.shown), "effect", effect.starts, effect.stops)
    return server.state, client


if __name__ == "__main__":
    run()
