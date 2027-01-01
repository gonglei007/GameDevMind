"""Verify the fixed two-platform UDP benchmark. A routine retest never redates these samples."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
LAB = Path("code/gamedevmind/3.研发能力/3.2.2.网游网络同步/weak_network")
GUIDE = Path("docs/工程专题/多人游戏弱网、预测与状态恢复.md")
RAW = Path("docs/工程实践/验证记录")
STEP = "Exercise multiplayer prediction over impaired UDP loopback"
TOPICS = {"2.2.1": "双向传输", "3.2.2": "预测与校正", "3.1.4": "断线后追赶", "3.2.1": "权威输入队列"}
NAMES = dict(baseline="基线", delay="高延迟", jitter="抖动", duplicate="重复",
             loss="丢包", reorder="乱序", outage="中断")
sys.path.insert(0, str((ROOT / LAB).parent))
from weak_network.measure import CASES, SEED, TICK, COUNT, verify, require
sys.path.pop(0)


def read_sample(raw, platform, snapshot):
    raw = raw.replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == snapshot["sha256"][platform], "UDP 原始数据摘要不符")
    data = json.loads(raw)
    require((data["schema"], data["count"], data["tickUs"], data["seed"]) == (1, COUNT, TICK, SEED)
            and data["os"] == platform and data["revision"] == snapshot["revision"]
            and re.fullmatch(r"3\.\d+\.\d+", data["python"]), "UDP 版本或参数不符")
    start, end = (datetime.fromisoformat(data[key]) for key in ("started", "finished"))
    require(start.tzinfo and end.tzinfo and start < end
            and end.astimezone(timezone(timedelta(hours=8))).date().isoformat() == snapshot["date"], "UDP 采样时间")
    require([(r["profile"], r["fps"]) for r in data["trials"]] == CASES, "UDP 场景缺失或重复")
    rows = []
    for row in data["trials"]:
        metrics = verify(row)
        rows.append(dict(metrics, label=NAMES[row["profile"]] + " " + str(row["fps"]),
                         drops="/".join(map(str, row["relay"]["dropped"])),
                         duplicates="/".join(map(str, row["relay"]["duplicated"])),
                         ignored=row["server"]["ignored"]))
    return data["python"], rows


def load(root, snapshot, archive=None):
    require(re.fullmatch("[a-f0-9]{40}", snapshot["revision"]), "UDP 样本提交号")
    results = {}
    for platform in ("Windows", "Linux"):
        raw = (root / RAW / f"UDP-{platform}.json").read_bytes()
        if archive and platform == "Linux":
            require("sha256:" + sha256(archive.read_bytes()).hexdigest() == snapshot["zip"], "UDP ZIP 摘要")
            with ZipFile(archive) as z:
                require(z.namelist() == ["weak-network.json"]
                        and z.read("weak-network.json") == raw.replace(b"\r\n", b"\n"), "UDP 原包内容")
        results[platform] = read_sample(raw, platform, snapshot)
    return results


def table(results):
    lines = ["<!-- udp:start -->"]
    for platform, (version, rows) in results.items():
        lines += ["", f"### {platform} · Python {version}", "",
                  "| 条件与帧率 | 呈现 P95 | 确认 P95 | 末次收敛 | 载荷 B/s |",
                  "|---|---:|---:|---:|---:|"]
        for r in rows:
            lines.append("| {label} | {responseP95:.2f} | {ackP95:.2f} | {convergeMs:.2f} | {bytesPerSec} |".format(**r))
        lines += ["", "| 条件与帧率 | 样本 | 平均 cm | P95 cm | 最大 cm | 回滚 | 拒旧 | 缺帧 40 / 160 ms |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for r in rows:
            lines.append(("| {label} | {samples} | {meanCm:.3f} | {p95Cm} | {maxCm} | {rollbacks} | "
                          "{stale} | {misses[0]} / {misses[1]}（共 {views}） |").format(**r))
        by_name = dict(zip(CASES, rows, strict=True))
        loss, copies, gap = [by_name[name, 60] for name in ("loss", "duplicate", "outage")]
        lines += ["", f"上行/下行主动丢弃 {loss['drops']} 包（丢包组），安排副本 {copies['duplicates']} 包（重复组）。"
                  f"重复组服务端忽略 {copies['ignored']} 条重复输入，含客户端冗余重发。"
                  f"中断组恢复转发后 {gap['recoveryMs']:.2f} ms 追平中断期进度。"]
    return "\n".join([*lines, "", "<!-- udp:end -->"])


CHART = Path("images/benchmarks/udp-recovery.svg")


def chart(data):
    """Plot the actual event times, including plateaus and cumulative acknowledgements."""
    trial, = [t for t in data["trials"] if t["profile"] == "outage"]
    client = trial["client"]
    maximum = max(1600000, client["end"])

    def x(t):
        return 55 + t * 500 / maximum

    def y(n):
        return 243 - n * 4.5

    sent = [(t, n) for n, (t, *_) in enumerate(client["sent"][:COUNT], 1)]
    accepted = [(r[0], r[3]) for r in client["received"] if r[5] is not None]
    output = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 294" width="600" height="294">',
              '<title>Linux 中断组累计输入和确认进度</title>',
              '<rect width="600" height="294" rx="10" fill="#f6f8fa"/>',
              '<g font-family="Segoe UI,Microsoft YaHei,sans-serif" fill="#172d45" font-size="18">',
              '<text x="18" y="32" font-weight="bold">Linux · 输入序号</text>',
              '<text x="245" y="32" fill="#2c5aab">虚线　已生成</text>',
              '<text x="413" y="32" fill="#007161">实线　已确认</text>',
              f'<rect x="{x(600000):.2f}" y="54" width="{x(1000000)-x(600000):.2f}" height="189" fill="#ffe5c7"/>',
              f'<text x="{x(800000):.2f}" y="83" text-anchor="middle" fill="#883b08">中断 400 ms</text>']
    for n in range(0, 41, 10):
        output += [f'<path d="M55 {y(n)}H555" stroke="#c9d2df"/>',
                   f'<text text-anchor="end" x="46" y="{y(n)+6}">{n}</text>']
    for ms in range(0, 1601, 400):
        output.append(f'<text text-anchor="middle" x="{x(ms*1000):.2f}" y="273">{ms}</text>')
    output.append('<text x="575" y="273" font-size="14">ms</text>')
    for events, color, dash in [(sent, "#2c5aab", "6 4"), (accepted, "#007161", "none")]:
        d = "M55 243" + "".join(f"H{x(t):.2f}V{y(n):.2f}" for t, n in events) + "H555"
        output.append(f'<path fill="none" stroke="{color}" stroke-width="3" stroke-dasharray="{dash}" d="{d}"/>')
    return "\n".join([*output, "</g></svg>", ""])


def check(root, runs):
    records = [r for r in runs if r.get("source") == GUIDE.as_posix()]
    if not records and not (root / GUIDE).exists():
        return []
    require(len(records) == 2, "UDP 缺少本地或 CI 记录")
    local, = [r for r in records if r.get("kind", "local") == "local"]
    ci, = [r for r in records if r.get("kind") == "ci"]
    snapshot = ci["measurement"]
    require(re.fullmatch(r"sha256:[a-f0-9]{64}", snapshot["zip"]), "UDP 原包摘要格式")
    for run in records:
        require(run["level"] == "component" and set(run["topics"]) == TOPICS.keys()
                and all(run["topics"][k]["scope"] == v for k, v in TOPICS.items()), "UDP 证据范围")
    require(ci["inputs"] == [LAB.as_posix()] and
            all(item["step"] == STEP for item in ci["topics"].values()), "UDP 回归步骤")
    require(local["revision"] == snapshot["revision"] and local["date"] == snapshot["date"], "UDP 本地身份")
    if ci["revision"] == snapshot["revision"]:
        require(ci["run_id"] == snapshot["run_id"] and ci["attempt"] == snapshot["attempt"] and
                all(t["jobs"] == [snapshot["job"]] for t in ci["topics"].values()), "UDP 原始作业")
    text = (root / GUIDE).read_text(encoding="utf-8-sig")
    require(f"/actions/runs/{snapshot['run_id']}/job/{snapshot['job']}" in text, "UDP 原作业链接")
    results = load(root, snapshot)
    linux = json.loads((root / RAW / "UDP-Linux.json").read_bytes())
    require((root / CHART).read_text(encoding="utf8") == chart(linux), "UDP 时间线与实测不符")
    require(text.count("<!-- udp:start -->") == text.count("<!-- udp:end -->") == 1
            and table(results) in text, "UDP 表格与逐包数据不符")
    summary = ["### 多人移动弱网实测", "",
               f"{snapshot['date']} · `{snapshot['revision'][:7]}` · 两个平台各 9 组，每组 40 条输入。"
               "每组使用独立客户端、服务端和 UDP 代理。仅计组件集成，九组共享一次 CI。", "",
               "| 平台 | 确认 P95 基线 → 高延迟 | 中断结束后追平 | 最大校正 |",
               "|---|---:|---:|---:|"]
    for platform, (_, rows) in results.items():
        base, slow, gap = [rows[CASES.index((name, 60))] for name in ("baseline", "delay", "outage")]
        summary.append(f"| {platform} | {base['ackP95']:.2f} → {slow['ackP95']:.2f} ms | "
                       f"{gap['recoveryMs']:.2f} ms | {max(r['maxCm'] for r in rows)} cm |")
    return summary + ["", f"[弱网专题与逐包数据](工程专题/{GUIDE.name}) · "
                      "移动校正与会话补拉分开验证。历史样本日期不随常规复测变化。", ""]


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    runs = json.loads((ROOT / "tools/check/runtime_evidence.json").read_text(encoding="utf-8-sig"))
    snapshot, = [r["measurement"] for r in runs if r["source"] == GUIDE.as_posix() and r.get("kind") == "ci"]
    result = load(ROOT, snapshot, args.archive)
    if args.write:
        path = ROOT / GUIDE
        text = path.read_text(encoding="utf-8-sig")
        text, count = re.subn("<!-- udp:start -->.*?<!-- udp:end -->", lambda _: table(result), text, flags=re.S)
        require(count == 1, "UDP 表格标记")
        path.write_bytes(text.encode())
        (ROOT / CHART).parent.mkdir(exist_ok=True, parents=True)
        (ROOT / CHART).write_bytes(chart(json.loads((ROOT / RAW / "UDP-Linux.json").read_bytes())).encode())
    print("\n".join(check(ROOT, runs)))
