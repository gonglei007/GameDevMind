"""Replay the original example and a few one-variable changes for the browser."""
import argparse
import json
from pathlib import Path

from lifecycle import forecast, launch, prototype, replay, scope

ROOT = Path(__file__).resolve().parent
REFERENCE = ROOT / "bridge-replay.json"


def records():
    original = replay()
    rows = []

    def add(stage, inputs, result):
        rows.append(dict(stage=stage, inputs=inputs, result=result))

    for pairs, result in zip(("RRRFFFXX", "RRRRRFFX"), original["trials"], strict=True):
        add(2, [pairs], result)
    add(2, ["RRRFFFFF"], prototype("RRRFFFFF"))
    add(3, [16, 4], original["scope"])
    add(3, [18, 4], scope(18, 6, 4, 3))
    for upgraded in (False, True):
        matrix = {("B2", region, step): True for region in "AB"
                  for step in ("play", "resume", "settle", "fallback")}
        matrix["B2" if upgraded else "B1", "B", "upgrade"] = True
        for isolated in (True, False):
            blocked = {r: launch("B2", r, matrix, isolated) for r in "AB"}
            if not upgraded and isolated and blocked != original["blocked"]:
                raise ValueError("original release matrix changed")
            add(4, [upgraded, isolated], blocked)
    add(5, [3, 2, [1]*4], original["weeks"])
    for promised, incoming in ((1, [1]*4), (2, [2, 1, 1, 1]), (2, [0, 0, 1, 4])):
        add(5, [3, promised, incoming], forecast(3, incoming, promised))
    for preserve, result in zip((False, True), original["compatible"], strict=True):
        add(6, [preserve], result)
    end = original["sunset"]
    for step, status in enumerate(end["checks"]):
        add(7, [step, False], dict(new_order=end["new_order"], check=status,
                                   retry=end["retry"] if step else None))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    rows = records()
    if args.write:
        REFERENCE.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8", newline="\n")
    if rows != json.loads(REFERENCE.read_text(encoding="utf-8")):
        raise SystemExit("lifecycle replay changed, inspect before regenerating")
    print(f"{len(rows)} lifecycle comparisons verified")
