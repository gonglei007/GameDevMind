#!/usr/bin/env python3
"""三行表头，所有字段必填。先验证完整快照，再替换单份 JSON。"""
import json
import math
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from openpyxl import load_workbook


def parse_type(value, kind):
    if value is None or not str(value).strip():
        raise ValueError("必填值为空")
    text = str(value).strip()
    if kind == "string":
        return text
    if kind == "bool":
        values = {"true": True, "false": False, "1": True, "0": False,
                  "yes": True, "no": False, "y": True, "n": False}
        if text.lower() in values:
            return values[text.lower()]
    if kind == "int" or kind.startswith("ref:"):
        if re.fullmatch(r"[+-]?[0-9]+", text):
            return int(text)
    if kind == "float":
        number = float(text)
        if math.isfinite(number):
            return number
    raise ValueError(f"无法转换为 {kind}")


def _records(ws, id_field):
    rows = ws.iter_rows()
    header = next(rows, ())
    names = []
    for col, cell in enumerate(header, 1):
        key = str(cell.value or "").strip()
        if not key or key in names or cell.data_type == "f":
            raise ValueError(f"{ws.title} 第1行 第{col}列 字段名为空、重复或为公式 {key}")
        names.append(key)
    if id_field not in names:
        raise ValueError(f"{ws.title} 第1行 缺少主键 {id_field}")
    kinds = [str(c.value or "").strip() for c in next(rows, ())]
    if len(kinds) != len(names):
        raise ValueError(f"{ws.title} 第2行 缺少字段类型")
    for name, kind in zip(names, kinds):
        if kind not in ("int", "string", "float", "bool") and not re.fullmatch(r"ref:\S.*", kind):
            raise ValueError(f"{ws.title} 第2行 {name} 未知类型 {kind}")
        if name == id_field and kind not in ("int", "string"):
            raise ValueError(f"{ws.title} 第2行 主键必须是 int 或 string")
    next(rows, None)  # 第三行是字段注释
    seen, data, references = {}, [], []
    for n, row in enumerate(rows, 4):
        if all(c.value is None for c in row):
            continue
        record = {}
        for key, kind, cell in zip(names, kinds, row):
            try:
                if cell.data_type in ("f", "e"):
                    raise ValueError("不支持公式或错误单元格")
                record[key] = parse_type(cell.value, kind)
            except ValueError as exc:
                raise ValueError(f"{ws.title} 第{n}行 {key} {exc}") from exc
            if kind.startswith("ref:"):
                references.append((n, key, kind[4:], str(record[key])))
        ident = str(record[id_field])
        if ident in seen:
            raise ValueError(f"{ws.title} 第{n}行 {id_field} 重复 ID {ident}，首次在第{seen[ident]}行")
        seen[ident] = n
        data.append(record)
    if not data:
        raise ValueError(f"{ws.title} 第4行起没有数据，拒绝发布空表")
    return data, references


def excel_to_json(xlsx_path, sheet_name=None, id_field="id"):
    book = load_workbook(xlsx_path, data_only=False)
    try:
        sheet = book[sheet_name] if sheet_name else book.active
        data, refs = _records(sheet, id_field)
        # 只装入本次根表可达的工作表。先缓存再查引用，允许自引用和环。
        tables = {sheet.title: {str(r[id_field]) for r in data}}
        pending = [(sheet.title, refs)]
        while pending:
            source, refs = pending.pop()
            for n, key, target, value in refs:
                if target not in book.sheetnames:
                    raise ValueError(f"{source} 第{n}行 {key} 缺少引用表 {target}")
                if target not in tables:
                    other, more = _records(book[target], "id")
                    tables[target] = {str(r["id"]) for r in other}
                    pending.append((target, more))
                if value not in tables[target]:
                    raise ValueError(f"{source} 第{n}行 {key} 引用不存在 {target}.{value}")
        return data
    finally:
        book.close()


def export(xlsx: Path, out_json: Path, id_field="id", *, sheet_name=None):
    xlsx, out_json = Path(xlsx), Path(out_json)
    if xlsx.resolve() == out_json.resolve():
        raise ValueError("输入和输出路径必须不同")
    data = excel_to_json(xlsx, sheet_name, id_field)
    indexed = {str(row[id_field]): row for row in data}
    payload = json.dumps(indexed, ensure_ascii=False, indent=2, allow_nan=False)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    tmp = NamedTemporaryFile(mode="w", encoding="utf-8", dir=out_json.parent,
                             prefix=f".{out_json.name}.", delete=False)
    try:
        with tmp:
            tmp.write(payload)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp.name, out_json)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return len(indexed)


if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    target = base / "output" / "hero_config.json"
    count = export(base / "sample" / "hero_config.xlsx", target)
    print(f"导出 {count} 条 → {target}")
