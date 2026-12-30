"""单赛季公会双排。大厅事件串行处理，榜单复用已有 SQLite 快照实验。"""
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "3.2.1.服务端底层架构/server_recovery"))
from arena import Arena


@dataclass(frozen=True)
class Ticket:
    guild: str
    members: tuple
    seq: int
    start: int
    rating: int


@dataclass(frozen=True)
class Room:
    match: str
    sides: tuple
    region: str


class Lobby:
    """每个公会只有一支参赛队。角色键写作 区服/本地角色号。"""
    def __init__(self):
        self.guild = {}
        self.generation = {}
        self.friends = set()
        self.blocks = set()
        self.invites = {}
        self.parties = {}
        self.queue = {}
        self.rooms = {}
        self.results = {}
        self.pending = {}
        self.serial = 0
        self.chat = {}
        self.seen = set()

    def move(self, player, guild):
        old = self.guild.get(player)
        if old == guild:
            return
        if player in self.parties.get(old, ()):
            del self.parties[old]
            self.queue.pop(old, None)
        self.guild[player] = guild
        self.generation[player] = self.generation.get(player, 0) + 1

    def eligible(self, a, b):
        pair = frozenset((a, b))
        return (a != b and pair in self.friends and pair not in self.blocks
                and self.guild.get(a) and self.guild[a] == self.guild.get(b))

    def invite(self, a, b):
        if not self.eligible(a, b):
            raise ValueError("not eligible")
        self.serial += 1
        self.invites[self.serial] = (a, b, self.generation[a], self.generation[b])
        return self.serial

    def accept(self, token, actor):
        if token not in self.invites:
            raise ValueError("unknown invitation")
        a, b, ga, gb = self.invites[token]
        if actor != b:
            raise ValueError("wrong recipient")
        del self.invites[token]
        if not self.eligible(a, b) or (ga, gb) != (self.generation[a], self.generation[b]):
            raise ValueError("expired invitation")
        guild = self.guild[a]
        if guild in self.parties:
            raise ValueError("party exists")
        self.parties[guild] = (a, b)

    def send(self, sender, guild, message_id, text):
        if not guild or self.guild.get(sender) != guild:
            raise ValueError("not a member")
        key = guild, sender, message_id
        if key in self.chat:
            if self.chat[key][0] != text:
                raise ValueError("conflicting message")
            return key
        audience = {p: self.generation[p] for p, g in self.guild.items()
                    if g == guild and frozenset((sender, p)) not in self.blocks}
        self.chat[key] = text, audience
        return key

    def receive(self, key, player):
        guild, sender, _ = key
        text, audience = self.chat[key]
        if (self.guild.get(player) != guild or audience.get(player) != self.generation[player]
                or frozenset((sender, player)) in self.blocks or (key, player) in self.seen):
            return None
        self.seen.add((key, player))
        return text

    def enqueue(self, guild, now, ratings):
        a, b = self.parties[guild]
        if guild in self.queue or not self.eligible(a, b):
            raise ValueError("cannot queue")
        if any(guild == t.guild or a in t.members or b in t.members
               for room in self.rooms.values() for t in room.sides):
            raise ValueError("already playing")
        self.serial += 1
        ticket = Ticket(guild, (a, b), self.serial, now, (ratings[a] + ratings[b]) / 2)
        self.queue[guild] = ticket
        return ticket

    def cancel(self, ticket):
        if self.queue.get(ticket.guild) == ticket:
            del self.queue[ticket.guild]
            return True
        return False

    def start(self, match, a, b, now, ping):
        if not match or match in self.rooms or match in self.results or a.guild == b.guild:
            raise ValueError("invalid match")
        for t in (a, b):
            if (self.queue.get(t.guild) != t or self.parties.get(t.guild) != t.members
                    or not self.eligible(*t.members) or now < t.start):
                raise ValueError("stale ticket")
        # 两队都必须等够 20 秒，才放宽队均分差。延迟上限不放宽。
        limit = 100 if now - max(a.start, b.start) >= 20 else 50
        if abs(a.rating - b.rating) > limit:
            return None
        players = a.members + b.members
        choices = [(max(row[p] for p in players), region) for region, row in ping.items()
                   if all(type(row.get(p)) is int and 0 <= row[p] <= 80 for p in players)]
        if not choices:
            return None
        _, region = min(choices)
        room = Room(match, (a, b), region)
        self.rooms[match] = room
        del self.queue[a.guild], self.queue[b.guild]
        return room

    def finish(self, arena, match, winner, tick):
        if match in self.results:
            if self.results[match] != winner:
                raise ValueError("conflicting winner")
            return arena.admit(match, winner, 10, 1, tick)
        room = self.rooms[match]
        if winner not in (t.guild for t in room.sides):
            raise ValueError("not a participant")
        if self.pending.setdefault(match, winner) != winner:
            raise ValueError("conflicting winner")
        # Arena 的 role 在这个独立库中存公会号。伴生邮件不用于个人发奖。
        status = arena.admit(match, winner, 10, 1, tick)
        if status != "busy":
            self.results[match] = self.pending.pop(match)
            del self.rooms[match]
        return status


PLAYERS = ("A/7", "B/7", "A/8", "B/8")
RATINGS = dict(zip(PLAYERS, (1400, 1600, 1575, 1575)))
PING = {"east": dict(zip(PLAYERS, (20, 30, 25, 105))),
        "west": dict(zip(PLAYERS, (55, 60, 65, 70)))}


def setup():
    lobby = Lobby()
    for guild, (a, b) in (("G", PLAYERS[:2]), ("H", PLAYERS[2:])):
        lobby.move(a, guild)
        lobby.move(b, guild)
        lobby.friends.add(frozenset((a, b)))
        lobby.accept(lobby.invite(a, b), b)
    return lobby


def ranking(arena):
    return arena.db.execute("SELECT role,total FROM board ORDER BY total DESC, role ASC").fetchall()


def run():
    lobby = setup()
    a, b = PLAYERS[:2]
    key = lobby.send(a, "G", 1, "准备")
    first = lobby.enqueue("G", 0, RATINGS)
    second = lobby.enqueue("H", 0, RATINGS)
    print("19s", lobby.start("M1", first, second, 19, PING))
    room = lobby.start("M1", first, second, 20, PING)
    print("20s", room.region, room.sides[0].members)
    lobby.move(b, "K")
    print("late chat", lobby.receive(key, b), "old cancel", lobby.cancel(first))
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "season.db"
        with closing(Arena(path)) as arena:
            print("winner", lobby.finish(arena, "M1", "G", 21))
            # 另两场已裁决的输入，专门制造乱序和同分。
            arena.admit("M2", "G", 10, 1, 22)
            arena.admit("M3", "H", 20, 1, 23)
            arena.settle(24, 3)
            arena.deliver("M2", lose_ack=True)
            arena.deliver("M1")
            arena.deliver("M3")
            print("board", ranking(arena), "pending", arena.observe(25)[0])
        with closing(Arena(path)) as arena:
            arena.consume(3)
            print("reopen", ranking(arena), "pending", arena.observe(26)[0])


if __name__ == "__main__":
    run()
