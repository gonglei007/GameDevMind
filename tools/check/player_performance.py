"""Recompute the Windows Player comparison from the same-run raw artifact."""
from datetime import datetime
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from statistics import median
from zipfile import ZipFile

import receipt_evidence as receipt
import motion_evidence as motion
import pursuit_evidence as pursuit
import audio_evidence as audio
import lifecycle_evidence as life
import lease_evidence as leases
import middleware_evidence as middleware
import scope_evidence as scopes
import import_evidence as imports
import rename_evidence as rename
import delivery_evidence as delivery

RAW = Path("docs/工程实践/验证记录/Windows-Performance.json")
GUIDE = Path("docs/工程专题/Unity客户端性能与渲染实测.md")
STEP = "Measure Windows Player before and after in D3D11"
CASES = {"pool": "对象复用", "ui": "局部刷新", "effects": "图标引用", "grid": "网格合并"}
TOPICS = {"3.1.3": "pool", "2.1.3": "ui", "2.1.1": "grid", "2.1.5": "effects", "3.1.2": "room"}


def require(test, message):
    if not test:
        raise ValueError("Player 对照实验 · " + message)


# Execution order after performance.json and before the Android build.
PROBES = {"settlement.json": receipt, "motion.json": motion, "pursuit.json": pursuit,
          "audio.json": audio, "lifecycle.json": life, "leases.json": leases,
          "middleware.json": middleware, "import.json": imports, "scopes.json": scopes,
          "rename.json": rename, "delivery.json": delivery}
PROBE_TOPICS = {(ident, stage): probe for probe in PROBES.values()
                for ident, (stage, _) in probe.TOPICS.items()}
REPORTS = {"results.json": RAW.with_name("Unity-Demo.json"), "android.json": RAW.with_name("Android-Demo.json"),
           "performance.json": RAW, "coroutine-results.json": RAW.with_name("Unity-Coroutine.json"),
           **{name: probe.RAW for name, probe in PROBES.items()}}


def check_archive(root, run, archive):
    """Read only the declared reports. Never unpack an artifact into the checkout."""
    require("sha256:" + sha256(archive.read_bytes()).hexdigest() == run["artifact"]["digest"], "归档摘要错误")
    with ZipFile(archive) as package:
        for name, path in REPORTS.items():
            require(package.namelist().count(name) == 1, f"缺少或重复 {name}")
            recorded = (root / path).read_bytes().replace(b"\r\n", b"\n")
            require(package.read(name).replace(b"\r\n", b"\n") == recorded, f"归档文件不同 {name}")


def validate_transitions(rows):
    order = [(r, v) for r in range(4) for v in ("AB" if r % 2 == 0 else "BA")]
    if not isinstance(rows, list) or len(rows) != len(order):
        raise ValueError("场景实测 · 缺少加载轮次")
    hashes = set()
    for row, (rnd, side) in zip(rows, order):
        base = side == "A"
        expected = dict(round=rnd, objects=512, quads=512 if base else 128,
                        litPixels=131072, textureAfterExit=int(base), liveAfterCleanup=0)
        if row["variant"] != side or any(type(row[k]) is not int or row[k] != v for k, v in expected.items()):
            raise ValueError("场景实测 · 顺序、工作量或释放不符")
        for k in ("uploadBytes", "textureBytes", "retainedBytes"):
            if type(row[k]) is not int or row[k] < 0:
                raise ValueError("场景实测 · 纹理字节数错误")
        payload = 1024 * 1024 * 4
        if (min(row["uploadBytes"], row["textureBytes"]) < payload
                or (row["retainedBytes"] < payload if base else row["retainedBytes"] != 0)):
            raise ValueError("场景实测 · 纹理存活与占用不符")
        if not re.fullmatch("[0-9a-f]{32}", row["pixels"]):
            raise ValueError("场景实测 · 回读摘要错误")
        hashes.add(row["pixels"])
        for k, count in (("sliceMs", 1 if base else 8), ("renderMs", 100), ("draws", 100)):
            if not isinstance(row[k], list) or len(row[k]) != count:
                raise ValueError("场景实测 · 样本不完整 " + k)
        times = [row[k] for k in ("loadMs", "readyMs", "unloadMs")] + row["sliceMs"] + row["renderMs"]
        if not all(type(x) in (float, int) and math.isfinite(x) and x > 0 for x in times):
            raise ValueError("场景实测 · 耗时错误")
        if row["readyMs"] < row["loadMs"] + sum(row["sliceMs"]):
            raise ValueError("场景实测 · 就绪早于初始化完成")
        if not all(type(x) is int and x >= 0 for x in row["draws"]) or median(row["draws"]) < row["quads"]:
            raise ValueError("场景实测 · 绘制调用错误")
    draws = {v: [median(row["draws"]) for row in rows if row["variant"] == v] for v in "AB"}
    if len(hashes) != 1 or not all(a > b for a, b in zip(draws["A"], draws["B"])):
        raise ValueError("场景实测 · 画面不一致或绘制未减少")


def transition_table(data):
    """Reduce trials first for milestones. Only rendering has a 400-frame series per side."""
    def summary(side):
        rows = [r for r in data["transitions"] if r["variant"] == side]
        frames = sorted(v for r in rows for v in r["renderMs"])
        draws = [v for r in rows for v in r["draws"]]
        return [median(r["loadMs"] for r in rows),
                median(max(r["sliceMs"]) for r in rows),
                median(r["readyMs"] for r in rows),
                median(r["unloadMs"] for r in rows),
                median(frames), frames[379], median(draws),
                median(r["uploadBytes"] for r in rows),
                median(r["textureBytes"] for r in rows),
                sum(r["textureAfterExit"] for r in rows),
                median(r["retainedBytes"] for r in rows),
                sum(r["liveAfterCleanup"] for r in rows)]

    labels = ["加法加载 ms", "最长创建片段 ms", "请求到创建完成 ms", "卸载 ms",
              "相机调用 P50 ms", "相机调用 P95 ms", "整帧绘制次数", "上传后纹理计数 B", "绘制后纹理计数 B",
              "退场仍持有纹理的轮数",
              "退场纹理计数 B", "最终残留对象合计"]
    output = ["| 观测项 | A | B |", "|---|---:|---:|"]
    for label, a, b in zip(labels, summary("A"), summary("B")):
        fmt = ".4f" if label.endswith(" ms") else ","
        if fmt == ",":
            a, b = (int(x) if x == int(x) else x for x in (a, b))
        output.append(f"| {label} | {a:{fmt}} | {b:{fmt}} |")
    return "\n".join(output)


def read_samples(raw, run):
    require(sha256(raw).hexdigest() == run["performance_sha256"], "原始样本摘要错误")
    data = json.loads(raw)
    require(data["revision"] == run["revision"] and "Unity " + data["unity"] == run["version"]
            and data["backend"] == "Windows x64 Mono Development" and "Direct3D 11" in data["driver"]
            and "Windows" in data["os"] and data["cpu"].strip() and data["gpu"].strip(), "运行身份不匹配")
    require((data["width"], data["height"], data["vSync"], data["targetFps"],
             data["warmup"], data["frames"]) == (1280, 720, 0, -1, 16, 100), "采集设置错误")
    require(data["frameProbe"] >= 65536 and data["threadProbe"] >= 0, "分配校准")
    expected = [(name, r, v) for name in CASES for r in range(4) for v in ("BA" if r % 2 else "AB")]
    validate_transitions(data.get("transitions"))
    blocks = data["blocks"]
    require([(b["scenario"], b["round"], b["variant"]) for b in blocks] == expected, "样本顺序或轮数")
    for block in blocks:
        name, a = block["scenario"], block["variant"] == "A"
        for key in ("cpuMs", "intervalMs", "allocated", "draws", "frameGc"):
            require(len(block[key]) == 100 and all(type(x) in (int, float) and math.isfinite(x) and x >= 0
                    for x in block[key]), key)
            if key in ("allocated", "draws", "frameGc"):
                require(all(type(x) is int for x in block[key]), key)
        require(all(i >= c > 0 for c, i in zip(block["cpuMs"], block["intervalMs"])), "帧间隔")
        require(block["work"] == (38400 if name == "grid" else 12800)
                and block["liveAfterUnload"] == 0 and math.isfinite(block["prepareMs"])
                and block["prepareMs"] >= 0, "工作量或释放")
        require(block["created"] == (12800 if name == "pool" and a else 0)
                and block["dirty"] == ((12800 if a else 1600) if name == "ui" else 0)
                and block["loads"] == (12800 if name == "effects" and a else 0), "路径计数")
        if name == "effects":
            require(math.isfinite(block["loadReadyMs"])
                    and block["loadReadyMs"] >= block["loadCallMs"] > 0, "图标加载时序")
        if name == "grid":
            require(block["litPixels"] == 98304 and re.fullmatch("[a-f0-9]{32}", block["pixels"]), "画面")
    grid = [b for b in blocks if b["scenario"] == "grid"]
    require(len({b["pixels"] for b in grid}) == 1, "像素不一致")
    for r in range(4):
        calls = {b["variant"]: median(b["draws"]) for b in grid if b["round"] == r}
        require(calls["A"] >= 384 and 0 < calls["B"] < calls["A"], "实际绘制调用未减少")
    return data


def summarize(data):
    rows = {}
    for scenario in CASES:
        for side in "AB":
            blocks = [b for b in data["blocks"] if b["scenario"] == scenario and b["variant"] == side]

            def series(name):
                return [v for b in blocks for v in b[name]]

            cpu = sorted(series("cpuMs"))
            rows[scenario, side] = {
                "p50": median(cpu), "p95": cpu[379],
                "interval": sorted(series("intervalMs"))[379],
                "alloc": median(series("frameGc")), "draws": median(series("draws")),
                "setup": median(b["prepareMs"] for b in blocks),
                "call": median(b["loadCallMs"] for b in blocks),
                "ready": median(b["loadReadyMs"] for b in blocks),
                "rounds": [median(b["cpuMs"]) for b in blocks]
            }
    return rows


def table(data):
    rows = summarize(data)
    lines = ["<!-- player:start -->",
             f"Windows x64 Mono Development · Unity {data['unity']} · {data['driver']}",
             f"{data['cpu']} · {data['gpu']}",
             f"采样从 {data['startedUtc'][:19].replace('T', ' ')} UTC 开始，提交 `{data['revision'][:7]}`。",
             "", "| 组别 | 工作段 P50 ms | 工作段 P95 ms | 帧间隔 P95 ms | 整帧 GC 中位 B | 准备中位 ms |",
             "|---|---:|---:|---:|---:|---:|"]
    for (case, side), row in rows.items():
        lines.append(f"| {CASES[case]} {side} | {row['p50']:.4f} | {row['p95']:.4f} | "
                     f"{row['interval']:.4f} | {row['alloc']:g} | {row['setup']:.4f} |")
    lines += ["", "每一列是一对同轮工作段的 P50，按 A → B 排列，单位为毫秒。", "",
              "| 实验 | 第 1 轮 | 第 2 轮 | 第 3 轮 | 第 4 轮 |", "|---|---|---|---|---|"]
    for case, name in CASES.items():
        a, b = (rows[case, side]["rounds"] for side in "AB")
        lines.append("| " + name + " | " + " | ".join(f"{x:.4f} → {y:.4f}" for x, y in zip(a, b)) + " |")
    lines += ["", f"网格绘制调用中位数从 {rows['grid','A']['draws']:g} 降至 {rows['grid','B']['draws']:g}。"
              "八段离屏图像摘要相同，每张 98,304 个着色像素。32 次场景卸载均无被检查对象残留。", ""]
    for side, label in zip("AB", ("同步", "异步")):
        row = rows["effects", side]
        lines += [f"- {label}加载四次，调用中位 {row['call']:.4f} ms，就绪中位 {row['ready']:.4f} ms。"]
    lines += ["", f"校准时主动分配 65,536 字节，整帧计数 {data['frameProbe']} B，"
              f"当前线程计数 {data['threadProbe']} B。上表只使用整帧统计。", "",
              "### 从进场到退场", "",
              "同一进程按 AB、BA、AB、BA 交替加载。A 一次创建、四层叠加、延后销毁。B 分八帧创建、单层等亮、退场销毁。各时间点与纹理字节数取四轮中位数。"
              "每侧绘制数据来自 400 个采样帧，绘制次数取中位数。", "",
              transition_table(data), "", "<!-- player:end -->"]
    return "\n".join(lines)


CHART = Path("images/benchmarks/player-comparison.svg")


def chart(data):
    """Two zero-based panels with separate scales; text and values also appear in Markdown."""
    rows = summarize(data)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="600" height="510" viewBox="0 0 600 510"',
           ' role="img" aria-labelledby="title desc">',
           '<title id="title">四组实验的工作段中位数和帧间隔 P95</title>',
           '<desc id="desc">分别从零起算，两张图量程不同。下表包含具体毫秒值。</desc>',
           '<rect width="600" height="510" fill="#f6f8fa" rx="12"/>',
           '<g font-family="Segoe UI,Microsoft YaHei,sans-serif" fill="#182c41" font-size="18">']
    for top, field, title in [(0, "p50", "工作段 P50"), (246, "interval", "帧间隔 P95")]:
        maximum = max(row[field] for row in rows.values())
        out.append(f'<text x="18" y="{top+34}" font-size="22" font-weight="bold">{title} · ms</text>')
        for i, case in enumerate(CASES):
            y = top + 52 + i * 49
            out.append(f'<text x="18" y="{y+24}">{CASES[case]}</text>')
            for j, (side, color) in enumerate((("A", "#626f88"), ("B", "#007767"))):
                value = rows[case, side][field]
                width = value / maximum * 365
                line = y + j * 20
                out += [f'<text x="104" y="{line+14}" fill="{color}">{side}</text>',
                        f'<rect x="125" y="{line}" width="{width:.2f}" height="15" rx="2" fill="{color}"/>',
                        f'<text x="{135+width:.2f}" y="{line+14}">{value:.4f}</text>']
    return "\n".join([*out, "</g></svg>", ""])


def verify(root, run, desktop_finished, android_finished):
    raw = (root / RAW).read_bytes().replace(b"\r\n", b"\n")
    data = read_samples(raw, run)

    def timestamp(value):
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        require(dt.tzinfo is not None, "缺少时区")
        return dt

    require(timestamp(desktop_finished) <= timestamp(data["startedUtc"]) < timestamp(data["finishedUtc"])
            <= timestamp(android_finished), "不在桌面和 Android 生成时间之间")
    require((root / CHART).read_text(encoding="utf-8") == chart(data), "对照图与实测不符")
    guide = (root / GUIDE).read_text(encoding="utf-8-sig")
    require(guide.count("<!-- player:start -->") == guide.count("<!-- player:end -->") == 1
            and table(data) in guide, "实测表与原始数据不同")
    job, = run["topics"]["4.3.3"]["jobs"]
    prefix = "https://github.com/" + run["repository"]
    require(f"{prefix}/actions/runs/{run['run_id']}/job/{job}" in guide and
            f"{prefix}/blob/{run['revision']}/unity_project/Assets/FrameworkShowcase/PlayerPerformance.cs" in guide,
            "专题作业或源码没有指向本次测量")
    for source in ("PlayerPerformance.Room.cs", "Resources/PerformanceLayers.shader"):
        require(f"{prefix}/blob/{run['revision']}/unity_project/Assets/FrameworkShowcase/{source}" in guide,
                "进退场代码与本次测量版本不同")
    for ident, case in TOPICS.items():
        item = run["topics"][ident]
        require(item["stage"] == "performance-" + case and item["step"] == STEP
                and item["jobs"] == run["topics"]["4.3.3"]["jobs"], "作业或阶段与主题不符")
    return data


if __name__ == "__main__":
    from evidence import DEMO, REGISTRY
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Update the generated measurement tables and SVG")
    parser.add_argument("--archive", type=Path, help="Check the original GitHub artifact ZIP and all five files")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    run, = [r for r in json.loads((root / REGISTRY).read_text(encoding="utf-8-sig"))
            if r.get("kind") == "ci" and r["repository"] == DEMO]
    if args.archive:
        check_archive(root, run, args.archive)
    data = read_samples((root / RAW).read_bytes().replace(b"\r\n", b"\n"), run)
    text = (root / GUIDE).read_text(encoding="utf-8-sig")
    block = table(data)
    if args.write:
        (root / CHART).parent.mkdir(parents=True, exist_ok=True)
        (root / CHART).write_bytes(chart(data).encode())
        pattern = r"<!-- player:start -->.*?<!-- player:end -->"
        require(text.count("<!-- player:start -->") == text.count("<!-- player:end -->") == 1
                and re.search(pattern, text, re.S), "表格标记缺失或重复")
        (root / GUIDE).write_bytes(re.sub(pattern, lambda _: block, text, flags=re.S).encode())
    else:
        require(block in text and (root / CHART).read_text(encoding="utf-8") == chart(data), "请运行 --write 更新表格")
    print("32 blocks + 8 additive rooms, 4000 measured frames")
