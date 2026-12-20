"""教学清单。data 是内嵌文本载荷，name 是逻辑名称，引用始终使用 id。"""
from copy import deepcopy
import re


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def index(rows):
    check(isinstance(rows, list) and rows, "empty assets")
    result, names = {}, set()
    for row in rows:
        check(isinstance(row, dict), "invalid asset")
        key, name, deps = row.get("id"), row.get("name"), row.get("deps")
        check(text(key) and key not in result, f"bad or duplicate id: {key}")
        check(text(name) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name)
              and name.casefold() not in names, f"name conflict: {name}")
        check(text(row.get("data")), f"empty data: {key}")
        check(isinstance(deps, list) and all(map(text, deps)) and len(set(deps)) == len(deps),
              f"invalid dependencies: {key}")
        result[key] = row
        names.add(name.casefold())
    return result


def ordered(rows):
    items = index(rows)
    active, done = set(), {}

    def visit(key):
        check(key not in active, f"cycle: {key}")
        if key in done:
            return
        active.add(key)
        for dep in sorted(items[key]["deps"]):
            check(dep in items, f"missing: {key} -> {dep}")
            visit(dep)
        active.remove(key)
        done[key] = items[key]

    for key in sorted(items):
        visit(key)
    return list(done.values())


def review(row):
    origin = row.get("origin")
    if origin == "team":
        return
    record = row.get("review")
    check(origin == "candidate" and text(row.get("source")) and isinstance(record, dict)
          and text(record.get("by")) and record.get("decision") == "accept"
          and record.get("source") == row["source"] and record.get("data") == row["data"],
          f"review required: {row['id']}")


def preview(rows, changes):
    """改副本后统一检查最终名称，允许互换，返回可应用于该副本的逆映射。"""
    before = index(rows)
    check(changes.keys() <= before.keys(), "unknown rename id")
    candidate = deepcopy(rows)
    for row in candidate:
        if row["id"] in changes:
            row["name"] = changes[row["id"]]
    ordered(candidate)
    return candidate, {key: before[key]["name"] for key in changes}


def isolate(rows, root):
    """按现存引用裁剪。保留悬空边，供接手人复现同一报错。"""
    items = index(rows)
    check(root in items, "unknown root")
    todo, found = [root], set()
    while todo:
        key = todo.pop()
        if key in items and key not in found:
            found.add(key)
            todo.extend(items[key]["deps"])
    return [deepcopy(items[k]) for k in sorted(found)]


def affected(before, after):
    old, new = index(before), index(after)
    consumers = {}
    for row in before + after:
        for dep in row["deps"]:
            consumers.setdefault(dep, set()).add(row["id"])
    changed = {key for key in old.keys() | new.keys() if old.get(key) != new.get(key)}
    queue = list(changed)
    while queue:
        for key in consumers.get(queue.pop(), set()):
            if key not in changed:
                changed.add(key)
                queue.append(key)
    return sorted(changed)
