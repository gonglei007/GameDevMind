"""演练用的资产、访问与文件记录。时间均为带时区的时间点。"""
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sys

EAST = timezone(timedelta(hours=8))


def instant(value):
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("timezone required")
    return value


def named(value):
    return isinstance(value, str) and bool(value.strip())


def inventory(rows, root, until):
    """以资源失效瞬间作为不可用区间的起点，until 为要求覆盖到的最后一个检查点。"""
    instant(until)
    issues, seen = [], set()
    todo = [root]
    while todo:
        key = todo.pop()
        if key in seen:
            continue
        seen.add(key)
        if key not in rows:
            issues.append((key, "missing"))
            continue
        owner, expires, deps = rows[key]
        if not named(owner):
            issues.append((key, "owner"))
        if expires is None or instant(expires) <= until:
            issues.append((key, "expiry"))
        todo.extend(deps)
    return sorted(issues)


def authorize(role, zone, action, now, exception=None):
    """角色和例外均来自服务端构造的审批样本。返回可用于核对的判定记录。"""
    instant(now)
    result = "deny"
    if (role, zone, action) == ("ops-east", "east", "read"):
        result = "standard"
    elif exception is not None:
        who, where, start, end, ticket, approver = exception
        if ((who, where, action) == ("support", "east", "read")
                and (role, zone) == (who, where) and named(ticket)
                and approver == "duty-lead" and instant(start) <= now < instant(end)):
            result = "temporary"
    return role, zone, action, result


def log_probe(directory):
    """仅在本次新建的目录执行。Linux 上实测文件改名后原描述符的去向。"""
    folder = Path(directory) / "probe"
    folder.mkdir()
    current, rotated = folder / "event.log", folder / "event.log.1"
    linux = sys.platform.startswith("linux")
    with current.open("xb") as stream:
        stream.write(b"x" * 1024)
        stream.flush()
        initial = os.fstat(stream.fileno())
        if linux:
            current.rename(rotated)
            current.touch(exist_ok=False)
            link = Path("/proc/self/fd") / str(stream.fileno())
            if not link.samefile(rotated):
                raise RuntimeError("unexpected descriptor target")
        stream.write(b"y" * 4096)
        stream.flush()
        final = os.fstat(stream.fileno())
        same = os.path.samestat(initial, final)
    if not linux:
        current.rename(rotated)
        current.touch(exist_ok=False)
    before = current.stat().st_size
    with current.open("ab") as reopened:
        reopened.write(b"z" * 128)
    return ("open-rename" if linux else "close-rename", same, final.st_size - initial.st_size,
            rotated.stat().st_size, before, current.stat().st_size)
