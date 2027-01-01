"""Verify each Unity update against an independent integer time line."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PAIRS = [(40,82), (105,114), (233,264), (404,409), (413,419), (627,680), (800,810), (911,962)]
HEADER = "hz frame held rise previous until copies pressed assigned pending".split()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(rows):
    require(len(rows) == 210, "expected 30+60+120 updates")
    groups = {}
    offset = 0
    for hz in (30, 60, 120):
        counts = {"rise": 0, "copies": 0, "commands": []}
        for i, row in enumerate(rows[offset:offset+hz], 1):
            lo, hi = (i-1)*1000, i*1000
            previous, until = lo//(20*hz), hi//(20*hz)
            pressed = [str(a) for a, _ in PAIRS if lo < a*hz <= hi]
            held = any(a*hz <= hi < b*hz for a, b in PAIRS)
            prior = any(a*hz <= lo < b*hz for a, b in PAIRS)
            assigned = [f"{a}@{(a+19)//20}" for a, _ in PAIRS if 20*previous < a <= 20*until]
            pending = sum(20*until < a and a*hz <= hi for a, _ in PAIRS)
            expected = [hz, i, int(held), int(held and not prior), previous, until,
                        (until-previous if pressed else 0), "|".join(pressed), "|".join(assigned), pending]
            require(list(row) == HEADER, "column mismatch")
            for name, value in zip(HEADER, expected):
                require(row[name] == str(value), f"{hz} Hz update {i} {name} expected {value}")
            counts["rise"] += int(row["rise"])
            counts["copies"] += int(row["copies"])
            if row["assigned"]:
                counts["commands"].extend(row["assigned"].split("|"))
        groups[str(hz)] = counts
        offset += hz
    return groups


def devices(rows):
    expected = dict(Space=0, E=1, South=1, Began=1, Ended=0, Mouse=24, Idle=0,
                    Diagonal=4*math.sqrt(2), Clamped=4)
    for name, x, y in [("Drift",.09,.12), ("Half",.36,.48), ("Full",1,1)]:
        length = math.hypot(x, y)
        rescaled = min(1, max(0, (length-.2)/.8))
        expected[name+"X"] = x/length*rescaled
        expected[name+"Y"] = y/length*rescaled
        expected[name] = 4*rescaled
    require(len(rows) == len(expected), "device count")
    values = {}
    for row in rows:
        name, v = row["sample"], float(row["value"])
        require(list(row) == ["sample","value"] and name in expected and name not in values
                and abs(v-expected[name]) < .00005, "invalid device sample "+name)
        values[name] = v
    return values


def report(folder):
    def records(name):
        with (folder/name).open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))
    paths = (folder/"track.csv", folder/"devices.csv", ROOT/"Pilot.cs", ROOT/"capture.py")
    hashes = {p.name: hashlib.sha256(p.read_text(encoding="utf-8-sig").encode()).hexdigest() for p in paths}
    return {"groups": verify(records("track.csv")), "devices": devices(records("devices.csv")), "sha256": hashes}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--records", type=Path, default=ROOT/"records")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    actual = report(args.records)
    baseline = json.loads((ROOT/"capture.json").read_text(encoding="utf-8"))
    require(actual == baseline["summary"], "source or capture differs, inspect before replacing")
    if args.out:
        args.out.write_text(json.dumps(actual, indent=2)+"\n", encoding="utf-8")
    print(actual["groups"])
