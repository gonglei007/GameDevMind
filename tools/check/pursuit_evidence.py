"""Reconstruct navigation geometry and target changes independently of the Player gate."""
from hashlib import sha256
from itertools import groupby
import json
import math
from pathlib import Path
import re

from receipt_evidence import timestamp

RAW = Path("docs/工程实践/验证记录/Unity-Pursuit.json")
GUIDE = Path("docs/工程专题/Unity游戏AI寻路与目标恢复实测.md")
CHART = Path("images/benchmarks/pursuit.svg")
STEP = "Verify NavMesh pursuit, dynamic carving and reacquisition"
SCOPE = "寻路与目标恢复"
TOPICS = {"3.3.4": ("pursuit-ai", "两轮绕障、停追与重新寻路")}


def require(ok, why):
    if not ok:
        raise ValueError("NPC 追击 · " + why)


def replay(data):
    trials = []
    groups = [(i, list(g)) for i, g in groupby(data["samples"], key=lambda s: s["round"])]
    require([i for i, _ in groups] == [1, 2] and data["cleanups"] == 2, "轮次或清场")
    for number, rows in groups:
        direction = 1 if number == 1 else -1
        chunks = [(p, list(g)) for p, g in groupby(rows, key=lambda s: s["phase"])]
        require([p for p, _ in chunks] == "direct approach carve detour around lost idle reacquired return arrived".split(),
                "阶段顺序")
        parts = dict(chunks)
        require(len(rows) <= 320 and len(parts["idle"]) >= 12
                and all(len(parts[k]) == 1 for k in ("direct", "detour", "lost", "reacquired", "arrived")), "阶段长度")
        prev = (-6, 0)
        for tick, s in enumerate(rows, 1):
            label = f"第 {number} 轮第 {tick} 条"
            require(all(type(s[k]) is int for k in ("tick", "round", "target", "corners"))
                    and all(type(s[k]) in (float, int) and math.isfinite(s[k]) for k in ("x", "z", "length", "goalX"))
                    and all(type(s[k]) is bool for k in ("bound", "blocked", "active", "stopped")), label + " 字段")
            phase = s["phase"]
            x, z = direction*s["x"], s["z"]
            distance = math.dist(prev, (x, z))
            walking = phase in ("approach", "around", "return")
            require(tick == s["tick"] and s["bound"] and abs(x) <= 7 and abs(z) <= 6
                    and distance <= (.22 if walking else .002), label + " 位移或导航绑定")
            prev = x, z
            if phase in ("direct", "approach", "reacquired", "return", "arrived"):
                require(not s["blocked"], label + " 直线未恢复")
            if phase in ("detour", "around", "lost"):
                clearance = math.hypot(max(abs(x)-1, 0), max(abs(z)-2, 0))
                require(s["blocked"] and clearance >= .4, label + " 障碍穿越")
            if phase in ("approach", "direct"):
                require(abs(z) < .02, label + " 初始偏航")
            missing = phase in ("lost", "idle")
            returning = phase in ("reacquired", "return", "arrived")
            require(s["target"] == (0 if missing else 2 if returning else 1), label + " 目标")
            if missing or phase in ("carve", "arrived"):
                require(s["stopped"] and not s["active"] and s["corners"] in (0, 1) and s["goalX"] == s["length"] == 0,
                        label + " 旧路径残留")
            else:
                goal = -6 if returning else 6
                require(s["active"] and not s["stopped"] and abs(direction*s["goalX"]-goal) < .01
                        and s["corners"] >= 2 and math.hypot(goal-x, z)-.05 <= s["length"] < 20, label + " 路径")
        start, turn, back = (parts[k][0] for k in ("direct", "detour", "reacquired"))
        require(start["corners"] == 2 and abs(start["length"]-12) < .02, "起始直线")
        require(parts["carve"][-1]["blocked"] and not parts["idle"][-1]["blocked"], "挖洞或恢复")
        baseline = math.hypot(6-direction*turn["x"], turn["z"])
        require(-4.03 <= direction*turn["x"] <= -3.75 and turn["corners"] >= 4
                and turn["length"] > baseline+1, "绕行长度")
        lost = parts["lost"][0]
        drift = max(math.dist((s["x"], s["z"]), (lost["x"], lost["z"])) for s in parts["idle"]+[back])
        require(drift <= .002 and 4 <= direction*back["x"] < 5.5 and back["corners"] == 2
                and abs(back["length"]-math.hypot(direction*back["x"]+6, back["z"])) < .03, "停追或恢复")
        require(any(abs(s["x"]) < .2 and abs(s["z"]) < 1.8 for s in parts["return"]), "没有重穿通道")
        error = math.dist(prev, (-6, 0))
        require(error <= .25, "未到达")
        trials.append(dict(rows=rows, turn=turn, back=back, baseline=baseline, drift=drift, error=error,
                           idle=len(parts["idle"]), peak=max(abs(s["z"]) for s in parts["around"])))
    return trials


def table(trials):
    lines = ["| 轮次 | 记录数 | 重算处直距 | 绕行路径 | 最大侧移 | 待机帧 | 漂移 | 到达误差 |",
             "|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for i, t in enumerate(trials, 1):
        lines.append(f"| {i} | {len(t['rows'])} | {t['baseline']:.3f} | {t['turn']['length']:.3f} | "
                     f"{t['peak']:.3f} | {t['idle']} | {t['drift']:.3f} | {t['error']:.3f} |")
    return "\n".join(lines)


def chart(trials):
    # One world scale for both axes. Keep the second panel in world coordinates.
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="600" height="496" viewBox="0 0 600 496">',
           '<title>两轮 NPC 追击与返回轨迹，矩形为追击时的障碍</title>',
           '<rect width="600" height="496" rx="12" fill="#f5f8fc"/>',
           '<g font-family="sans-serif" font-size="18" fill="#173453">',
           '<text x="22" y="30" fill="#1159ac">━━ 追击 A</text><text x="194" y="30" fill="#096850">┅┅ 改追 B</text>',
           '<text x="357" y="30">● 丢失目标并停步</text>']
    for i, t in enumerate(trials):
        y = 152 + i*224
        s = 1 if i == 0 else -1
        svg += [f'<path d="M54 {y}h492 M300 {y-108}v216" stroke="#b6c4d1" stroke-dasharray="4 4"/>',
                f'<rect x="264" y="{y-72}" width="72" height="144" fill="#f8daa0" stroke="#b46a08"/>',
                f'<text x="20" y="{y-84}">第 {i+1} 轮</text>',
                f'<text x="{300-s*244-6}" y="{y+6}">B</text><text x="{300+s*244-6}" y="{y+6}">A</text>']
        for target, style in [(1, 'stroke="#1159ac"'), (2, 'stroke="#096850" stroke-dasharray="9 6"')]:
            pts = " ".join(f"{300+36*r['x']:.1f},{y-36*r['z']:.1f}" for r in t["rows"] if r["target"] == target)
            svg.append(f'<polyline points="{pts}" {style} fill="none" stroke-width="4" stroke-linejoin="round"/>')
        svg.append(f'<circle cx="{300+36*t["back"]["x"]:.1f}" cy="{y-36*t["back"]["z"]:.1f}" r="6" fill="#172c46"/>')
    return "\n".join(svg+["</g></svg>", ""])


def verify(root, run, after, before):
    raw = (root / RAW).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == run["pursuit_sha256"], "摘要")
    data = json.loads(raw)
    require(data["revision"] == run["revision"] and data["graphics"] == "Direct3D11"
            and "Unity " + data["unity"] == run["version"] and re.fullmatch("[0-9a-f]{32}", data["run"]), "身份")
    require(timestamp(after) <= timestamp(data["startedUtc"]) < timestamp(data["finishedUtc"]) <= timestamp(before),
            "时间顺序")
    jobs = run["topics"]["4.3.3"]["jobs"]
    topic = run["topics"].get("3.3.4", {})
    require(topic.get("jobs") == jobs and topic.get("stage") == TOPICS["3.3.4"][0]
            and topic.get("step") == STEP and topic.get("scope") == SCOPE, "作业步骤")
    trials = replay(data)
    guide = (root / GUIDE).read_text(encoding="utf-8-sig")
    base = f"https://github.com/{run['repository']}"
    for token in (table(trials), CHART.name, RAW.name, f"{base}/actions/runs/{run['run_id']}/job/{jobs[0]}",
                  f"{base}/blob/{run['revision']}/unity_project/Assets/FrameworkShowcase/PursuitPlayer.cs",
                  f"{base}/blob/{run['revision']}/tools/ci/pursuit.py"):
        require(token in guide, "专题数据或来源")
    require((root / CHART).read_text(encoding="utf-8-sig") == chart(trials), "轨迹图")
    return trials


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    root = Path(__file__).resolve().parents[2]
    trials = replay(json.loads((root / RAW).read_bytes()))
    if parser.parse_args().write:
        guide = root / GUIDE
        text = guide.read_text(encoding="utf-8-sig")
        a, b = "<!-- pursuit:start -->", "<!-- pursuit:end -->"
        require(text.count(a) == text.count(b) == 1 and text.index(a) < text.index(b), "表格位置")
        guide.write_bytes((text[:text.index(a)+len(a)] + "\n" + table(trials) + "\n" + text[text.index(b):]).encode())
        (root / CHART).write_bytes(chart(trials).encode())
    print(table(trials))
