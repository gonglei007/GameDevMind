"""双渠道交付演练，仅在本地生成和复核教学 ZIP，不制作应用安装包。"""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo

ASSETS = Path(__file__).resolve().parents[2] / "4.2.2.工具开发与应用/asset_delivery"
sys.path.insert(0, str(ASSETS))
from build import compile_pack, load, parse
from assets import check, text


CHANNELS = {"A": ("demo.game.alpha", "alpha"), "B": ("demo.game.beta", "beta")}
FILES = ("channel.json", "skill.json")


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def digest(data):
    return sha256(data).hexdigest()


def shared_pack():
    return compile_pack(parse((ASSETS / "skill.json").read_bytes()))


def target(revision, channel, release):
    check(text(revision) and channel in CHANNELS and text(release), "invalid target")
    app, route = CHANNELS[channel]
    return {"revision": revision, "release": release, "channel": channel,
            "app": app, "route": route, "resource": "s1"}


def bundle(config, pack):
    buf = BytesIO()
    with ZipFile(buf, "w") as archive:
        for name, data in zip(FILES, (encode(config), pack)):
            # 固定条目顺序、时间和系统标识，不引入本机路径或文件时间。
            info = ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    return buf.getvalue()


def inspect(blob, expected, pack_id):
    with ZipFile(BytesIO(blob)) as archive:
        check(archive.namelist() == list(FILES), "wrong entries")
        check(parse(archive.read("channel.json")) == expected, "wrong target")
        pack = archive.read("skill.json")
    check(digest(pack) == pack_id, "wrong resource")
    items = load(lambda: pack, expected["resource"])
    check(items.get("skill") == "cost=3" and items.get("icon") == "blue-v1", "wrong skill")
    return digest(blob)


def build(root, revision):
    # 每次使用新目录。任一渠道失败时不会生成完整交付清单。
    pack = shared_pack()
    manifest = {"revision": revision, "resource_sha256": digest(pack), "packages": {}}
    root.mkdir(parents=True, exist_ok=False)
    for channel in CHANNELS:
        config = target(revision, channel, "r42")
        path = root / (channel + ".zip")
        path.write_bytes(bundle(config, pack))
        manifest["packages"][channel] = inspect(path.read_bytes(), config, digest(pack))
    (root / "manifest.json").write_bytes(encode(manifest))
    return manifest


def verify(root, revision):
    record = parse((root / "manifest.json").read_bytes())
    check(record["revision"] == revision, "wrong revision")
    check(set(record["packages"]) == set(CHANNELS), "incomplete matrix")
    checked = {}
    for channel in CHANNELS:
        blob = (root / (channel + ".zip")).read_bytes()
        actual = inspect(blob, target(revision, channel, "r42"), record["resource_sha256"])
        check(actual == record["packages"][channel], "artifact changed")
        checked[channel] = blob
    return record, checked


def switch(root, config, blob, approved_id, pack_id, expected_generation):
    """单写者本地模拟。已验证的原件先落盘，再原子替换该渠道的指针。"""
    channel = config["channel"]
    check(config == target(config["revision"], channel, config["release"]), "invalid route")
    check(inspect(blob, config, pack_id) == approved_id, "unapproved artifact")
    pointer = root / (channel + ".json")
    generation = parse(pointer.read_bytes())["generation"] if pointer.exists() else 0
    check(generation == expected_generation, "stale promotion")
    path = root / (approved_id + ".zip")
    if not path.exists():
        path.write_bytes(blob)
    check(digest(path.read_bytes()) == approved_id, "stored artifact differs")
    current = {"generation": generation + 1, "release": config["release"], "sha256": approved_id}
    tmp = pointer.with_suffix(".tmp")
    tmp.write_bytes(encode(current))
    tmp.replace(pointer)
    return current


def rehearse(root, revision):
    record, blobs = verify(root, revision)
    pack_id = record["resource_sha256"]
    with TemporaryDirectory() as folder:
        store = Path(folder)
        # r41 为另行构造的上一版，同样使用 s1。回退读取已存档的旧字节。
        old = target(revision, "B", "r41")
        with ZipFile(BytesIO(blobs["B"])) as archive:
            prior = bundle(old, archive.read("skill.json"))
        start = switch(store, old, prior, digest(prior), pack_id, 0)
        for channel, blob in blobs.items():
            candidate = target(revision, channel, "r42")
            switch(store, candidate, blob, record["packages"][channel], pack_id,
                   1 if channel == "B" else 0)
        saved = (store / (start["sha256"] + ".zip")).read_bytes()
        switch(store, old, saved, start["sha256"], pack_id, 2)
        for channel in CHANNELS:
            state = parse((store / (channel + ".json")).read_bytes())
            print(channel, state["release"], "generation", state["generation"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "verify"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--revision", default="local-sample")
    args = parser.parse_args()
    if args.action == "build":
        print(encode(build(args.folder, args.revision)).decode().strip())
    else:
        rehearse(args.folder, args.revision)
