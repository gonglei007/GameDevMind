"""Check Unity arm samples independently, in metres. Only turn frames count as contact."""
import argparse
import csv
from hashlib import sha256
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODES = ("blend", "ik", "slow", "short", "cancel")
HEADER = "mode,frame,state,solve,end,tx,ty,fx,fy,ex,ey,wx,wy,vx,vy".split(",")
EPS = .000002


def digest(path):
    return sha256(path.read_text(encoding="utf-8-sig").encode()).hexdigest()


def require(ok, where):
    if not ok:
        raise ValueError(where)


def inspect(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        data = csv.reader(f)
        require(next(data, None) == HEADER, "columns")
        rows = list(data)
    require(len(rows) == len(MODES)*61, "sample count")
    summary = {}
    for j, mode in enumerate(MODES):
        a, b = (.245, .235) if mode == "short" else (.34, .30)
        errors = []
        calls = ends = 0
        for i, row in enumerate(rows[61*j:61*j+61]):
            at = f"{mode} frame {i}"
            stopped = mode == "cancel" and i >= 30
            turning = 15 <= i <= 45 and not stopped
            state = ("abort" if i < 44 else "idle") if stopped else (
                "idle" if i in (0, 60) else "reach" if i < 15 else "turn" if turning else "return")
            solve = turning and mode != "blend" and (mode != "slow" or i % 5 == 0)
            end = i == 45 and not stopped
            require(row[:5] == [mode, str(i), state, str(int(solve)), str(int(end))], at+" state")
            values = list(map(float, row[5:]))
            require(len(values) == 10 and all(map(math.isfinite, values)), at+" invalid numbers")
            target, fk, elbow, wrist, marker = [complex(*values[k:k+2]) for k in range(0,10,2)]
            angle = math.pi*min(1, max(0, ((29 if stopped else i)-15)/30))
            expected = .455 + .105*complex(math.sin(angle), math.cos(angle))
            require(abs(target-expected) < EPS, at+" handle")
            require(abs(abs(elbow)-a) < EPS and abs(abs(wrist-elbow)-b) < EPS, at+" bone length")
            require(abs(wrist-marker) < EPS, at+" skin")
            if i == 0:
                rest = wrist
            if state == "idle":
                require(abs(wrist-rest) < EPS, at+" rest")
            if turning:
                error = abs(target-wrist)
                errors.append(error*1000)
                if solve:
                    require(abs(error-max(0, abs(target)-a-b)) < EPS, at+" reach")
                    require((elbow.conjugate()*(wrist-elbow)).imag >= -EPS, at+" elbow branch")
                elif mode == "slow":
                    require(abs(previous-wrist) < EPS and abs(last_joint-elbow) < EPS, at+" hold")
                else:
                    require(abs(fk-wrist) < EPS, at+" mixer")
                if i in (15,45):
                    require(abs(fk-target) < EPS, at+" endpoint")
                if i == 30:
                    require(abs(fk-math.hypot(.455,.105)) < EPS, at+" midpoint")
            if stopped:
                require(abs(wrist-previous) < .12, at+" discontinuity")
            previous, last_joint = wrist, elbow
            calls += solve
            ends += end
        summary[mode] = dict(contact=len(errors), solves=calls, endMarkers=ends,
                             over10mm=sum(e>10 for e in errors), maxMM=round(max(errors),4))
    return summary


def report(path):
    result = inspect(path)
    capture = json.loads((ROOT/"capture.json").read_text(encoding="utf-8"))
    for name in ("Keeper.cs", "capture.py", "poses.csv"):
        require(digest(path if name == "poses.csv" else ROOT/name) == capture["sha256"][name],
                name+" changed, compare the independent capture before updating")
    require(result == capture["summary"], "summary")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--poses", type=Path, default=ROOT/"poses.csv")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    body = json.dumps(report(args.poses), indent=2)
    print(body)
    if args.out:
        args.out.write_text(body+"\n", encoding="utf-8")
