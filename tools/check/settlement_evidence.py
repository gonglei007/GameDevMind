"""Check the two original settlement traces independently of rolling CI renewals."""
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
LAB = Path("code/gamedevmind/3.研发能力/3.2.1.服务端底层架构/settlement_recovery")
GUIDE = Path("docs/工程专题/服务端多进程与故障恢复实测.md")
RAW = Path("docs/工程实践/验证记录")
STEP = "Exercise PostgreSQL settlement and Redis recovery"
TOPICS = {
    "3.2.1": ("房间重启", "settle-room"),
    "2.2.2": ("事务中断", "settle-commit"),
    "2.2.3": ("消息接管", "settle-stream"),
    "3.2.4": ("结算对账", "settle-ledger"),
    "6.1.5": ("缓存恢复", "settle-cache"),
}
sys.path.insert(0, str((ROOT / LAB).parent))
from settlement_recovery.verify import verify
sys.path.pop(0)


def require(condition, error):
    if not condition:
        raise ValueError(error)


def read_sample(raw, name, snapshot):
    raw = raw.replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == snapshot["sha256"][name], f"{name} 数据摘要不符")
    data = json.loads(raw)
    stamp = datetime.fromisoformat(data["utc"])
    require(stamp.utcoffset() == timedelta() and
            stamp.astimezone(timezone(timedelta(hours=8))).date().isoformat() == snapshot["date"]
            and data["revision"] == snapshot["revision"], f"{name} 时间或提交不符")
    require(data["platform"] == "Linux" and data["postgres"] // 10000 == 16
            and data["redis"].startswith("7.") and data["python"].startswith("3.12."),
            f"{name} 环境不符")
    verify(data)
    return data


def load(root, snapshot, archive=None):
    samples = {}
    for name in ("WSL", "CI"):
        path = root / RAW / f"Settlement-{name}.json"
        samples[name] = read_sample(path.read_bytes(), name, snapshot)
    require(samples["WSL"]["timeout"][0][0] != samples["CI"]["timeout"][0][0],
            "两份样本复用了同一投递")
    if archive:
        require("sha256:" + sha256(archive.read_bytes()).hexdigest() == snapshot["zip"], "原包摘要")
        with ZipFile(archive) as z:
            require(z.namelist() == ["settlement.json"], "原包文件")
            read_sample(z.read("settlement.json"), "CI", snapshot)
    return samples


def exit_rows(data):
    rows = []
    for key, label, action in [
        ("rollback", "更新钱包后、插入回执前退出", "未提交写入已回滚，可按原键重试"),
        ("unknown", "事务提交后、确认消息前退出", "重新查询已有回执，禁止追加积分"),
    ]:
        code, (wallet, receipts), pending = data[key]
        rows.append(f"| {label}（{code}） | {pending[0][1]} | {wallet[0]} / {len(receipts)} | {action} |")
    return rows


def check(root, runs):
    records = [r for r in runs if r.get("source") == GUIDE.as_posix()]
    if not records and not (root / GUIDE).exists():
        return []
    local, = [r for r in records if r.get("kind") == "local"]
    ci, = [r for r in records if r.get("kind") == "ci"]
    snapshot = ci["measurement"]
    require(len(records) == 2 and re.fullmatch(r"sha256:[0-9a-f]{64}", snapshot["zip"]),
            "结算样本登记或原包摘要")
    require(local["revision"] == snapshot["revision"] and local["date"] == snapshot["date"]
            and ci["inputs"] == [LAB.as_posix()], "结算来源")
    for run in records:
        require(run["level"] == "component" and run["topics"].keys() == TOPICS.keys(), "结算验证范围")
        for key, (scope, stage) in TOPICS.items():
            entry = run["topics"][key]
            require(entry.get("level", run["level"]) == "component" and entry["scope"] == scope
                    and entry["stage"] == stage + ("-ci" if run is ci else ""), "结算阶段")
            if run is ci:
                require(entry["step"] == STEP, "结算步骤")
                if ci["revision"] == snapshot["revision"]:
                    require(ci["run_id"] == snapshot["run_id"] and ci["attempt"] == snapshot["attempt"]
                            and entry["jobs"] == [snapshot["job"]], "结算作业")
    samples = load(root, snapshot)
    guide = (root / GUIDE).read_text(encoding="utf-8-sig")
    require(f"/actions/runs/{snapshot['run_id']}/job/{snapshot['job']}" in guide, "原作业链接")
    rows = []
    for name, data in samples.items():
        require(all(row in guide for row in exit_rows(data)), "正文提交点与原始记录不符")
        pg = data["postgres"]
        env = f"PostgreSQL {pg // 10000}.{pg % 10000}、Redis {data['redis']}"
        require(f"{name} · Python {data['python']}、{env}" in guide
                and f"Settlement-{name}.json" in guide, "结算原始环境或数据链接")
        _, (wallet, receipts), pending, quarantine, _ = data["final"]
        rows.append(f"| [{name}](工程实践/验证记录/Settlement-{name}.json) | "
                    f"{data['rollback'][1][0][0]} → {data['unknown'][1][0][0]} | "
                    f"{len(receipts)} / {wallet[0]} | {len(pending)} / {len(quarantine)} | "
                    f"{data['rebuild'][3][1]} / {data['rebuild'][3][2]} |")
    return ["### 服务端多进程与故障恢复", "",
            f"{snapshot['date']} · `{snapshot['revision'][:7]}` · WSL 与 Actions 容器分别执行。"
            "五篇正文共享一次 CI，按组件集成登记。两次都在 Linux 单机运行，未测跨机容灾或线上容量。", "",
            "| 样本 | 提交前后退出时余额 | 回执数 / 终值 | 待确认 / 隔离 | 缓存分数 / 版本 |",
            "|---|---:|---:|---:|---:|", *rows, "",
            f"[结算恢复实测与复现](工程专题/{GUIDE.name}) · 表中保留原始样本，例行复测单独登记。", ""]


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    runs = json.loads((ROOT / "tools/check/runtime_evidence.json").read_text(encoding="utf8"))
    if args.archive:
        snapshot, = [r["measurement"] for r in runs
                     if r["source"] == GUIDE.as_posix() and r.get("kind") == "ci"]
        load(ROOT, snapshot, args.archive)
    print("\n".join(check(ROOT, runs)))
