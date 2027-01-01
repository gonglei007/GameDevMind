"""构建技能资源包。预览默认不写入，--out 只用于指定生成物。"""
import argparse
import json
import os
import re
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from acceptance import accept, verify_ui
from assets import check, ordered, review, text


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result, f"duplicate field: {key}")
        result[key] = value
    return result


def parse(data):
    doc = json.loads(data, object_pairs_hook=unique_keys)
    check(isinstance(doc, dict), "expected object")
    return doc


def validate(doc):
    rows = ordered(doc.get("assets"))
    for row in rows:
        review(row)
    verify_ui(doc.get("transitions"))
    rule = next((row["data"] for row in rows if row["id"] == "skill"), "")
    match = re.fullmatch(r"cost=([1-9][0-9]*)", rule)
    check(match, "missing or invalid skill cost")
    accept(doc.get("version"), doc.get("records"), int(match[1]))
    return rows


def compile_pack(doc):
    rows = validate(doc)
    payload = {"format": 1, "version": doc["version"], "transitions": doc["transitions"],
               "assets": [{"id": row["id"], "name": row["name"], "data": row["data"],
                           "deps": sorted(row["deps"])} for row in rows]}
    return (json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")


def load(read_bytes, version):
    """注入无参数读取函数。内存和文件都走同一个解析器。"""
    doc = parse(read_bytes())
    check(type(doc.get("format")) is int and doc["format"] == 1, "unsupported format")
    check(text(version) and doc.get("version") == version, "wrong version")
    verify_ui(doc.get("transitions"))
    items = {r["id"]: r["data"] for r in ordered(doc.get("assets"))}
    check("skill" in items, "missing skill root")
    return items


def publish(source, output=None):
    check(output is None or source.resolve() != output.resolve(), "cannot replace source")
    doc = parse(source.read_bytes())
    data = compile_pack(doc)
    items = load(lambda: data, doc["version"])
    if output is not None:
        f = NamedTemporaryFile(dir=output.parent, delete=False)
        temp = Path(f.name)
        try:
            with f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp, output)
        finally:
            temp.unlink(missing_ok=True)
    return list(items)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    try:
        keys = publish(args.source, args.out)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    print("published" if args.out else "preview", *keys)
    return 0


if __name__ == "__main__":
    sys.exit(main())
