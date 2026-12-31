"""Compare the four Unity probes with an independent two-leg grid search."""
import argparse
import csv
from collections import deque
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def fingerprint(name):
    return hashlib.sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def search(rows, start, finish, gate_open):
    """Count shortest paths on one leg. All edges have unit cost."""
    distance = {start: 0}
    count = {start: 1}
    pending = deque([start])
    while pending:
        x, y = point = pending.popleft()
        if point == finish:
            return distance[point], count[point]
        for neighbor in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            col, row = neighbor
            tile = rows[row][col]
            if tile == "#" or (tile == "X" and not gate_open):
                continue
            steps = distance[point] + 1
            if neighbor not in distance:
                pending.append(neighbor)
                distance[neighbor] = steps
                count[neighbor] = 0
            if distance[neighbor] == steps:
                count[neighbor] += count[point]
    raise ValueError("unreachable objective")


def solve(data):
    rows = data["grid"]
    if (len(rows) != 7 or any(len(line) != 11 or line[0] != "#" or line[-1] != "#" for line in rows)
            or rows[0] != "#" * 11 or rows[-1] != "#" * 11):
        raise ValueError("invalid map border or dimensions")
    text = "".join(rows)
    if set(text) != set("#.SGBFX") or any(text.count(c) != 1 for c in "SGBFX"):
        raise ValueError("unknown or duplicate tile")
    start, fork, gate, lamp, port = [(text.index(c) % 11, text.index(c) // 11) for c in "SFXBG"]
    if (start, fork, gate, lamp, port) != ((1, 3), (4, 3), (4, 2), (4, 1), (9, 3)):
        raise ValueError("review sightline and browser guidance for moved landmarks")
    if data["radius"] != .36:
        raise ValueError("review boat size and clearances")
    profiles = data["profiles"]
    if len(profiles) != 4 or {p["id"] for p in profiles} != {"open", "screen", "narrow", "both"}:
        raise ValueError("missing profile")
    result = {}
    for p in profiles:
        narrow = p["id"] in ("narrow", "both")
        if p["gap"] != (.6 if narrow else .9) or p["curtain"] is not (p["id"] in ("screen", "both")):
            raise ValueError("profile settings changed")
        clear = p["gap"] > 2 * data["radius"]
        first, a = search(rows, start, lamp, clear)
        second, b = search(rows, lamp, port, clear)
        result[p["id"]] = dict(first=first, second=second, steps=first+second, routes=a*b,
                               visible=int(not p["curtain"]), passable=int(clear))
    return result


def verify(expected, rows):
    seen = set()
    for row in rows:
        name = row["profile"]
        if name in seen or name not in expected:
            raise ValueError("duplicate or unknown capture")
        seen.add(name)
        for col, key in (("pass", "passable"), ("visible", "visible"), ("steps", "steps")):
            if row[col] != str(expected[name][key]):
                raise ValueError(f"{name} {col} mismatch")
    if seen != set(expected):
        raise ValueError("missing capture")


def report(path):
    data = json.loads((ROOT / "level.json").read_text(encoding="utf-8"))
    names = ("capture.py", "HarborLevel.cs", "level.json", "results.csv")
    hashes = {name: fingerprint(name) for name in names}
    if hashes != json.loads((ROOT / "capture.json").read_text(encoding="utf-8"))["sha256"]:
        raise ValueError("source or saved measurements changed, repeat Unity capture")
    expected = solve(data)
    with path.open(encoding="utf-8-sig", newline="") as f:
        verify(expected, csv.DictReader(f))
    return dict(profiles=expected, sha256=hashes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, default=ROOT / "results.csv")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    output = json.dumps(report(args.results), indent=2)
    if args.out:
        with args.out.open("x", encoding="utf-8") as f:
            f.write(output + "\n")
    print(output)
