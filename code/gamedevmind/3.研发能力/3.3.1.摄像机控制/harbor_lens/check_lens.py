"""Replay the lens constraints independently and verify the published capture."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
MODES = ("blend", "ray", "safe", "late")
HEADER = "mode frame cut actor focus side kick ray ball arm x y z u v depth overlap plane shown total".split()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def impulse(age):
    return .8 * (1 - age/12)**2 * math.cos(1.21*age) if 0 <= age < 12 else 0


def verify(rows):
    require(len(rows) == 196, "expected four 49-frame takes")
    groups = {}
    for i, mode in enumerate(MODES):
        arm = wait = focus = 0
        stats = {key: [] for key in ("partial", "hidden", "overlap", "plane")}
        for f, row in enumerate(rows[i*49:i*49+49]):
            tag = f"{mode} {f}"
            require(list(row) == HEADER and row["mode"] == mode, tag)
            r = {k: float(row[k]) for k in HEADER[1:]}
            require(all(map(math.isfinite, r.values())), tag)
            require(r["frame"] == f and r["cut"] == (f == 40), tag)
            reset = f in (0, 40)
            t = min(f/32, 1) if f < 40 else 0
            actor = 1.2*t - .6 if f < 40 else -1
            focus = actor if reset else actor + (focus-actor)*2**(-1/3)
            side = 5.2*t*t*(3-2*t) - 2.6
            kick = impulse(f-7)-impulse(f-27)+impulse(f-38) if f < 40 else 0
            dx = side if mode == "late" else side+kick
            length = math.hypot(dx, 1.28, 5)
            for key in ("ray", "ball"):
                require(r[key] == -1 or .05 < r[key] <= length, tag+" "+key)
            hit = r["ray" if mode == "ray" else "ball"]
            limit = length if hit == -1 or mode == "blend" else hit-.05
            if reset or limit <= arm or mode == "blend":
                arm, wait = limit, 3
            elif wait:
                wait -= 1
            else:
                arm = min(limit, arm+4/30)
            x = focus + dx*arm/length + (kick if mode == "late" else 0)
            y, z = 1.14+1.28*arm/length, -5*arm/length
            distance = math.hypot(x-focus, y-1.14, z)
            depth = distance + (actor-focus)*(focus-x)/distance
            u = .5 + (actor-focus)*(-z)/math.hypot(x-focus, z)/(2*depth*math.tan(math.pi/6)*16/9)
            for key, value in zip("actor focus side kick arm x y z depth u".split(),
                                  (actor, focus, side, kick, arm, x, y, z, depth, u)):
                require(abs(r[key]-value) < .00004, tag+" "+key)
            gap = math.hypot(max(0, abs(x)-.7), max(0, abs(z+3.65)-.15))
            require(r["overlap"] == (gap < .463481) and r["plane"] in (0, 1), tag+" geometry")
            shown, total = int(row["shown"]), int(row["total"])
            require(0 <= shown <= total and total > 0 and 0 < r["v"] < 1, tag+" mask")
            if shown < total:
                stats["partial" if shown else "hidden"].append(f)
            for key in ("overlap", "plane"):
                if r[key]:
                    stats[key].append(f)
            if mode == "safe":
                require(shown == total and not r["overlap"] and not r["plane"], tag+" safety")
        groups[mode] = stats
    return groups


def report(frames):
    with (frames/"track.csv").open(encoding="utf-8-sig", newline="") as stream:
        groups = verify(list(csv.DictReader(stream)))
    digests = {}
    for path in [frames/"track.csv", *(ROOT/name for name in ("Lens.cs", "Lens.shader", "Quayside.cs", "capture.py"))]:
        digests[path.name] = hashlib.sha256(path.read_text(encoding="utf-8-sig").encode()).hexdigest()
    for mode in MODES:
        with Image.open(frames/(mode+".png")) as sheet, Image.open(frames/(mode+"-16.png")) as ref:
            require(sheet.size == (3360, 1890) and ref.size == (480, 270), mode+" size")
            require(sheet.mode == ref.mode == "RGB", mode+" channels")
            require(sheet.crop((960, 540, 1440, 810)).tobytes() == ref.tobytes(), mode+" tile")
            digests[mode+".png"] = hashlib.sha256(sheet.tobytes()).hexdigest()
    return {"groups": groups, "sha256": digests}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=Path, default=ROOT/"frames")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = report(args.frames)
    expected = json.loads((ROOT/"capture.json").read_text(encoding="utf-8"))["summary"]
    require(result == expected, "capture differs, inspect input, trajectory and RGB before updating")
    if args.out:
        args.out.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    print(result["groups"])
