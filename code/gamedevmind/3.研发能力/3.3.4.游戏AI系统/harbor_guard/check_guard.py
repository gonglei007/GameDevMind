"""Replay the Unity log against a last-observation window and a reverse distance field."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = ("encounters.json", "capture.py", "HarborGuard.cs", "results.csv")
HEADER = "run,tick,key,player,box,seen,known,mode,action,x,y,aim".split(",")


def hashes():
    return {n: hashlib.sha256((ROOT / n).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for n in FILES}


def neighbors(p):
    x, y = p
    return [(x+1, y), (x, y-1), (x, y+1), (x-1, y)]


def route(start, lane, box):
    free = {(x, y) for x in range(1, 6) for y in range(1, 4)}
    if box:
        free.remove((4, 2))
    distances = {(5, lane): 0}
    for depth in range(len(free)):
        frontier = {p for p in free - distances.keys()
                    if any(distances.get(q) == depth for q in neighbors(p))}
        if not frontier:
            break
        distances.update(dict.fromkeys(frontier, depth+1))
    return next((p for p in neighbors(start) if distances.get(p) == distances[start]-1), start)


def expected(run):
    pos, player, box, seen = (2, 2), 2, False, True
    recent = []
    due = None
    if run["delay"] not in (1, 2) or not run["keys"]:
        raise ValueError("bad scenario")
    for tick, key in enumerate(run["keys"], 1):
        if key not in "UDHB.":
            raise ValueError("bad input")
        player = max(1, min(3, player + (key == "D") - (key == "U")))
        seen ^= key == "H"
        box ^= key == "B" and pos != (4, 2)
        recent.append(player if seen else 0)
        memory = next((x for x in reversed(recent[-3:]) if x), 0)
        mode = "track" if seen else "search" if memory else "idle"
        valid = seen and pos in ((4, player), (5, player))
        if due is not None:
            action = "cancel" if not valid else "hit" if tick == due else "hold"
            if action != "hold":
                due = None
        elif valid:
            action, due = "aim", tick+run["delay"]
        else:
            dest = route(pos, memory, box) if memory else pos
            action = "move" if dest != pos else "wait"
            pos = dest
        yield list(map(str, [run["id"], tick, key, player, int(box), int(seen), memory, mode,
                             action, *pos, due-tick if due else 0]))
        if action == "hit":
            return


def verify(runs, rows):
    data = [row for run in runs for row in expected(run)]
    if not runs or len({r["id"] for r in runs}) != len(runs):
        raise ValueError("missing or duplicate scenario")
    if len(rows) != len(data):
        raise ValueError("unexpected tick count")
    for actual, reference in zip(rows, data):
        if actual != reference:
            raise ValueError(f"trace mismatch {actual}, expected {reference}")
    return {r["id"]: [v[8] for v in data if v[0] == r["id"]] for r in runs}


def report(path):
    runs = json.loads((ROOT/"encounters.json").read_text(encoding="utf-8"))["runs"]
    capture = json.loads((ROOT/"capture.json").read_text(encoding="utf-8"))
    if hashes() != capture["sha256"]:
        raise ValueError("repeat capture for changed inputs or output")
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        if next(reader, None) != HEADER:
            raise ValueError("unexpected header")
        rows = list(reader)
    return dict(ticks=len(rows), actions=verify(runs, rows), sha256=hashes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, default=ROOT / "results.csv")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = json.dumps(report(args.results), indent=2)
    if args.out:
        with args.out.open("x", encoding="utf-8") as f:
            f.write(result+"\n")
    print(result)
