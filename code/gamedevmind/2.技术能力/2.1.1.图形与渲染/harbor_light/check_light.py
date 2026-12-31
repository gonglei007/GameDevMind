"""Verify archived Unity inputs, pixels and two independent shadow controls."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent
NAMES = ("base", "normals", "sun", "stripe", "shadow", "mapped", "half")
SOURCES = ("Quay.cs", "Quay.shader", "Display.shader", "capture.py")
POINTS = [(370, 230), (448, 312), (480, 354), (372, 124), (596, 354), (337, 220)]


def sources():
    return {n: sha256((ROOT/n).read_text(encoding="utf-8").encode()).hexdigest() for n in SOURCES}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inspect(frames):
    images = {}
    samples = {}
    for name in NAMES:
        with Image.open(frames/(name+".png")) as im:
            scale = 2 if name == "half" else 1
            require(im.format == "PNG" and im.mode == "RGB" and
                    im.size == (960//scale, 540//scale), name + " format or resolution")
            images[name] = im.copy()
            samples[name] = [list(im.getpixel((x//scale, y//scale))) for x, y in POINTS]

    def changes(a, b, box):
        diff = ImageChops.difference(images[a].crop(box), images[b].crop(box))
        return sum(count for count, rgb in diff.getcolors(960*540) if any(rgb))

    controls = {}
    for label, box, expected in (("tower", (360, 230, 383, 259), [184, 0]),
                                 ("ground", (440, 301, 473, 318), [0, 498])):
        counts = [changes(a, "shadow", box) for a in ("stripe", "sun")]
        require(counts == expected, f"{label} shadow changes {counts}")
        controls[label] = dict(box=list(box), fixedVsAdjusted=counts[0], sunVsAdjusted=counts[1])

    for label, i, rgb in (("stripe", 0, [109, 44, 39]), ("shadow", 0, [147, 54, 44]),
                          ("sun", 1, [255, 254, 188]), ("shadow", 2, [255, 254, 188]),
                          ("shadow", 3, [255, 255, 161]), ("mapped", 3, [235, 214, 140]),
                          ("base", 4, [202, 117, 56]), ("normals", 4, [127, 127, 0]),
                          ("mapped", 5, [213, 200, 171]), ("half", 5, [201, 96, 68])):
        require(samples[label][i] == rgb, f"{label} {POINTS[i]} {samples[label][i]}")
    for i in (1, 2):
        require(samples["base"][i] == [226, 196, 157] and samples["normals"][i] == [127, 255, 127],
                "tile inputs")
    # Reconstruct the shadowed tile with only ambient fill, allowing 8-bit rounding.
    for j, fill in enumerate((.22, .29, .44)):
        linear = (samples["base"][1][j]/255)**2.2 * fill
        for stage, value in (("shadow", linear), ("mapped", linear/(1+linear))):
            require(abs(samples[stage][1][j] - 255 * value**(1/2.2)) <= 1, stage + " tile")
    return dict(points=[list(p) for p in POINTS], samples=samples, controls=controls,
                pixelSHA256={k: sha256(v.tobytes()).hexdigest() for k, v in images.items()})


def report(frames):
    capture = json.loads((ROOT/"capture.json").read_text(encoding="utf-8"))
    require(sources() == capture["sourceSHA256"], "Capture inputs changed. Recapture and review.")
    result = inspect(frames)
    require(result["pixelSHA256"] == capture["pixelSHA256"], "RGB drift outside probes")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=Path, default=ROOT/"frames")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = report(args.frames)
    print(result["controls"])
    if args.out:
        args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
