"""Evaluate management handoffs separately from the runtime depth of each article."""
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
import re

from lib_links import links_in, local_target, visible_text

LAB = "code/gamedevmind/5.管理能力/5.3.6.项目管理综合/management_review"
GUIDE = "docs/工程专题/管理决策与交付.md"
RECORD = "docs/管理交付验证.md"
STEP = "Rehearse management decisions against a release artifact"
# Each article must have its own actionable control, even when sharing a form.
TOPICS = {
    "5.1.1": ("里程碑验收表", "失败路径", "failure", "缺少失败路径"),
    "5.1.2": ("里程碑验收表", "界面重试", "retry", "重试未验收"),
    "5.1.3": ("项目风险清单", "依赖换版", "dependency", "下游未复核"),
    "5.2.1": ("技术选型评审表", "技术选型", "choice", "选型自审"),
    "5.2.2": ("版本发布检查表", "发布阻断", "blocker", "仍有阻断项"),
    "5.2.3": ("技术债务登记表", "债务复查", "debt", "债务到期"),
    "5.3.1": ("里程碑验收表", "里程碑验收", "milestone", "验收范围不符"),
    "5.3.2": ("版本发布检查表", "候选制品", "artifact", "制品不符"),
    "5.3.3": ("项目风险清单", "迭代取舍", "capacity", "测试容量不足"),
    "5.3.4": ("技术负责人交接清单", "负责人交接", "handover", "尚未接班"),
    "5.3.5": ("事故复盘模板", "事故复盘", "incident", "缺少行动负责人"),
    "5.3.6": ("项目风险清单", "发布窗口", "window", "超出发布窗口"),
}


def form(name, folder):
    return f"{LAB}/{folder}/{name}.md"


def snapshot(data, measured, system, python, digest):
    when = datetime.fromisoformat(data["utc"])
    if (when.utcoffset() != timedelta(0)
            or when.astimezone(timezone(timedelta(hours=8))).date().isoformat() != measured["date"]
            or data["revision"] != measured["revision"] or data["on"] != "2026-12-25"
            or data["system"] != system or not re.fullmatch(re.escape(python) + r"\.\d+", data["python"])
            or not re.fullmatch(r"3\.\d+\.\d+", data["sqlite"])):
        raise ValueError("演练运行环境、日期或提交不符")
    if (data["forms"] != sorted({row[0] for row in TOPICS.values()}) or data["artifact"] != digest
            or data["before"] != [[7, 17, 2, 20], [7, 18, 1, 10], [8, 17, 1, 10]]
            or data["after"] != [[7, 17, 1, 10], [7, 18, 1, 10], [8, 17, 1, 10]]):
        raise ValueError("候选文件、样例或账本对照异常")
    controls = data["controls"]
    if set(controls) != {stage for _, _, stage, _ in TOPICS.values()}:
        raise ValueError("演练步骤缺失或多余")
    for _, _, key, reason in TOPICS.values():
        if controls[key]["rejected"] != reason or controls[key]["rechecked"] is not True:
            raise ValueError(f"{key} 阻断原因或复验不符")


def verify(root, runs):
    pair = [r for r in runs if r.get("source") == RECORD]
    if len(pair) != 2 or {r["kind"] for r in pair} != {"local", "ci"}:
        raise ValueError("需要一组本地和一组 CI 记录")
    local = next(r for r in pair if r["kind"] == "local")
    ci = next(r for r in pair if r["kind"] == "ci")
    m = ci["measurement"]
    body = (root / RECORD).read_text(encoding="utf-8-sig")
    anchor = f"https://github.com/gonglei007/GameDevMind/actions/runs/{m['run_id']}"
    if (ci["inputs"] != [LAB] or local["revision"] != m["revision"] or local["date"] != m["date"]
            or not re.fullmatch("sha256:[a-f0-9]{64}", m["zip"])
            or f"{anchor}/attempts/{m['attempt']})" not in body
            or (ci["record"] != "自动复测记录" and
                any(ci[key] != m[key] for key in ("run_id", "revision", "date", "attempt")))):
        raise ValueError("原始作业或归档依据不一致")
    digest = sha256((root / LAB / "candidate.sql").read_bytes()).hexdigest()
    for label, run, system, python, title in [
            ("Windows", local, "Windows", "3.12", "本地演练记录"),
            ("CI", ci, "Linux", "3.11", "仓库演练记录")]:
        raw = (root / f"docs/工程实践/验证记录/Management-{label}.json").read_bytes().replace(b"\r\n", b"\n")
        if sha256(raw).hexdigest() != m["sha256"][label]:
            raise ValueError(f"{label} 原始结果摘要不符")
        data = json.loads(raw)
        snapshot(data, m, system, python, digest)
        section = body.split(f"## {title}\n", 1)[1].split("\n## ")[0]
        if (run["topics"].keys() != TOPICS.keys() or "Python " + data["python"] not in section
                or "SQLite " + data["sqlite"] not in section):
            raise ValueError("管理主题或实跑版本不符")
        for ident, (_, scope, key, reason) in TOPICS.items():
            topic = run["topics"][ident]
            stage = key + ("-ci" if label == "CI" else "")
            row = f"| `{stage}` | {reason}，修复后通过 |"
            rows = [line for line in section.splitlines() if line.startswith(row)]
            if (len(rows) != 1 or topic["scope"] != scope or topic["stage"] != stage
                    or topic.get("level", run["level"]) != "example"
                    or (label == "CI" and (topic["step"] != STEP or f"{anchor}/job/{m['job']})" not in rows[0]))):
                raise ValueError(f"{ident} 管理材料、阶段或作业不符")


def signoffs(root, articles):
    """Count explicit, reviewed project notes only. Never infer signoff from an experiment."""
    result = {}
    for path in sorted((root / "docs/工程实践/管理签收").glob("*.md")):
        ident = path.stem
        if ident not in articles:
            raise ValueError(f"{path.name} 未对应管理正文")
        note = visible_text(path.read_text(encoding="utf-8-sig"))
        fields = ["项目代号", "版本与范围", "决策角色", "独立复核角色", "签收日期", "依据编号", "结论", "后续观察"]
        values = {}
        for key in fields:
            matches = re.findall(r"^\*\*" + key + r"\*\*　(.+)$", note, re.M)
            if len(matches) != 1 or matches[0].strip().casefold() in ("", "待定", "暂无", "无", "todo", "tbd"):
                raise ValueError(f"{ident} 签收材料缺少{key}或重复")
            values[key] = matches[0].strip()
        date.fromisoformat(values["签收日期"])
        if (values["决策角色"] == values["独立复核角色"] or not note.startswith("# 项目签收\n")
                or not any((target := local_target(path, link.target, root)) and
                           target[0] == root / articles[ident].path
                           for link in links_in(note))):
            raise ValueError(f"{ident} 签收材料缺少独立复核或正文链接")
        result[ident] = path.relative_to(root).as_posix()
    return result


def inventory(root, articles, targets, runs):
    if articles.keys() != TOPICS.keys():
        raise ValueError("管理正文和演练登记不一致")
    verify(root, runs)
    notes = signoffs(root, articles)
    rows = []
    guide = root / GUIDE
    paths = {t[0].relative_to(root).as_posix() for link in links_in(guide.read_text(encoding="utf-8-sig"))
             if (t := local_target(guide, link.target, root)) and t[0].is_relative_to(root)}
    for ident, article in articles.items():
        name, scope, stage, _ = TOPICS[ident]
        materials = {form(name, folder) for folder in ("templates", "example")}
        links = {p for p, _ in targets[article.path]}
        if not materials <= paths or not (materials | {GUIDE}) <= links or article.path not in paths:
            raise ValueError(f"{ident} 缺少对应模板、样例或专题双向链接")
        observed = {(item["kind"], item["stage"]) for item in article.evidence
                    if item["source"] == RECORD and item["scope"] == scope}
        if observed != {("local", stage), ("ci", stage + "-ci")}:
            raise ValueError(f"{ident} 缺少管理演练或复验记录")
        rows.append(dict(name=name, scope=scope, path=article.path, title=article.title, note=notes.get(ident)))
    return rows


def summary(rows, link):
    if not rows:
        return []
    forms = list(dict.fromkeys(row["name"] for row in rows))
    signed = [row for row in rows if row["note"]]
    out = ["## 管理交付材料", "",
           f"{link('管理决策与交付', GUIDE)}覆盖 {len(rows)} 篇正文，共 {len(forms)} 份空表与"
           f" {len(forms)} 份填写样例。{link('双环境演练', RECORD)}核对 {len(rows)} 个阻断与复验场景，"
           f"共用一个 CI 作业。已登记项目签收的正文有 {len(signed)} 篇。", "",
           "按交付物检查是否可复用、能否发现错误、是否有独立项目记录。"
           "最高运行层级只描述代码实验。角色名、填写样例和脚本通过均不能证明真实审批或管理成效。", "",
           "| 空白表 | 填写样例 | 反例与复验 |", "|---|---|---|"]
    for name in forms:
        cases = " · ".join(link(r["scope"], RECORD, r["scope"]) for r in rows if r["name"] == name)
        out.append(f"| {link(name, form(name, 'templates'))} | {link('查看', form(name, 'example'))} | {cases} |")
    if signed:
        out += ["", "登记的项目签收材料　" + " · ".join(link(r["title"], r["note"]) for r in signed)]
    return [*out, "", link("签收口径与维护", "tools/check/README.md", "管理交付材料"), ""]
