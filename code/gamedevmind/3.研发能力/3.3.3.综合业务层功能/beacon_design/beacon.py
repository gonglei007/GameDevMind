"""雾港点灯。D 直航，L 绕路点灯。按明示的航段顺序结算。"""
import argparse
from dataclasses import dataclass, replace
from itertools import product
import json
from pathlib import Path


@dataclass(frozen=True)
class Route:
    fuel: int
    stops: tuple  # (唯一标识, 点灯总油耗, 灯分)
    goal: int

    def __post_init__(self):
        if not 1 <= len(self.stops) <= 10:
            raise ValueError("small maps only")
        if type(self.fuel) is not int or self.fuel < len(self.stops):
            raise ValueError("port unreachable")
        if type(self.goal) is not int or self.goal < 1:
            raise ValueError("invalid goal")
        seen = set()
        for key, cost, points in self.stops:
            if not isinstance(key, str) or not key.strip() or key in seen:
                raise ValueError("invalid stop ID")
            seen.add(key)
            if type(cost) is not int or cost < 2 or type(points) is not int or points < 1:
                raise ValueError("invalid lamp")


WEST, REEF, EAST = ("西堤", 2, 2), ("暗礁", 3, 4), ("东堤", 2, 3)
BAY = Route(5, (WEST, REEF, EAST), 5)
MAPS = {"dock": Route(3, (WEST, EAST), 3),
        "bay": BAY, "cape": Route(5, (REEF, WEST, EAST), 5)}


def voyage(route, keys):
    """重放前缀。非法指令拒绝，已经走完一段但油耗尽则搁浅。"""
    oil, bank, steps = route.fuel, 0, []
    for i, action in enumerate(keys):
        if i >= len(route.stops) or not oil or action not in ("D", "L"):
            raise ValueError("invalid or extra action")
        name, cost, points = route.stops[i]
        if action == "D":
            cost, points = 1, 0
        if cost > oil:
            raise ValueError("not enough fuel")
        oil -= cost
        bank += points
        reserve = len(route.stops) - i - 1
        steps.append(dict(stop=name, action=action, oil=oil, bank=bank, reserve=reserve))
    status = "home" if len(keys) == len(route.stops) else "sunk" if oil == 0 else "sailing"
    return dict(status=status, fuel=oil, bank=bank, score=bank if status == "home" else 0, steps=steps)


def solve(route):
    """仅枚举能返港的完整路线。用总成本筛选，再用逐步结算核对。"""
    scores = {}
    for plan in product("DL", repeat=len(route.stops)):
        total = sum(cost if a == "L" else 1 for a, (_, cost, _) in zip(plan, route.stops))
        if total <= route.fuel:
            keys = "".join(plan)
            scores[keys] = voyage(route, keys)["score"]
    best = max(scores.values())
    return dict(scores=scores, best=best, winners=[k for k, v in scores.items() if v == best],
                reachable=best >= route.goal)


def tuned(points):
    return replace(BAY, stops=(WEST, ("暗礁", 3, points), EAST))


def trial(rows):
    """每行一人，两张地图各取首试。退出明确记作 quit，缺失记录拒绝汇总。"""
    seen = set()
    home = reached = 0
    for player, first, transfer in rows:
        if not player or player in seen:
            raise ValueError("one row per participant")
        seen.add(player)
        for name, keys in (("bay", first), ("cape", transfer)):
            if keys == "quit":
                continue
            if not keys:
                raise ValueError("missing result")
            result = voyage(MAPS[name], keys)
            if result["status"] == "sailing":
                raise ValueError("incomplete result")
            if name == "bay":
                home += result["status"] == "home"
            else:
                reached += result["score"] >= MAPS[name].goal
    if not seen:
        raise ValueError("empty group")
    return dict(players=len(seen), bay_home=home, cape_goal=reached)


def replay():
    # 两组独立的构造记录，演示为何需要在另一关撤掉提示。
    a = [("a1", "LDL", "DLL"), ("a2", "DLD", "DLL"), ("a3", "LL", "LDD"),
         ("a4", "LL", "quit"), ("a5", "DDD", "DDD"), ("a6", "quit", "quit")]
    b = [("b1", "LDL", "DLL"), ("b2", "DLD", "DLL"), ("b3", "DDD", "LDD"),
         ("b4", "DDL", "DDD"), ("b5", "LDD", "quit"), ("b6", "LL", "quit")]
    return dict(maps={name: solve(r) for name, r in MAPS.items()},
                sweep={str(p): solve(tuned(p))["winners"] for p in (4, 5, 6)},
                stranded=voyage(BAY, "LL"), trials={"A": trial(a), "B": trial(b)})


def play(route, hints, ask=input):
    keys = ""
    print(f"目标 {route.goal} 分并返港。直航 D 消耗 1，点灯 L 费用见下，Q 退出。")
    print(" / ".join(f"{name} {cost}油 {points}分" for name, cost, points in route.stops))
    while True:
        result = voyage(route, keys)
        if result["status"] != "sailing":
            print("返港" if result["status"] == "home" else "搁浅",
                  keys, "结算", result["score"], "达标" if result["score"] >= route.goal else "未达标")
            return result
        name, cost, _ = route.stops[len(keys)]
        oil = result["fuel"]
        print(name, "余油", oil, "暂存", result["bank"])
        if hints:
            reserve = len(route.stops) - len(keys) - 1
            print("点灯后余油", oil - cost if cost <= oil else "不足以点灯", "后续至少需要", reserve)
        action = ask("D / L / Q > ").strip().upper()
        if action == "Q":
            return None
        if action not in ("D", "L") or (action == "L" and cost > oil):
            print("请检查输入与余油，本段未前进。")
            continue
        keys += action


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--play", choices=MAPS)
    mode.add_argument("--out", type=Path)
    parser.add_argument("--hint", action="store_true")
    args = parser.parse_args()
    if args.play:
        play(MAPS[args.play], args.hint)
    else:
        text = json.dumps(replay(), ensure_ascii=False, indent=2)
        if args.out:
            with args.out.open("x", encoding="utf-8") as stream:
                stream.write(text + "\n")
        print(text)
