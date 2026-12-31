"""Inspect captured Unity levels and replay independent event-policy examples."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STAGES = ("center", "left", "right", "far", "duck", "restore", "stop")


def inspect(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if tuple(row["stage"] for row in rows) != STAGES:
        raise ValueError("missing, reordered or duplicate stage")
    levels = {}
    for row in rows:
        if int(row["frames"]) <= 0:
            raise ValueError("empty window")
        values = [float(row[k]) for k in ("left_rms", "right_rms", "peak")]
        if not all(math.isfinite(x) and 0 <= x <= 1 for x in values):
            raise ValueError("invalid amplitude")
        left, right, peak = values
        if max(left, right) > peak:
            raise ValueError("RMS exceeds peak")
        levels[row["stage"]] = values

    def expect(value, target, name):
        if not math.isclose(value, target, rel_tol=.02, abs_tol=1e-6):
            raise ValueError(name)

    # Equal-power center, hard left/right and a linear distance curve in this project.
    side = .125 / math.sqrt(2)
    for stage, expected in {
        "center": (.0625, .0625), "left": (side, 0), "right": (0, side),
        "far": (0, side / 2), "duck": (.015625, .015625),
        "restore": (.0625, .0625), "stop": (0, 0)
    }.items():
        l, r, peak = levels[stage]
        expect(l, expected[0], stage + " left")
        expect(r, expected[1], stage + " right")
        expect(peak, max(expected) * math.sqrt(2), stage + " peak")
    return {key: round(levels[key][channel] / levels[ref][channel], 5)
            for key, ref, channel in (("far", "right", 1), ("duck", "center", 0),
                                      ("restore", "center", 0))}


def switch_frame(request, cleared=None):
    """80 BPM, 4/4, 48000 Hz. Cancellation wins at the exact boundary."""
    if type(request) is not int or request < 0:
        raise ValueError("invalid request")
    if cleared is not None and (type(cleared) is not int or cleared < request):
        raise ValueError("invalid cancellation")
    bar = 144000
    start = ((request + bar - 1) // bar) * bar
    return None if cleared is not None and cleared <= start else start


def gain(value):
    if type(value) not in (int, float) or not 0 <= value <= 1:
        raise ValueError("invalid gain")
    return value


class Mix:
    """One music bus. Active requests set ceilings relative to the current user gain."""
    def __init__(self, user):
        self.user = gain(user)
        self.scene = 0
        self.active = {}
        self.next_id = 0

    def begin(self, ceiling):
        ceiling = gain(ceiling)
        self.next_id += 1
        token = (self.scene, self.next_id)
        self.active[token] = ceiling
        return token

    def end(self, token):
        self.active.pop(token, None)

    def unload(self):
        self.scene += 1
        self.active.clear()
        self.next_id = 0

    def target(self):
        return gain(self.user) * min(self.active.values(), default=1)


def replay():
    mix = Mix(.8)
    timeline = [mix.target()]
    pilot = mix.begin(.25)
    timeline.append(mix.target())
    dock = mix.begin(.5)
    timeline.append(mix.target())
    mix.end(pilot)
    timeline.append(mix.target())
    mix.user = .6
    timeline.append(mix.target())
    mix.end(dock)
    timeline.append(mix.target())
    return dict(gains=timeline, start=switch_frame(201600), cancelled=switch_frame(201600, 240000))


def fingerprints():
    return {name: hashlib.sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for name in ("HarborAudio.cs", "render.py", "levels.csv")}


def report(path):
    record = json.loads((ROOT / "capture.json").read_text(encoding="utf-8"))
    if record["sha256"] != fingerprints():
        raise ValueError("source or saved measurement changed, repeat the Unity run")
    ratios = inspect(path)
    return dict(ratios=ratios, policy=replay(), source=record["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--levels", type=Path, default=ROOT / "levels.csv")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    output = json.dumps(report(args.levels), indent=2)
    if args.out:
        with args.out.open("x", encoding="utf-8") as f:
            f.write(output + "\n")
    print(output)
