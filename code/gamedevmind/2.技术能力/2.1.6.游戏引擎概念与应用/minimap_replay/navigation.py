"""小地图演练。成本表中缺失的格子不可通行，坐标为整数。"""
from collections import defaultdict
from dataclasses import dataclass
from heapq import heappop, heappush
from math import floor, isfinite


class Grid:
    def __init__(self, size=4):
        if size <= 0:
            raise ValueError("cell size")
        self.size = size
        self.points = {}
        self.cells = defaultdict(set)

    def cell(self, p):
        return tuple(floor(v / self.size) for v in p)

    def remove(self, key):
        if key in self.points:
            cell = self.cell(self.points.pop(key))
            self.cells[cell].remove(key)
            if not self.cells[cell]:
                del self.cells[cell]

    def move(self, key, point):
        cell = self.cell(point)
        self.remove(key)
        self.points[key] = point
        self.cells[cell].add(key)

    def nearby(self, x, y, radius):
        if radius < 0:
            raise ValueError("radius")
        left, top = self.cell((x - radius, y - radius))
        right, bottom = self.cell((x + radius, y + radius))
        found = set()
        for i in range(left, right + 1):
            for j in range(top, bottom + 1):
                for key in self.cells.get((i, j), ()):
                    px, py = self.points[key]
                    if (px - x)**2 + (py - y)**2 <= radius**2:
                        found.add(key)
        return found


def route(costs, start, goal):
    """Dijkstra，按进入格子的成本计费，起点免费。"""
    if any(type(c) is not int or c < 0 for c in costs.values()):
        raise ValueError("nonnegative integer costs required")
    if start not in costs or goal not in costs:
        return None
    queue, best, parent = [(0, start)], {start: 0}, {start: None}
    while queue:
        total, p = heappop(queue)
        if total != best[p]:
            continue
        if p == goal:
            path = []
            while p is not None:
                path.append(p)
                p = parent[p]
            return total, path[::-1]
        x, y = p
        for q in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if q in costs and total + costs[q] < best.get(q, float("inf")):
                best[q] = total + costs[q]
                parent[q] = p
                heappush(queue, (best[q], q))
    return None


@dataclass(frozen=True)
class View:
    # 地图、控件均以左上角为原点，向右、向下为正
    cols: int
    rows: int
    width: int
    height: int

    def __post_init__(self):
        if any(type(n) is not int or n <= 0 for n in vars(self).values()):
            raise ValueError("positive dimensions required")

    def fit(self):
        scale = min(self.width / self.cols, self.height / self.rows)
        return scale, (self.width-self.cols*scale)/2, (self.height-self.rows*scale)/2

    def center(self, p):
        x, y = p
        if not (0 <= x < self.cols and 0 <= y < self.rows):
            raise ValueError("outside map")
        s, dx, dy = self.fit()
        return dx + (x+.5)*s, dy + (y+.5)*s

    def pick(self, pixel):
        s, dx, dy = self.fit()
        x, y = pixel
        u, v = (x-dx)/s, (y-dy)/s
        if 0 <= u < self.cols and 0 <= v < self.rows:
            return floor(u), floor(v)
        return None


def evaluate(training_sessions, samples, threshold=.5):
    """样本为 (会话, 帧, 人工受阻标注, 模型分数)。只复核离线预测。"""
    if not samples or not 0 <= threshold <= 1:
        raise ValueError("missing samples or invalid threshold")
    counts = dict(tp=0, fp=0, fn=0, tn=0)
    seen = set()
    for session, frame, blocked, score in samples:
        if not session or session in training_sessions or (session, frame) in seen:
            raise ValueError("session overlap or repeated frame")
        if type(blocked) is not bool or not isfinite(score) or not 0 <= score <= 1:
            raise ValueError("invalid label or score")
        seen.add((session, frame))
        predicted = score >= threshold
        counts[("t" if predicted == blocked else "f") + ("p" if predicted else "n")] += 1
    return counts


def compact(path):
    """仅合并方向完全相同的四邻接步，保留折返。"""
    if not path:
        return []
    result, previous = [path[0]], None
    for a, b in zip(path, path[1:]):
        step = b[0] - a[0], b[1] - a[1]
        if step not in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            raise ValueError("not a single step")
        if previous == step:
            result[-1] = b
        else:
            result.append(b)
        previous = step
    return result


def expand(points):
    path = list(points[:1])
    for (x, y), (tx, ty) in zip(points, points[1:]):
        if (x == tx) == (y == ty):
            raise ValueError("expected a nonempty straight segment")
        dx, dy = (tx > x) - (tx < x), (ty > y) - (ty < y)
        for _ in range(abs(tx-x) + abs(ty-y)):
            x, y = x + dx, y + dy
            path.append((x, y))
    return path
