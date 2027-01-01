"""Offline contracts for the second historical review and its two snapshots."""
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
import re

GUIDE = "docs/第二轮历史技术复核.md"
SECOND = set("1.1.4 3.3.4 2.1.5 2.3.3 3.1.2 1.3.5 2.1.4 4.2.1 6.3.4".split())
STAGES = {
    "1.1.4": ("module-race", "脚本后到的副作用", "component"),
    "2.3.3": ("mapped-frame", "部署后的错误定位", "component"),
    "1.3.5": ("tcp-boundary", "字节流与消息边界", "component"),
    "3.3.4": ("intent-check", "追击意图校验", "example"),
}
RESULTS = {
    "module-race": "`.mjs` 中 require 为 undefined，`.cjs` 为 function，记录顺序为 deadline → side-effect",
    "mapped-frame": "异常首帧由 bundle.cjs:1 变为 handler.ts:2",
    "tcp-boundary": "9 字节还原为「区」和「ok」，截断末字节触发 EOFError",
    "intent-check": "1 次追击，4 次回退巡逻",
}
STEP = "Verify Node modules source maps TCP frames and AI decisions"
LAB = "code/gamedevmind/2.技术能力/2.1.7.平台开发/compatibility_checks"


def inventory(specs):
    second = {i for i, s in specs.items() if s.get("round") == 2}
    if second != SECOND or any(s.get("round", 1) not in (1, 2) for s in specs.values()):
        raise ValueError("第二轮正文清单不完整或轮次未知")
    for ident in SECOND:
        scope = STAGES[ident][1] if ident in STAGES else None
        if specs[ident].get("exercise") != scope or not specs[ident]["reject"]:
            raise ValueError(f"{ident} 实验归属或旧断言清单错误")


def metadata(body, spec):
    start, end = spec["reviewed"], spec["next_review"]
    days = (date.fromisoformat(end) - date.fromisoformat(start)).days
    if not 0 < days <= 180 or not spec["legacy"].strip():
        raise ValueError("复核间隔须在 1 至 180 天之间，历史方案不能为空")
    for key, value in [("复核日期", start), ("下次复核", end), ("历史方案", spec["legacy"])]:
        if (body.count(f"**{key}**") != 1
                or not re.search(re.escape(f"**{key}**　{value}") + r"(?=　|$)", body, re.M)):
            raise ValueError(f"{key}与复核登记不一致")


def observation(data, measurement, system, python):
    stamp = datetime.fromisoformat(data["utc"])
    day = stamp.astimezone(timezone(timedelta(hours=8))).date().isoformat()
    if (stamp.utcoffset() != timedelta(0) or day != measurement["date"]
            or data["revision"] != measurement["revision"] or data["os"] != system
            or not re.fullmatch(re.escape(python) + r"\.\d+", data["python"])):
        raise ValueError("原始输出环境、提交或采集日期不符")
    node = data["js"]["node"]
    if (not re.fullmatch(r"22\.\d+\.\d+", node)
            or data["js"] != dict(node=node, common="function", esm="undefined", events=["deadline", "side-effect"])
            or data["trace"] != ["bundle.cjs:1", "handler.ts:2"]
            or data["tcp"] != dict(bytes=9, frames=["区", "ok"], short="EOFError")
            or data["ai"] != ["chase"] + ["patrol"] * 4):
        raise ValueError("版本实验的模块、栈、消息边界或决策结果异常")


def check(root, runs):
    pair = [r for r in runs if r.get("source") == GUIDE]
    local, ci = sorted(pair, key=lambda r: r["kind"] == "ci")
    m = ci["measurement"]
    guide = (root / GUIDE).read_text(encoding="utf-8-sig")
    anchor = f"/actions/runs/{m['run_id']}"
    if (ci["inputs"] != [LAB] or m["date"] != local["date"] or local["revision"] != m["revision"]
            or not re.fullmatch("sha256:[a-f0-9]{64}", m["zip"])
            or f"{anchor}/attempts/{m['attempt']})" not in guide
            or (ci["record"] == "仓库回归记录" and
                any(ci[k] != m[k] for k in ("run_id", "attempt", "revision", "date")))):
        raise ValueError("两端原始测量与固定作业不一致")
    for key, run, kind, system, python in [("Windows", local, "local", "Windows", "3.12"),
                                          ("CI", ci, "ci", "Linux", "3.11")]:
        raw = (root / f"docs/工程实践/验证记录/Versions-{key}.json").read_bytes().replace(b"\r\n", b"\n")
        if sha256(raw).hexdigest() != m["sha256"][key]:
            raise ValueError(f"{key} 原始输出摘要不符")
        data = json.loads(raw)
        observation(data, m, system, python)
        section = guide.split("## " + ("本地" if kind == "local" else "仓库") + "回归记录\n", 1)[1].split("\n## ")[0]
        if (run["kind"] != kind or set(run["topics"]) != STAGES.keys()
                or "Node.js " + data["js"]["node"] not in section or "Python " + data["python"] not in section):
            raise ValueError("原始记录缺少运行版本或实验")
        for ident, (stage, scope, level) in STAGES.items():
            topic = run["topics"][ident]
            expected = RESULTS[stage]
            if kind == "ci":
                stage += "-ci"
            rows = [line for line in section.splitlines() if line.startswith(f"| `{stage}` |")]
            if (len(rows) != 1 or f"| {expected} |" not in rows[0]
                    or topic["scope"] != scope or topic["stage"] != stage
                    or topic.get("level", run["level"]) != level
                    or (kind == "ci" and (topic["step"] != STEP or f"{anchor}/job/{m['job']})" not in rows[0]))):
                raise ValueError(f"{ident} 第二轮阶段、层级或作业错误")
