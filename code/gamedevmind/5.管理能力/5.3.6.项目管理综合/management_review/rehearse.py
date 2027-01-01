"""Reproduce the example from clean copies, without reading a production database."""
from contextlib import closing
from datetime import date, datetime, timezone
import json
import os
import platform
import shutil
import sqlite3
import tempfile
from pathlib import Path

from review import ROOT, check, load, require

DAY = date(2026, 12, 25)
CANDIDATE = ROOT / "candidate.sql"
# One change per article. Check the *specific* reason for rejection.
CONTROLS = {
    "failure": ("里程碑验收表", "失败分支", "未测", "缺少失败路径"),
    "retry": ("里程碑验收表", "重试入口", "失败", "重试未验收"),
    "dependency": ("项目风险清单", "下游复核", "未测", "下游未复核"),
    "choice": ("技术选型评审表", "独立复核人", "后端甲", "选型自审"),
    "blocker": ("版本发布检查表", "未清阻断数", "1", "仍有阻断项"),
    "debt": ("技术债务登记表", "复查日", "2026-12-24", "债务到期"),
    "milestone": ("里程碑验收表", "构建", "1.4.1-rc1", "验收范围不符"),
    "artifact": ("版本发布检查表", "制品摘要", "0" * 64, "制品不符"),
    "capacity": ("项目风险清单", "新增回归人日", "3", "测试容量不足"),
    "handover": ("技术负责人交接清单", "接班回执", "待接收", "尚未接班"),
    "incident": ("事故复盘模板", "行动负责人", "待定", "缺少行动负责人"),
    "window": ("项目风险清单", "关键路径天数", "5", "超出发布窗口"),
}


def replay(index):
    # Only the checked-in fixture is executed. The reviewer CLI never executes the supplied artifact.
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE claims(role INT NOT NULL, event INT NOT NULL, request TEXT NOT NULL, coins INT)")
        db.execute(index)
        for role, event, request in [(7, 17, "r1"), (7, 17, "r2"), (8, 17, "r3"), (7, 18, "r4")]:
            db.execute("INSERT INTO claims VALUES(?, ?, ?, 10) ON CONFLICT DO NOTHING", (role, event, request))
        rows = db.execute("SELECT role, event, count(*), sum(coins) FROM claims GROUP BY role, event ORDER BY role, event")
        return [list(row) for row in rows]


def run():
    load(ROOT / "templates", blank=True)
    example = load(ROOT / "example")
    digest = check(example, CANDIDATE, DAY)
    before = replay("CREATE UNIQUE INDEX old_key ON claims(request)")
    after = replay(CANDIDATE.read_text(encoding="utf-8"))
    others = [[7, 18, 1, 10], [8, 17, 1, 10]]
    require(before == [[7, 17, 2, 20], *others] and after == [[7, 17, 1, 10], *others], "账本对照失败")
    choice = example["技术选型评审表"]
    require(choice["选定方案"] == "乙" and choice["预期入账次数"] == str(after[0][2]), "选型与实验冲突")
    outcomes = {}
    with tempfile.TemporaryDirectory() as temp:
        copy = Path(temp) / "example"
        shutil.copytree(ROOT / "example", copy)
        for stage, (title, field, wrong, expected) in CONTROLS.items():
            path = copy / (title + ".md")
            original = path.read_text(encoding="utf-8")
            row = f"| {field} | {example[title][field]} |"
            require(original.count(row) == 1, "无法唯一定位 " + row)
            path.write_text(original.replace(row, f"| {field} | {wrong} |"), encoding="utf-8")
            try:
                check(load(copy), CANDIDATE, DAY)
            except ValueError as exc:
                require(str(exc) == expected, f"{stage} 阻断原因错误 {exc}")
                reason = str(exc)
            else:
                raise ValueError(f"{stage} 未被阻断")
            path.write_text(original, encoding="utf-8")
            require(check(load(copy), CANDIDATE, DAY) == digest, "修复后制品不符")
            outcomes[stage] = {"rejected": reason, "rechecked": True}
    return {"revision": os.environ.get("LAB_REVISION", "working-tree"),
            "utc": datetime.now(timezone.utc).isoformat(), "on": DAY.isoformat(),
            "system": platform.system(), "python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
            "forms": sorted(example), "artifact": digest, "before": before, "after": after, "controls": outcomes}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
