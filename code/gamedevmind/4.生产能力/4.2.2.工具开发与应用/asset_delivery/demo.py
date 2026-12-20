"""临时目录内复跑预览、改名、验收、换稿阻断与旧包读取。"""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from acceptance import walk
from assets import affected, index, isolate, ordered, preview
from build import load, parse, publish, validate

SAMPLE = Path(__file__).with_name("skill.json")


def sample():
    return parse(SAMPLE.read_bytes())


def fault(call):
    try:
        call()
    except ValueError as error:
        return str(error)
    raise AssertionError("expected rejection")


def run(folder):
    doc = sample()
    rows = doc["assets"]
    print("assets", publish(SAMPLE))
    renamed, undo = preview(rows, {"rig": "HeroBones"})
    print("rename", index(renamed)["rig"]["name"], "undo", preview(renamed, undo)[0] == rows)
    print("states", walk(doc["transitions"], ["timeout", "retry", "done"]))
    validate(doc)
    print("acceptance", [r["id"] for r in doc["records"]])
    output, draft = folder / "pack.json", folder / "draft.json"
    publish(SAMPLE, output)
    good = output.read_bytes()
    publish(SAMPLE, output)
    print("build", good == output.read_bytes())
    print("loader", load(lambda: good, "s1") == load(output.read_bytes, "s1"))
    changed = sample()["assets"]
    index(changed)["rig"]["data"] = "bones-v2"
    print("impact", affected(rows, changed))
    missing = [r for r in rows if r["id"] != "rig"]
    reduced = isolate(missing, "skill")
    print("support", len(missing), len(reduced), fault(lambda: ordered(reduced)))
    index(rows)["icon"]["data"] = "red-v2"
    draft.write_text(json.dumps(doc), encoding="utf-8")
    print("review", fault(lambda: publish(draft, output)), "preserved", good == output.read_bytes())


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        run(Path(tmp))
