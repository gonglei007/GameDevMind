"""Compare Unity captures with analytic controls and the observed sampled contact boundary."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = ("trials.json", "capture.py", "HarborImpact.cs", "results.csv")
HEADER = "trial,step,ms,x,z,vx,vz,side,sweep".split(",")
TIMING = {name: (20, 1) for name in ("discrete", "continuous", "slide", "bounce", "light", "heavy")}
TIMING.update(substeps=(2, 10), push=(20, 10), fine=(10, 20), controller=(0, 1))


def hashes():
    return {n: hashlib.sha256((ROOT / n).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for n in FILES}


def control(name, step, dt):
    # x, z, vx, vz, side flag, independent sweep distance
    t = step * dt
    edge = 1 - .2
    if name in ("discrete", "continuous", "substeps"):
        free = 100 * t
        # The fourth discrete sample touches the wall before the next solve.
        stopped = name == "continuous" or (name == "substeps" and free > edge)
        return (edge if stopped else free, 0, 0 if stopped else 100, 0, -1, edge)
    if name in ("slide", "bounce"):
        vx = -4 * (.5 if name == "bounce" else 0)
        return (edge + vx*t, 3*t, vx, 3, -1, -1)
    if name in ("light", "heavy"):
        vx = 8 / (2 if name == "light" else 4)
        return (vx*t, 0, vx, 0, -1, -1)
    if name in ("push", "fine"):
        a = 20 / 2
        return (a*dt*dt*step*(step+1)/2, 0, a*t, 0, -1, -1)
    if name == "controller":
        # Position tolerance checked separately. No Rigidbody velocity was sampled.
        return (edge, 1, 0, 0, 1, -1)
    raise ValueError("unknown experiment")


def verify(trials, rows):
    plan = [(t["id"], t["ms"], t["count"]) for t in trials]
    if len(plan) != len(TIMING) or any((ms, count) != TIMING.get(name) for name, ms, count in plan):
        raise ValueError("unexpected trial or time step")
    if len({name for name, _, _ in plan}) != len(plan):
        raise ValueError("duplicate trial")
    if len(rows) != sum(n for _, _, n in plan):
        raise ValueError("unexpected sample count")
    cursor = 0
    final = {}
    for name, ms, count in plan:
        for step in range(1, count+1):
            row = rows[cursor]
            cursor += 1
            if len(row) != len(HEADER) or row[:3] != [name, str(step), str(ms*step)]:
                raise ValueError(f"{name} wrong sample order or time")
            values = list(map(float, row[3:]))
            target = control(name, step, ms/1000)
            for key, actual, ideal in zip(HEADER[3:], values, target):
                if name == "controller" and key == "x":
                    valid = .77 <= actual <= .8
                else:
                    valid = math.isclose(actual, ideal, abs_tol=0 if key == "side" else .0001, rel_tol=0)
                if not valid:
                    raise ValueError(f"{name} step {step} {key} mismatch: {actual}")
        final[name] = dict(zip(HEADER[3:], values))
    return dict(samples=cursor, final=final)


def report(path):
    trials = json.loads((ROOT/"trials.json").read_text(encoding="utf-8"))["trials"]
    capture = json.loads((ROOT/"capture.json").read_text(encoding="utf-8"))
    if hashes() != capture["sha256"]:
        raise ValueError("capture inputs or saved results changed, rerun Unity")
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        if next(reader, None) != HEADER:
            raise ValueError("unexpected header")
        return dict(**verify(trials, list(reader)), sha256=hashes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, default=ROOT/"results.csv")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = json.dumps(report(args.results), indent=2)
    if args.out:
        with args.out.open("x", encoding="utf-8") as f:
            f.write(result+"\n")
    print(result)
