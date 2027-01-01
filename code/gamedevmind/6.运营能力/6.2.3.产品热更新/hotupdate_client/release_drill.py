"""在临时目录演练商店的双版本切换。固定输入、单写者，不下载或执行代码。"""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

# 每个安装包支持的资源格式。文件中的 release 另行标识本次内容。
FORMATS = {"P1": {1}, "P2": {1, 2}}


def stage(root, release, cost, schema):
    """这里只生成实验夹具。正式项目要从已验收的独立制品安装。"""
    folder = root / release
    folder.mkdir()
    for name, field in (("table", "cost"), ("ui", "shown")):
        payload = {"release": release, "format": schema, field: cost}
        (folder / (name + ".json")).write_text(json.dumps(payload), encoding="utf-8")


def inspect_group(root, package, release):
    if release not in ("R1", "R2"):
        raise ValueError("unknown release")
    values = []
    schema = None
    for name, field in (("table", "cost"), ("ui", "shown")):
        doc = json.loads((root / release / (name + ".json")).read_text(encoding="utf-8"))
        if doc["release"] != release:
            raise ValueError("mixed release")
        if type(doc["format"]) is not int or doc["format"] not in FORMATS[package]:
            raise ValueError("unsupported format")
        if schema is not None and doc["format"] != schema:
            raise ValueError("mixed format")
        schema = doc["format"]
        if type(doc[field]) is not int or doc[field] < 0:
            raise ValueError("invalid cost")
        values.append(doc[field])
    if values[0] != values[1]:
        raise ValueError("price mismatch")
    return (release, *values)


def reopen(root, package):
    # 一次读取只取一次入口，两份文件共享同一个版本。
    release = (root / "active").read_text(encoding="ascii")
    return inspect_group(root, package, release)


def activate(root, package, release, *, state_floor=1):
    """state_floor 模拟当前存档要求的最低版本。回退也要经过同一套检查。"""
    if release not in ("R1", "R2"):
        raise ValueError("unknown release")
    if {"R1": 1, "R2": 2}[release] < state_floor:
        raise ValueError("save incompatible")
    inspect_group(root, package, release)
    pending = root / "active.next"
    try:
        pending.write_text(release, encoding="ascii")
        pending.replace(root / "active")
    finally:
        pending.unlink(missing_ok=True)


def rehearse():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        stage(root, "R1", 3, schema=1)
        stage(root, "R2", 4, schema=2)
        activate(root, "P1", "R1")
        panel = reopen(root, "P1")
        for package, release, floor in [
            ("P1", "R2", 1), ("P2", "R2", 1), ("P2", "R1", 1),
            ("P2", "R2", 1), ("P2", "R1", 2),
        ]:
            try:
                activate(root, package, release, state_floor=floor)
                result = "activated"
            except ValueError as error:
                result = str(error)
            print(package, release, result, "->", *reopen(root, package))
            if package == "P2" and panel and result == "activated":
                print("old panel ->", *panel)
                panel = None


if __name__ == "__main__":
    rehearse()
