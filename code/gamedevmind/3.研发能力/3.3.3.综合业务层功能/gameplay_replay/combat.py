"""固定步战斗规则。渲染事件与命中、奖励相互独立。"""
from math import isfinite, sqrt


def choose(current, costs, margin=2):
    """输入为当步可见候选及整数路径代价，None 表示不可达。"""
    valid = {key: value for key, value in costs.items() if value is not None}
    if type(margin) is not int or margin < 0 or any(
            type(cost) is not int or cost < 0 for cost in valid.values()):
        raise ValueError("invalid path cost")
    if not valid:
        return None
    best = min(valid, key=lambda key: (valid[key], key))
    if current in valid and valid[current] - valid[best] <= margin:
        return current
    return best


def resolve(events, mana):
    """从可行动状态出发，每个逻辑步只提交一次，返回动作、剩余法力和位移格数。"""
    flags = set(events)
    if type(mana) is not int or mana < 0 or flags - {"dead", "hit", "cast", "move"}:
        raise ValueError("invalid action input")
    for flag in ("dead", "hit"):
        if flag in flags:
            return flag, mana, 0
    if "cast" in flags and mana >= 3:
        return "cast", mana - 3, 0
    if "move" in flags:
        return "move", mana, 1
    return "idle", mana, 0


class Effect:
    """每次播放仅一次第 4 帧标记。动画采样不修改战斗数值。"""
    def __init__(self):
        self.token = None
        self.active = False
        self.starts = self.stops = 0

    def play(self):
        self.cancel()
        self.token = object()
        self.frame = 0
        return self.token

    def sample(self, token, frame):
        if token is None or token is not self.token or frame <= self.frame:
            return
        if self.frame < 4 <= frame:
            self.starts += 1
            self.active = True
        self.frame = frame

    def cancel(self):
        if self.active:
            self.stops += 1
        self.active = False
        self.token = None


def contact(start, end, center, radius):
    """二维点沿线段扫静止圆，返回最早接触比例 [0, 1]，无交点返回 None。"""
    x, y = start
    u, v = end
    cx, cy = center
    if radius < 0 or not all(map(isfinite, (x, y, u, v, cx, cy, radius))):
        raise ValueError("invalid circle or segment")
    dx, dy = u - x, v - y
    x, y = x - cx, y - cy
    a = dx * dx + dy * dy
    b = x * dx + y * dy
    c = x * x + y * y - radius * radius
    if c <= 0:
        return 0.0
    disc = b * b - a * c
    if a == 0 or b >= 0 or disc < 0:
        return None
    t = c / (-b + sqrt(disc))
    return t if t <= 1 else None


def first_hit(start, end, targets):
    hits = ((contact(start, end, center, radius), key)
            for key, (center, radius) in targets.items())
    return min(((t, key) for t, key in hits if t is not None), default=None)
