"""Reconstruct the scripted wall, occlusion geometry and camera recovery from the Player archive."""
from hashlib import sha256
import json
import math
from pathlib import Path
import re

from receipt_evidence import timestamp

RAW = Path("docs/工程实践/验证记录/Unity-Motion.json")
GUIDE = Path("docs/工程专题/Unity角色碰撞与镜头恢复实测.md")
CHART = Path("images/benchmarks/motion-recovery.svg")
STEP = "Verify character collisions and camera recovery in D3D11"
SCOPE = "角色碰撞与镜头恢复"
TOPICS = {
    "2.1.2": ("motion-wall", "两轮顶墙与退离"),
    "3.3.1": ("motion-camera", "两轮共 240 次画面读回"),
    "3.3.2": ("motion-actor", "120 步移动与两次清场"),
}


def require(ok, message):
    if not ok:
        raise ValueError("角色与镜头 · " + message)


def replay(data):
    rows = data["samples"]
    require(len(rows) == 120 and data["cleanups"] == 2, "两轮采样或清场不完整")
    for index, r in enumerate(rows):
        cycle, step = divmod(index, 60)
        t = step + 1
        where = f"第 {cycle+1} 轮第 {t} 步"
        require(all(type(r[k]) is int for k in ("round", "tick", "rawBlue", "rawRed", "blue", "red"))
                and all(type(r[k]) in (float, int) and math.isfinite(r[k]) for k in ("x", "cameraX", "arm", "hit"))
                and type(r["side"]) is bool, where + "字段类型")
        require((r["round"], r["tick"]) == (cycle + 1, t), where + "顺序")
        x = r["x"]
        if t <= 20:
            expected_x = t / 10
        else:
            expected_x = rows[cycle*60 + 20]["x"] - max(0, min(8, t - 30)) / 10
        if 21 <= t <= 30:
            require(1.96 <= x <= 2.04, where + "穿墙或未到墙边")
        require(abs(x - expected_x) < (.04 if t == 20 else .003)
                and abs(x - r["cameraX"]) < .001, where + "移动或跟随")
        require(t == 20 or r["side"] == (21 <= t <= 30), where + "碰撞标志")
        # Independent prediction from the panel geometry. At the edge a ray misses the box.
        full, edge = 13 <= t <= 23, 27 <= t <= 31
        require(r["ray"] is full, where + "射线")
        if full or edge:
            hit = 1.85 if full else 1.90
            require(abs(r["hit"] - hit) < .025 and abs(r["arm"] - r["hit"] + .1) < .001, where + "球扫")
        else:
            arm = 4 if t == 1 else min(4, rows[index-1]["arm"] + .2)
            require(r["hit"] == -1 and abs(r["arm"] - arm) < .001, where + "恢复速度")
        # Analytical projection of the .6 x 1.6 marker. Permit rasterization rounding at both edges.
        scale = 48 * math.sqrt(3) / r["arm"]
        require(r["red"] == 0 and abs(r["blue"] - .96 * scale**2) < 180, where + "修正画面")
        raw = r["rawBlue"], r["rawRed"]
        if full:
            require(raw == (0, 9216), where + "完全遮挡对照")
        elif edge:
            require(0 < raw[0] < 450 and 3700 <= raw[1] <= 4200, where + "边缘遮挡对照")
        else:
            require(300 < raw[0] < 500 and raw[1] == 0, where + "无遮挡对照")
        if t >= 42:
            require(abs(r["arm"] - 4) <= .001, where + "没有恢复至初始距离")
        if cycle:
            other = rows[step]
            require(all(abs(other[k] - r[k]) < .002 for k in ("x", "hit", "arm")), where + "两轮轨迹不符")
    return rows


def table(rows):
    lines = ["| 步 | 角色 X | 侧碰 | 射线 | 球扫距离 | 镜头距离 | 原位蓝 / 红 | 修正后蓝 / 红 |",
             "|---:|---:|---|---|---:|---:|---:|---:|"]
    for t in (12, 13, 22, 26, 27, 31, 32, 38, 42, 60):
        r = rows[t - 1]
        hit = "—" if r["hit"] < 0 else f"{r['hit']:.3f}"
        lines.append(f"| {t} | {r['x']:.3f} | {'有' if r['side'] else '无'} | "
                     f"{'命中' if r['ray'] else '未中'} | {hit} | {r['arm']:.3f} | "
                     f"{r['rawBlue']} / {r['rawRed']} | {r['blue']} / {r['red']} |")
    return "\n".join(lines)


def chart(rows):
    def x(t):
        return 56 + (t-1)*10

    def line(k, color):
        points = " ".join(f"{x(t)},{232-42*r[k]:.2f}" for t, r in enumerate(rows[:60], 1))
        return f'<polyline fill="none" stroke="{color}" stroke-width="3" points="{points}"/>'

    blue, green = "#15569c", "#08755a"
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="680" height="302" viewBox="0 0 680 302">',
           '<title>第一轮 60 步的角色位置与相机距离</title>',
           '<rect width="680" height="302" rx="10" fill="#f7fafc"/>',
           '<g font-family="sans-serif" font-size="16" fill="#26394e">',
           f'<text x="56" y="29" fill="{blue}">━ 角色 X（米）</text>',
           f'<text x="262" y="29" fill="{green}">━ 镜头距离（米）</text>',
           '<text x="503" y="29" fill="#92401d">色带为遮挡区</text>']
    for a, b, name in ((13, 23, "正面"), (27, 31, "边缘")):
        svg += [f'<rect x="{x(a)-5}" y="47" width="{10*(b-a+1)}" height="185" fill="#ffe2ca"/>',
                f'<text x="{x((a+b)//2)}" text-anchor="middle" y="99" fill="#92401d">{name}</text>']
    for i in range(5):
        y = 232 - i*42
        svg += [f'<path d="M56 {y}H646" stroke="#c3d3df"/>', f'<text x="29" y="{y+5}">{i}</text>']
    for t in (1, 13, 21, 27, 32, 38, 42, 50, 60):
        svg.append(f'<text x="{x(t)}" y="257" text-anchor="middle">{t}</text>')
    svg += [line("x", blue), line("arm", green),
            '<text x="350" y="287" text-anchor="middle">脚本步序号</text>', '</g>', '</svg>']
    return "\n".join(svg) + "\n"


def verify(root, run, after, before):
    raw = (root / RAW).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == run["motion_sha256"], "摘要")
    data = json.loads(raw)
    require(data["revision"] == run["revision"] and data["graphics"] == "Direct3D11"
            and "Unity " + data["unity"] == run["version"] and re.fullmatch("[a-f0-9]{32}", data["run"]),
            "运行来源")
    require(timestamp(after) <= timestamp(data["startedUtc"]) < timestamp(data["finishedUtc"]) <= timestamp(before),
            "运行顺序")
    jobs = run["topics"]["4.3.3"]["jobs"]
    for key, (stage, _) in TOPICS.items():
        link = run["topics"].get(key, {})
        require(link.get("stage") == stage and link.get("jobs") == jobs and link.get("step") == STEP
                and link.get("scope") == SCOPE, key + " 作业步骤")
    rows = replay(data)
    guide = (root / GUIDE).read_text(encoding="utf-8-sig")
    base = f"https://github.com/{run['repository']}"
    for token in (table(rows), f"{base}/actions/runs/{run['run_id']}/job/{jobs[0]}",
                  f"{base}/blob/{run['revision']}/unity_project/Assets/FrameworkShowcase/MotionPlayer.cs",
                  f"{base}/blob/{run['revision']}/tools/ci/motion.py", CHART.name):
        require(token in guide, "专题表或来源不符")
    require((root / CHART).read_text(encoding="utf-8-sig") == chart(rows), "图与本轮数据不同")
    return rows


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Rebuild motion chart and table")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    data = json.loads((root / RAW).read_bytes())
    rows = replay(data)
    if args.write:
        guide = root / GUIDE
        text = guide.read_text(encoding="utf-8-sig")
        begin, end = "<!-- motion:start -->", "<!-- motion:end -->"
        require(text.count(begin) == text.count(end) == 1 and text.index(begin) < text.index(end), "表格标记")
        updated = text[:text.index(begin)+len(begin)] + "\n" + table(rows) + "\n" + text[text.index(end):]
        guide.write_bytes(updated.encode())
        (root / CHART).write_bytes(chart(rows).encode())
    print("2 rounds, 120 steps, 240 D3D11 readbacks")
