"""Recompute the Windows Player comparison from the same-run raw artifact."""
from datetime import datetime
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from statistics import median
from zipfile import ZipFile

RAW = Path("docs/工程实践/验证记录/Windows-Performance.json")
GUIDE = Path("docs/工程专题/Unity客户端性能与渲染实测.md")
STEP = "Measure Windows Player before and after in D3D11"
CASES = {"pool": "对象复用", "ui": "局部刷新", "effects": "图标引用", "grid": "网格合并"}
TOPICS = {"3.1.3": "pool", "2.1.3": "ui", "2.1.1": "grid", "2.1.5": "effects"}


def require(test, message):
    if not test:
        raise ValueError("Player 对照实验 · " + message)


def check_archive(root, run, archive):
    """Only read the three known reports. Never unpack an artifact into the checkout."""
    require("sha256:" + sha256(archive.read_bytes()).hexdigest() == run["artifact"]["digest"], "归档摘要错误")
    reports = {"results.json": RAW.with_name("Unity-Demo.json"),
               "android.json": RAW.with_name("Android-Demo.json"), "performance.json": RAW}
    with ZipFile(archive) as package:
        for name, path in reports.items():
            require(package.namelist().count(name) == 1, f"缺少或重复 {name}")
            recorded = (root / path).read_bytes().replace(b"\r\n", b"\n")
            require(package.read(name).replace(b"\r\n", b"\n") == recorded, f"归档文件不同 {name}")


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
              f"当前线程计数 {data['threadProbe']} B。上表只使用整帧统计。", "<!-- player:end -->"]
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
    parser.add_argument("--archive", type=Path, help="Check the original GitHub artifact ZIP and all three files")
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
    print("4 scenarios, 32 blocks, 3200 measured frames")
