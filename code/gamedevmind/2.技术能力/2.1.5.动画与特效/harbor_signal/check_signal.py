"""Reconstruct 360 paired RGB probes on the skill boundary. No perceptual or timing score."""
import argparse
from hashlib import sha256
import json
from math import sin, cos, radians, floor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
MODES = ("clear", "crowd", "small", "few", "front", "mist", "close")
SOURCES = ("Signal.cs", "Signal.shader", "capture.py")


def sources():
    return {n: sha256((ROOT/n).read_text(encoding="utf-8").encode()).hexdigest() for n in SOURCES}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def probe(on, off, radius):
    values = []
    for i in range(360):
        a = radians(i + .5)
        p = (floor(480 + radius*cos(a)), floor(270 + radius*sin(a)))
        if not (0 <= p[0] < 960 and 0 <= p[1] < 540):
            values.append(None)
            continue
        values.append(max(abs(x-y) for x, y in zip(on.getpixel(p), off.getpixel(p))))
    return values


def inspect(frames):
    summary, hashes = {}, {}
    for mode in MODES:
        on, off = [frames/f"{mode}-{state}.png" for state in ("on", "off")]
        with Image.open(on) as a, Image.open(off) as b:
            for im, path in ((a, on), (b, off)):
                require(im.format == "PNG" and im.mode == "RGB" and im.size == (960, 540), path.name+" format")
                hashes[path.name] = sha256(im.tobytes()).hexdigest()
            require(a.getpixel((480, 270))[0] > b.getpixel((480, 270))[0], mode+" layer order")
            points = probe(a, b, 324 if mode == "close" else 162)
            visible = [d for d in points if d is not None]
            summary[mode] = dict(inFrame=len(visible), outside=points.count(None),
                                 at64=sum(d >= 64 for d in visible), at96=sum(d >= 96 for d in visible),
                                 peak=max(visible), probes=points)
    require(hashes["crowd-off.png"] == hashes["front-off.png"], "uncontrolled background")
    return {"groups": summary, "pixelSHA256": hashes}


def report(frames):
    result = inspect(frames)
    ref = json.loads((ROOT/"capture.json").read_text(encoding="utf-8"))
    require(ref["sources"] == sources(), "inputs changed, capture again")
    require(ref["pixelSHA256"] == result["pixelSHA256"], "RGB drift")
    for name, group in result["groups"].items():
        require(ref["summary"][name] == {k:v for k,v in group.items() if k != "probes"}, name+" probes")
    require(ref["log"][-1] == "SIGNAL stopped=96 drained=0 replay=identical cleared=0", "lifecycle")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=Path, default=ROOT/"frames")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    data = report(args.frames)
    for mode, group in data["groups"].items():
        print(mode, group["at64"], "/", group["inFrame"], "outside", group["outside"])
    if args.out:
        args.out.write_text(json.dumps(data,indent=2)+"\n", encoding="utf-8")
