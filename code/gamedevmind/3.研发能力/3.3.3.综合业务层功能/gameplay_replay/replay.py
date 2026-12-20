"""从进场到任务领取的固定输入回放。"""
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from world import Plugin, Chunks, Camera
from combat import choose, resolve, Effect, first_hit
from reward import init, claim


def replay(path):
    plugin = Plugin()
    old = plugin.start()
    plugin.stop()
    current = plugin.start()
    stale = plugin.complete(old, True)
    plugin.complete(current, False)
    fallback = plugin.state
    released = []
    chunks = Chunks(released.append)
    a, b, back = [chunks.move(q, 0) for q in (0, -1, 0)]
    chunks.complete(*back, "A2")
    chunks.complete(*b, "B")
    chunks.complete(*a, "A1")
    loaded = list(chunks.live.values())

    camera = Camera()
    distances = [round(camera.step(hit, 0.05), 2) for hit in (2, None, 2, None, None, None)]
    unit = None
    pursuit = []
    for costs in ({"A": 4, "B": 5}, {"A": 5, "B": 4}, {"A": None, "B": 4}):
        unit = choose(unit, costs)
        pursuit.append(unit)

    interrupted = resolve(["cast", "move", "hit"], 6)
    action = resolve(["cast"], interrupted[1])
    effect = Effect()
    first = effect.play()
    effect.sample(first, 3)
    second = effect.play()
    effect.sample(first, 4)
    effect.sample(second, 6)
    effect.cancel()
    hit = None
    if loaded and unit and action[0] == "cast":
        hit = first_hit((0, 0), (10, 0), {unit: ((5, 0), 1)})

    with closing(sqlite3.connect(path)) as db:
        init(db)
        with db:
            db.execute("INSERT INTO heroes VALUES ('R',0)")
            db.execute("INSERT INTO quests VALUES ('Q1','R','gem',?)", (int(hit is not None),))
        initial = claim(db, "R", "Q1")
        with db:
            db.execute("UPDATE heroes SET free=1")
    with closing(sqlite3.connect(path)) as db:
        retry = claim(db, "R", "Q1")
        total = db.execute("SELECT count(*) FROM grants").fetchone()[0]
    chunks.close()
    plugin.stop()
    return {
        "adapter": (stale, fallback, plugin.state),
        "chunks": (loaded, released),
        "camera": distances,
        "target": pursuit,
        "action": (interrupted, action),
        "effects": (effect.starts, effect.stops, effect.active),
        "sweep": hit,
        "reward": (initial, retry, total),
    }


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        for stage, result in replay(Path(folder) / "battle.db").items():
            print(stage, result)
