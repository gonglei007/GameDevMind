"""只复算固定 Windows Player 归档，不启动 Unity。时间单位为毫秒。"""
import argparse
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from statistics import median
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[5]
ARCHIVE = ROOT / "tools/check/archives/unity/52651229398-1-18205113652.zip"
CASES = ("pool", "ui", "effects", "grid")


def load():
    manifest = json.loads(ARCHIVE.with_suffix(".json").read_bytes())
    with ZipFile(ARCHIVE) as archive:
        raw = archive.read("performance.json")
    if sha256(raw).hexdigest() != manifest["files"]["performance.json"]:
        raise ValueError("采样与归档清单不符")
    data = json.loads(raw)
    if data["revision"] != manifest["revision"]:
        raise ValueError("构建不符")
    return data


def percentile(values, percent):
    """最近秩法。输入非空，按从 1 开始的名次向上取整。"""
    if not values or type(percent) is not int or not 1 <= percent <= 100:
        raise ValueError("分位或样本无效")
    return sorted(values)[(len(values) * percent + 99) // 100 - 1]


def summarize(blocks, budget):
    if type(budget) not in (int, float) or not isfinite(budget) or budget <= 0:
        raise ValueError("阈值必须为正的有限数")
    rounds = {}
    for b in blocks:
        key = b["round"], b["variant"]
        if key in rounds or type(key[0]) is not int:
            raise ValueError("重复或无效轮次")
        cpu, times = b["cpuMs"], b["intervalMs"]
        if len(cpu) != 100 or len(times) != 100:
            raise ValueError("每段需要 100 对记录")
        if not all(type(x) in (int, float) and isfinite(x) and x > 0 for x in cpu + times):
            raise ValueError("耗时无效")
        if any(c > t for c, t in zip(cpu, times)):
            raise ValueError("工作段超过采样间隔")
        rounds[key] = b
    if set(rounds) != {(r, v) for r in range(4) for v in "AB"}:
        raise ValueError("必须有四轮完整对照")
    if len({b["scenario"] for b in rounds.values()}) != 1:
        raise ValueError("混入其他实验")
    report = {}
    for v in "AB":
        group = [rounds[r, v] for r in range(4)]
        samples = [(t, b["round"] + 1, i + 1, b["cpuMs"][i])
                   for b in group for i, t in enumerate(b["intervalMs"])]
        times = [s[0] for s in samples]
        report[v] = dict(work=median(s[3] for s in samples),
                         p95=percentile(times, 95), p99=percentile(times, 99),
                         peak=max(samples, key=lambda s: s[0]),
                         over=sum(t > budget for t in times),
                         rounds=[percentile(b["intervalMs"], 95) for b in group])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget-ms", type=float, default=1000 / 60)
    parser.add_argument("--case", choices=CASES)
    args = parser.parse_args()
    data = load()
    print("Windows", data["revision"][:7], "interval >", args.budget_ms, "ms")
    for name in [args.case] if args.case else CASES:
        blocks = [b for b in data["blocks"] if b["scenario"] == name]
        report = summarize(blocks, args.budget_ms)
        for v, row in report.items():
            peak, r, i, work = row["peak"]
            print(name, v, "work50", round(row["work"], 5), "p95", row["p95"],
                  "p99", row["p99"], "over", row["over"])
            print("  peak", peak, "round", r, "sample", i, "work", work)
        delta = [round(b - a, 4) for a, b in zip(report["A"]["rounds"], report["B"]["rounds"])]
        print("  p95 B-A", delta)
    for v in "AB":
        rooms = [b for b in data["transitions"] if b["variant"] == v]
        print("room", v, "longest slice", round(median(max(b["sliceMs"]) for b in rooms), 5),
              "ready", round(median(b["readyMs"] for b in rooms), 5),
              "retained", sum(b["textureAfterExit"] for b in rooms))


if __name__ == "__main__":
    main()
