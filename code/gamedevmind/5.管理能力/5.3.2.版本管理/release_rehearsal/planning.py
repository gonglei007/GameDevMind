"""发布演练规则。容量按人日，工期按工作日，等待按同一时间轴的小时。"""
from collections import defaultdict


def require(ok, message):
    if not ok:
        raise ValueError(message)


def named(x):
    return isinstance(x, str) and bool(x.strip())


def count(x):
    return type(x) is int and x >= 0


def debt_status(owner, due, today, manual_hours, *, retired=False, regression=False):
    require(named(owner) and all(map(count, (due, today, manual_hours))), "invalid debt")
    require(type(retired) is bool and type(regression) is bool, "invalid evidence")
    if retired and regression and manual_hours == 0:
        return "closed"
    if today >= due or manual_hours >= 4:
        return "review"
    return "track"


def milestone(build, rows):
    """本次小范围活动封测约定。提交人不能代替独立复核人。"""
    required = {"play", "reconnect", "reward", "stop"}
    require(named(build), "missing build")
    seen = set()
    for case, version, author, reviewer, passed in rows:
        require(case in required and case not in seen, "unknown or duplicate case")
        require(version == build and passed is True, f"unverified: {case}")
        require(named(author) and named(reviewer) and author.strip() != reviewer.strip(),
                "missing independent reviewer")
        seen.add(case)
    require(seen == required, "missing cases")
    return "evidence complete"


def remaining(capacity, tasks, selected):
    """任务表值为（各岗位人日，前置任务）。保留修复与回归两项。"""
    require(capacity and all(named(k) and count(v) for k, v in capacity.items()), "capacity")
    require(len(selected) == len(set(selected)) and {"fix", "verify"} <= set(selected), "scope")
    left = capacity.copy()
    for task in selected:
        require(task in tasks, "unknown task")
        cost, deps = tasks[task]
        require(cost and set(deps) <= set(selected), "missing prerequisite")
        for role, days in cost.items():
            require(role in left and count(days), "bad estimate")
            left[role] -= days
    # 即使人日足够，循环依赖也不可排入。
    schedule({key: (1, tasks[key][1]) for key in selected})
    return left


def owners(rows, available):
    """每个动作有一个决策人、执行人和独立复核人。"""
    required = {"pause", "patch", "reopen"}
    assignments = {}
    for action, decide, execute, check in rows:
        require(action in required and action not in assignments, "ambiguous action")
        require(all(named(person) and person == person.strip() and person in available
                    for person in (decide, execute, check)), "unavailable")
        require(check not in (execute, decide), "review conflict")
        assignments[action] = decide
    require(set(assignments) == required, "unassigned")
    return assignments


def waiting(now, rows):
    """同一依赖下汇总工单数和最老等待。重复记录不能重复累计。"""
    require(count(now), "bad time")
    groups = defaultdict(list)
    seen = set()
    for ticket, cause, start, resolved in rows:
        require(named(ticket) and ticket not in seen and named(cause), "bad ticket")
        require(count(start) and start <= now and type(resolved) is bool, "bad status")
        seen.add(ticket)
        if not resolved:
            groups[cause].append(now - start)
    return {cause: (len(ages), max(ages)) for cause, ages in sorted(groups.items())}


def schedule(tasks):
    """无限并行假设下，从零时刻到最后结束节点的最长路径。"""
    require(tasks, "empty schedule")
    active, done = set(), {}

    def finish(key):
        require(key in tasks and named(key), "missing task")
        require(key not in active, "dependency cycle")
        if key in done:
            return done[key]
        days, deps = tasks[key]
        require(count(days) and isinstance(deps, (tuple, list)), "invalid task")
        active.add(key)
        duration, chain = max((finish(dep) for dep in deps), default=(0, ()))
        active.remove(key)
        done[key] = duration + days, chain + (key,)
        return done[key]

    return max(finish(key) for key in tasks)
