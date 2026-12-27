"""Verify the Windows Player's GGAudio trace, draw the cursor observations and check provenance."""
from hashlib import sha256
import json
import math
from pathlib import Path
import re

from receipt_evidence import timestamp

RAW = Path("docs/工程实践/验证记录/Unity-Audio.json")
GUIDE = Path("docs/工程专题/Unity声音并发与切场释放实测.md")
CHART = Path("images/benchmarks/audio-cursors.svg")
STEP = "Verify audio voice replacement, pause gates and scene teardown"
SCOPE = "声音并发与切场释放"
TOPICS = {"2.1.4": ("audio-voices", "两轮抢占、暂停恢复与切场释放")}
GATES = {"pause": "先暂停", "focus": "先失焦"}
CURSORS = ("before", "paused", "held", "partial", "unpaused", "resumed")


def require(condition, reason):
    if not condition:
        raise ValueError("声音实测 · " + reason)


def replay(data):
    trials = data["trials"]
    require(len(trials) == 2 and type(data["scenesBefore"]) is type(data["scenesAfter"]) is int
            and data["scenesBefore"] == data["scenesAfter"] > 0, "轮次或场景未还原")
    require(data["frequency"] == 24000 and type(data["outputRate"]) is int and data["outputRate"] > 0,
            "片段或输出采样率")
    for index, gate in enumerate(GATES):
        t = trials[index]
        at = f"第 {index+1} 轮"
        require(t["firstGate"] == gate, at + "触发顺序")
        for field, expected in {
            "round": index+1, "capacity": 2, "active": 2, "pair": "AB", "replaced": "CB",
            "pausedPlaying": False, "heldPlaying": False, "partialPlaying": False, "resumedPlaying": True,
            "blockedBoth": True, "blockedPartial": True, "pausedEffects": 0, "resumedEffects": 0,
            "oldLoaded": True, "newLoaded": True, "duringSwitch": 2, "temporaryBefore": True,
            "sharedBefore": 4, "oldDisposed": True, "staleRejected": True, "oldSources": 0,
            "temporaryAfter": False, "oldUnloaded": True, "sharedAfter": 4, "newPlaying": True,
            "newSources": 0, "nextUnloaded": True, "remaining": 0
        }.items():
            require(type(t[field]) is type(expected) and t[field] == expected, at + field)
        for field in (*CURSORS, "aStart", "bStart", "cAfter", "bAfter", "beforeUnload", "afterUnload"):
            require(type(t[field]) is int and 0 < t[field] < 20 * data["frequency"], at + field)
        require(t["bAfter"] > max(t["bStart"], t["cAfter"]), at + "第二声部未持续推进")
        require(type(t["holdSeconds"]) in (float, int) and math.isfinite(t["holdSeconds"])
                and t["holdSeconds"] >= .48, at + "观察窗口不足")
        require(t["before"] <= t["paused"] == t["held"] == t["partial"]
                <= t["unpaused"] < t["resumed"], at + "暂停漂移、重播或未恢复")
        require(t["afterUnload"] > t["beforeUnload"], at + "切场中断")
    return trials


def table(data):
    trials = replay(data)
    lines = [f"片段采样率 {data['frequency']} Hz，Player 报告的输出采样率 {data['outputRate']} Hz。"
             f"加载场景数从 {data['scenesBefore']} 回到 {data['scenesAfter']}。", "",
             "| 轮次 | B 抢占前 → 后 | C 接管后 | 暂停观测窗（秒） | 解除最后条件 → 稍后 | 切场前 → 后 |",
             "|---|---:|---:|---:|---:|---:|"]
    for t in trials:
        lines.append(f"| {GATES[t['firstGate']]} | {t['bStart']} → {t['bAfter']} | {t['cAfter']} | "
                     f"{t['holdSeconds']:.3f} | {t['unpaused']} → {t['resumed']} | "
                     f"{t['beforeUnload']} → {t['afterUnload']} |")
    lines.extend(["", "两轮的临时片段均随播放器销毁，调用方持有的四个片段在旧场景卸载后仍存活。"
                  "两次切换共卸载四个场景，最终检查的对象引用均已失效。"])
    return "\n".join(lines)


def chart(trials):
    # Separate panels prevent nearly identical observations from hiding each other.
    labels = ["播放中", "单条件", "双条件", "解除一项", "全部解除", "稍后"]
    x = [56+92*i for i in range(6)]
    scale = max(t["resumed"] for t in trials)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="572" height="408" viewBox="0 0 572 408">',
           '<title>背景声播放位置，横轴为观测顺序，纵轴为片段采样点</title>',
           '<rect width="572" height="408" rx="14" fill="#f5f8fc"/>',
           '<g font-family="sans-serif" font-size="18" fill="#163653">']
    for i, t in enumerate(trials):
        y = 155 + i*200
        points = [(px, y-96*t[k]/scale) for px, k in zip(x, CURSORS)]
        poly = " ".join(f"{px},{py:.1f}" for px, py in points)
        svg += [f'<text x="20" y="{y-122}" font-weight="bold">{GATES[t["firstGate"]]} · 采样点</text>',
                f'<rect x="106" y="{y-115}" width="264" height="115" rx="5" fill="#fceacf"/>',
                f'<path d="M16 {y}h540" stroke="#a4b5c5"/>',
                f'<polyline points="{poly}" fill="none" stroke="#125598" stroke-width="3"/>']
        for k, label, (px, py) in zip(CURSORS, labels, points):
            svg += [f'<circle cx="{px}" cy="{py:.1f}" r="5" fill="#125598"/>',
                    f'<text x="{px}" y="{py-11:.1f}" text-anchor="middle">{t[k]}</text>',
                    f'<text x="{px}" y="{y+26}" text-anchor="middle">{label}</text>']
    return "\n".join(svg+["</g></svg>", ""])


def verify(root, run, after, before):
    raw = (root / RAW).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == run["audio_sha256"], "摘要")
    data = json.loads(raw)
    require(data["revision"] == run["revision"] and data["graphics"] == "Direct3D11"
            and "Unity " + data["unity"] == run["version"] and re.fullmatch("[a-f0-9]{32}", data["run"]), "来源")
    require(timestamp(after) <= timestamp(data["startedUtc"]) < timestamp(data["finishedUtc"]) <= timestamp(before),
            "时间顺序")
    jobs = run["topics"]["4.3.3"]["jobs"]
    topic = run["topics"].get("2.1.4", {})
    require(topic.get("jobs") == jobs and topic.get("stage") == TOPICS["2.1.4"][0]
            and topic.get("step") == STEP and topic.get("scope") == SCOPE, "作业步骤")
    trials = replay(data)
    guide = (root / GUIDE).read_text(encoding="utf-8-sig")
    base = f"https://github.com/{run['repository']}"
    for token in (table(data), CHART.name, RAW.name, f"{base}/actions/runs/{run['run_id']}/job/{jobs[0]}",
                  f"{base}/blob/{run['revision']}/unity_project/Assets/FrameworkShowcase/AudioProbePlayer.cs",
                  f"{base}/blob/{run['revision']}/tools/ci/audio.py"):
        require(token in guide, "专题数据或来源")
    require((root / CHART).read_text(encoding="utf-8-sig") == chart(trials), "游标图")
    return trials


def write(root, data):
    page = root / GUIDE
    text = page.read_text(encoding="utf-8-sig")
    a, b = "<!-- audio:start -->", "<!-- audio:end -->"
    require(text.count(a) == text.count(b) == 1 and text.index(a) < text.index(b), "表格位置")
    text = text[:text.index(a)+len(a)] + "\n" + table(data) + "\n" + text[text.index(b):]
    page.write_bytes(text.encode())
    (root / CHART).write_bytes(chart(replay(data)).encode())


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    root = Path(__file__).resolve().parents[2]
    data = json.loads((root / RAW).read_bytes())
    if parser.parse_args().write:
        write(root, data)
    print(table(data))
