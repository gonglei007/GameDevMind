"""双人副本回队排期。工期、资源与评审记录均为教学输入。"""
from dataclasses import dataclass, replace
from itertools import permutations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "5.3.2.版本管理/release_rehearsal"))
from planning import schedule


CHECKS = ("ui_test", "state_test")
REQUIRED = ("return", "expired", "finished", "repeat")
WINDOW = 9


def tasks(animation=False, delay=0):
    """依赖指向前置任务。delay 仅表示服务端交件额外等待的整工作日。"""
    if type(animation) is not bool or type(delay) is not int or delay < 0:
        raise ValueError("invalid scenario")
    graph = {
        "rules": (1, ()),
        "client": (2, ("rules",)),
        "server": (3 + delay, ("rules",)),
        "ui_test": (2, ("client",)),
        "state_test": (2, ("server",)),
        "joint": (1, CHECKS),
        "review": (1, ("joint",)),
    }
    if animation:
        graph["animation"] = (2, ("client",))
        graph["ui_test"] = (2, ("animation",))
    return graph


def schedules(graph, testers=1):
    """只枚举两项专项测试的顺序。其他依赖已固定，任务不可中断。"""
    if type(testers) is not int or testers not in (1, 2):
        raise ValueError("expected one or two testers")
    if testers == 2:
        return {"parallel": schedule(graph)}
    choices = {}
    for first, second in permutations(CHECKS):
        ordered = graph.copy()
        days, deps = ordered[second]
        ordered[second] = (days, deps + (first,))
        choices[first] = schedule(ordered)
    return choices


@dataclass(frozen=True)
class Candidate:
    requirement: str
    build: str
    protocol: str
    config: str


@dataclass(frozen=True)
class Record:
    case: str
    candidate: Candidate
    author: str
    reviewer: str
    passed: bool


def complete(candidate):
    return isinstance(candidate, Candidate) and all(
        isinstance(x, str) and x.strip() for x in vars(candidate).values()
    )


def review(candidate, records):
    """排期与材料分开判断。材料符合约定不代表已验证实际游戏。"""
    if not complete(candidate):
        raise ValueError("incomplete candidate")
    seen = set()
    for row in records:
        if row.case not in REQUIRED or row.case in seen:
            return "invalid-case"
        if row.candidate != candidate:
            return "stale"
        if (not all(isinstance(x, str) and x.strip() for x in (row.author, row.reviewer))
                or row.author.strip() == row.reviewer.strip()):
            return "needs-reviewer"
        if row.passed is not True:
            return "failed:" + row.case
        seen.add(row.case)
    return "ready-for-review" if seen == set(REQUIRED) else "missing"


def run():
    for name, animation, delay, testers in (
        ("base", False, 0, 1), ("animation", True, 0, 1), ("extra-qa", True, 0, 2),
        ("late-1", False, 1, 1), ("late-2", False, 2, 1),
    ):
        graph = tasks(animation, delay)
        finishes = {first: days for first, (days, _) in schedules(graph, testers).items()}
        best = min(finishes.values())
        print(name, "lower", schedule(graph)[0], finishes, "margin", WINDOW - best)
    target = Candidate("R17-v1", "rc2", "p3", "c8")
    rows = [Record(case, target, "qa", "lead", True) for case in REQUIRED]
    old = replace(rows[0], candidate=replace(target, config="c7"))
    print("evidence", review(target, [old, *rows[1:]]), review(target, rows))


if __name__ == "__main__":
    run()
