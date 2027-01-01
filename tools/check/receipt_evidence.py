"""Cross-check the independent server ledger against the Unity client's observed state."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re

RAW = Path("docs/工程实践/验证记录/Unity-Settlement.json")
GUIDE = Path("docs/工程专题/Unity客户端与服务端结算联调.md")
STEP = "Verify Windows Player settlement across server restarts"
TOPICS = {
    "2.2.1": ("receipt-connection", "两次断线，三次连接"),
    "2.2.2": ("receipt-commit", "三次重开，流水数 0、2、3"),
    "3.2.4": ("receipt-replay", "两次重放，一次冲突"),
    "3.2.5": ("receipt-recovery", "三笔入账，最终余额 21"),
}
SNAP = "snapshot"
FIRST, SECOND, THIRD = "award m1 red", "award m2 blue", "award m3 gold"
SCRIPT = ((SNAP, FIRST), (SNAP, FIRST, SECOND), (SNAP, SECOND, FIRST, "award m2 red", THIRD, SNAP))
POINTS = {"red": 10, "blue": 7, "gold": 4}


def require(ok, message):
    if not ok:
        raise ValueError("结算联调 · " + message)


def replay(report):
    """Derive each response and displayed balance, including both unknown outcomes."""
    events, checks = report["events"], report["checkpoints"]
    require(len(events) == sum(map(len, SCRIPT)) and len(checks) == 3, "观测或进程数错误")
    ledger = {}
    version = balance = shown = visible = index = 0
    for epoch, (requests, exit_code) in enumerate(zip(SCRIPT, (41, 42, 0)), 1):
        for request in requests:
            row = events[index]
            index += 1
            require(all(type(row[k]) is int for k in ("generation", "receivedVersion",
                                                       "receivedBalance", "shownVersion")), "字段类型")
            require((row["generation"], row["request"]) == (epoch, request), f"第 {index} 步请求")
            if request == SNAP:
                reply = ("snapshot", version, balance)
            else:
                _, key, match = request.split()
                if key in ledger:
                    seq, _, original, total = ledger[key]
                    reply = ("replay", seq, total) if original == match else ("conflict", -1, -1)
                else:
                    # Only the first interruption rolls back. Both lose the reply.
                    if epoch != 1:
                        version += 1
                        balance += POINTS[match]
                        ledger[key] = [version, key, match, balance]
                    lost = epoch == 1 or (epoch == 2 and key == "m2")
                    reply = ("unknown", -1, -1) if lost else ("applied", version, balance)
            require((row["outcome"], row["receivedVersion"], row["receivedBalance"]) == reply,
                    f"第 {index} 步回执")
            if reply[1] > shown:
                shown, visible = reply[1:]
            require((row["shownVersion"], row["label"]) == (shown, str(visible)), f"第 {index} 步显示")
        expected = dict(generation=epoch, exit=exit_code, ledger=list(ledger.values()))
        require(json.dumps(checks[epoch-1], sort_keys=True) == json.dumps(expected, sort_keys=True),
                f"第 {epoch} 次退出或账本不符")
    return report


def timestamp(text):
    value = datetime.fromisoformat(text.replace("Z", "+00:00"))
    require(value.tzinfo is not None, "时间缺少时区")
    return value


def read(raw, run, after, before):
    require(sha256(raw).hexdigest() == run["settlement_sha256"], "报告摘要")
    data = json.loads(raw)
    require(data["revision"] == run["revision"] and "Unity " + data["unity"] == run["version"]
            and re.fullmatch("[a-f0-9]{32}", data["run"]), "提交或版本错误")
    require(all(re.fullmatch(r"3\.\d+\.\d+", data[k]) for k in ("python", "sqlite")), "服务端版本")
    require(timestamp(after) <= timestamp(data["startedUtc"]) < timestamp(data["finishedUtc"])
            <= timestamp(before), "不在图形对照和 Android 构建之间")
    return replay(data)


def table(data):
    lines = ["| 进程 | 请求 | 回执 | 显示版本 | 余额文本 |", "|---:|---|---|---:|---:|"]
    for e in data["events"]:
        seq = e["receivedVersion"]
        receipt = e["outcome"] + (f" v{seq} / {e['receivedBalance']}" if seq >= 0 else "")
        lines.append(f"| {e['generation']} | `{e['request']}` | {receipt} | {e['shownVersion']} | {e['label']} |")
    return "\n".join(lines)


def verify(root, run, after, before):
    data = read((root / RAW).read_bytes().replace(b"\r\n", b"\n"), run, after, before)
    jobs = run["topics"]["4.3.3"]["jobs"]
    for ident, (stage, _) in TOPICS.items():
        item = run["topics"].get(ident, {})
        require(item.get("stage") == stage and item.get("step") == STEP and item.get("jobs") == jobs,
                f"{ident} 未绑定同次联调")
    guide = (root / GUIDE).read_text(encoding="utf-8-sig")
    base = f"https://github.com/{run['repository']}"
    source = f"{base}/blob/{run['revision']}"
    for token in (table(data), f"{base}/actions/runs/{run['run_id']}/job/{jobs[0]}",
                  f"{source}/tools/ci/settlement.py",
                  f"{source}/unity_project/Assets/FrameworkShowcase/SettlementPlayer.cs",
                  f"Python {data['python']}", f"SQLite {data['sqlite']}"):
        require(token in guide, "专题与采集结果不同")
    return data
