"""Read-only inspection of the Unity frames. Does not launch Unity or change images."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops


ROOT = Path(__file__).resolve().parent
NAMES = ("unlit", "busy", "lit", "low")
LAMP = (640, 110, 760, 180)
VILLAGE = (70, 140, 490, 215)
WATER = (600, 360, 810, 480)


def count(image, box):
    """Count near-amber pixels in a fixed camera region, using 960x540 coordinates."""
    scale = 960 // image.width
    region = image.crop(tuple(v // scale for v in box))
    return sum(n for n, (r, g, b) in region.getcolors(region.width * region.height)
               if r >= 245 and g >= 210 and b <= 135)


def inspect(frames):
    for key in NAMES:
        size = (480, 270) if key == "low" else (960, 540)
        if frames[key].size != size or frames[key].mode != "RGB":
            raise ValueError("invalid frame: " + key)
    lit = frames["lit"]
    counts = {k: {"lamp": count(im, LAMP), "village": count(im, VILLAGE)}
              for k, im in frames.items()}
    for key, values in counts.items():
        if key == "unlit":
            if values["lamp"]:
                raise ValueError("unlit lamp")
        elif values["lamp"] < (400 if key == "low" else 1800):
            raise ValueError("missing lamp: " + key)
        if key == "busy":
            if values["village"] < 1300:
                raise ValueError("missing busy control")
        elif values["village"]:
            raise ValueError("unexpected bright windows")
    for name, boxes in (("busy", [VILLAGE]), ("unlit", [LAMP, WATER])):
        diff = ImageChops.difference(lit, frames[name])
        for box in boxes:
            if not diff.crop(box).getbbox():
                raise ValueError("missing difference: " + name)
            diff.paste((0, 0, 0), box)
        if diff.getbbox():
            raise ValueError("changes outside control regions: " + name)
    return counts


def read_frames(folder):
    frames = {}
    for name in NAMES:
        with Image.open(folder / (name + ".png")) as image:
            frames[name] = image.copy()
    return frames


def fingerprint(folder):
    paths = [ROOT / f for f in ("render.py", "HarborCapture.cs", "Facets.shader")]
    paths += [folder / (name + ".png") for name in NAMES]
    result = {}
    for path in paths:
        data = path.read_bytes()
        if path.suffix != ".png":
            data = data.replace(b"\r\n", b"\n")
        result[path.name] = hashlib.sha256(data).hexdigest()
    return result


def verify(folder, baseline):
    counts = inspect(read_frames(folder))
    if baseline["counts"] != counts:
        raise ValueError("pixel counts differ, review the new run")
    if baseline["sha256"] != fingerprint(folder):
        raise ValueError("source or frame changed, re-render and review")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=Path, default=ROOT / "frames")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    baseline = json.loads((ROOT / "capture.json").read_text(encoding="utf-8"))
    counts = verify(args.frames, baseline)
    report = json.dumps({"counts": counts, "sha256": fingerprint(args.frames)}, indent=2)
    if args.out:
        with args.out.open("x", encoding="utf-8") as f:
            f.write(report + "\n")
    print(report)
