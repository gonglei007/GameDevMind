#!/usr/bin/env python3
"""Audit article structure and render the versioned evidence inventory offline."""
from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from html import escape
import json
from pathlib import Path
import re

import player_performance as perf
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
import candidate_evidence as candidate
import boot_evidence as boot
import weak_evidence
import failure_evidence
import settlement_evidence
import version_evidence as versions
import management_evidence as management
import readability
import journey_evidence as journey
from evidence import (ANDROID_REPORT, ARTIFACT_WARNING_DAYS, KB, DEMO, LEVELS, RETEST_DAYS,
                      STAGES, WARNING_DAYS, WORKFLOWS, review_dates, verify_offline)
from content_catalog import build_catalog, doc_id, md_link, relative
import retest_plan as plan
from lib_config import ROOT
from lib_links import heading_slug, links_in, local_target, visible_text

REPORT = Path("docs/内容成熟度.md")
REGISTRY = Path("tools/check/runtime_evidence.json")
GUIDE = ("适用条件", "方案取舍", "不适用场景", "验证方法")
RESOURCES = re.compile(r"^(?:更多资料|参考资料|在线资料|视频资料|电子文档|延伸实践|"
                       r"代码示例|配套代码示例|(?:配套|相关|实战)(?:代码|示例|案例|实践)(?:入口)?)$")
PLACEHOLDER = re.compile(r"(?:暂无|待补(?:充)?|待完善|待添加|待验证|待执行|待测|未执行|未验证|无|TODO|TBD|N/A|[-–—…./]+)[。！!]*", re.I)
HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*$", re.M)
DECLARED = re.compile(r"^(?:#{1,6}\s+|\*\*)?已运行验证(?:\*\*|[：:\s]|$)")
CLAIM = re.compile(r"已(?:运行验证|实测|运行通过|验证通过)|实跑结果|^#{1,6}\s+运行验证$")
REVIEW = re.compile(r"已停止(?:更新|维护|支持)|不再维护|已弃用|已废弃|官方推荐|首选|最流行|唯一选择|"
                    r"目前(?:主流|最常用)|(?:建议|推荐)(?:使用|采用)|截至\s*20\d\d")


@dataclass
class Finding:
    rule: str
    path: str
    line: int
    message: str


@dataclass
class Article:
    path: str
    title: str
    domain: str
    guide: bool
    practice: list[str]
    evidence: list[dict] = field(default_factory=list)


@dataclass
class Audit:
    management: list[dict] = field(default_factory=list)
    reviews: list[dict] = field(default_factory=list)
    cross_cases: list[dict] = field(default_factory=list)
    failure_summary: list[str] = field(default_factory=list)
    settlement_summary: list[str] = field(default_factory=list)
    udp_summary: list[str] = field(default_factory=list)
    articles: list[Article] = field(default_factory=list)
    errors: list[Finding] = field(default_factory=list)
    warnings: list[Finding] = field(default_factory=list)


def sections(text):
    headings = list(HEADING.finditer(text))
    for i, h in enumerate(headings):
        end = next((m.start() for m in headings[i+1:] if len(m[1]) <= len(h[1])), len(text))
        yield h[2].strip("* "), text.count("\n", 0, h.start()) + 1, text[h.end():end]


def clean(value):
    return re.sub(r"<[^>]+>|[*`]|\s+", "", value)


def empty(value):
    value = re.sub(r"\[[^\]]*\]\(\s*#?\s*\)", "", value)
    token = clean(value).strip("`：:。•-")
    return not token or bool(PLACEHOLDER.fullmatch(token))


def has_material(body):
    lines = body.splitlines()
    for i, line in enumerate(lines):
        line = line.strip()
        if HEADING.match(line) or re.match(r"^\|?[ :|-]+\|?$", line):
            continue
        if line.startswith("|"):
            if i + 1 < len(lines) and re.fullmatch(r"\s*\|[ :|-]+\|\s*", lines[i + 1]):
                continue
            cells = line.strip("|").split("|")
            if len(cells) > 1 and all(empty(v) for v in cells[1:]):
                continue
        if not empty(line):
            return True
    return False


def destinations(page, text, root):
    """Retain actual source lines, including reference-style Markdown links."""
    for link in links_in(text):
        if not link.image and link.target:
            dest = local_target(page, link.target, root)
            if dest and dest[0].is_relative_to(root):
                yield dest[0].relative_to(root).as_posix(), dest[1], link.line


def inspect_text(path, text, audit):
    # Ignore TOC links, code examples, comments and generated anchors as evidence.
    visible = re.sub(r"(`+)[^`\n]*?\1", lambda m: " " * len(m[0]), visible_text(text))
    fields = set()
    for title, line, body in sections(visible):
        filled = has_material(body)
        if not filled and (RESOURCES.fullmatch(title) or title in GUIDE):
            audit.errors.append(Finding("empty-section", path, line, f"「{title}」没有内容"))
        if filled and title in GUIDE:
            fields.add(title)

    previous = {}
    originals = text.splitlines()
    lines = visible.splitlines()
    for number, line in enumerate(lines, 1):
        if not line.lstrip().startswith("|"):
            previous.clear()
        if REVIEW.search(line):
            audit.warnings.append(Finding("review-advice", path, number, "核对技术建议的适用版本、日期与替代条件"))
        if CLAIM.search(line) and not DECLARED.match(line):
            audit.warnings.append(Finding("review-run", path, number, "运行声明需注明环境、固定版本与可追溯结果"))
        label = re.match(r"^\*\*([^*]+)\*\*[\s：:]*(.*)", line)
        if label and not empty(label[2]):
            fields.add(label[1].rstrip("：:"))
        entry = re.match(r"^\s*(?:[-*+]\s+)?\**(配套代码示例|配套代码|配套案例|配套实践|代码示例)\**(?:[：:\s]+|$)(.*)", line)
        if entry and empty(entry[2]):
            audit.errors.append(Finding("empty-entry", path, number, f"「{entry[1]}」配套入口为空"))
        if not line.lstrip().startswith("|"):
            continue
        cells = line.strip().strip("|").split("|")
        key = clean(cells[0]).rstrip("：:")
        value = "|".join(cells[1:])
        if key in GUIDE:
            # Allow a key/value row or a column heading over an actual data row.
            following = lines[number:number + 2]
            if following and re.fullmatch(r"\s*\|[ :|-]+\|\s*", following[0]):
                if len(following) == 2 and following[1].startswith("|") and has_material(following[1]):
                    fields.add(key)
            elif not empty(value.replace("|", "")):
                fields.add(key)
        if RESOURCES.fullmatch(key) and empty(value):
            audit.errors.append(Finding("empty-entry", path, number, f"「{key}」配套入口为空"))
        if key in {"作用", "做什么的", "做什么"}:
            # Compare original values so distinct inline code is not collapsed.
            actual = originals[number - 1].strip().strip("|").partition("|")[2]
            actual = re.sub(r"\s+|\*\*", "", actual).rstrip("。.")
            if actual and actual in previous:
                audit.errors.append(Finding("duplicate-purpose", path, number,
                                            f"与第 {previous[actual]} 行作用说明重复"))
            elif previous:
                audit.warnings.append(Finding("review-purpose", path, number, "同一节有多条作用说明，检查是否重复"))
            previous[actual] = number
    return set(GUIDE).issubset(fields)


def ci_jobs_match(run, item, row):
    """Verify the registered jobs belong to this run and this exact table row."""
    jobs = item.get("jobs")
    run_id = run.get("run_id")
    if (not isinstance(run_id, int) or run_id <= 0 or not isinstance(jobs, list) or not jobs
            or not all(isinstance(job, int) and job > 0 for job in jobs) or len(set(jobs)) != len(jobs)):
        return False
    base = f"https://github.com/{run['repository']}/actions/runs/{run_id}/job/"
    urls = [link.target for link in links_in(row)]
    return sorted(urls) == sorted(f"{base}{job}" for job in jobs)


def check_case_links(root, run, articles, targets):
    """Each case must lead to its exact host, job, and participating articles."""
    job, = run["topics"]["4.3.3"]["jobs"]
    base = f"https://github.com/{DEMO}"
    blob = f"{base}/blob/{run['revision']}"
    job_url = f"{base}/actions/runs/{run['run_id']}/job/{job}"
    for case in run["cross_cases"]:
        page = f"cases/{case['file']}.md"
        text = visible_text((root / page).read_text(encoding="utf-8-sig"))
        urls = {link.target for link in links_in(text)}
        code = f"{blob}/unity_project/Assets/FrameworkShowcase/{case['source']}"
        guide = f"{blob}/documents/cross-module-regression.md#{case['entry']}"
        if (not {code, guide, job_url} <= urls
                or not re.search(r"^# " + re.escape(case["title"]) + r"$", text, re.M)):
            raise ValueError(f"案例标题、复现步骤、源码或作业与登记不符 {page}")
        for ident in case["topics"]:
            article = articles.get(ident)
            if (not article or (page, "") not in targets[article.path]
                    or (article.path, "") not in targets[page]):
                raise ValueError(f"案例缺少双向链接 {page} {ident}")


def check_evidence(root, audit, targets):
    """Only credit a registered, versioned run linked to this specific exercise."""
    articles = {doc_id(Path(a.path)): a for a in audit.articles}
    runs = json.loads((root / REGISTRY).read_text(encoding="utf-8-sig"))
    if not isinstance(runs, list) or not all(isinstance(r, dict) for r in runs):
        raise ValueError(f"{REGISTRY} must be an array of run records")
    try:
        audit.failure_summary = failure_evidence.check(root, runs)
    except (KeyError, IndexError, OSError, TypeError, ValueError) as exc:
        audit.errors.append(Finding("failure-controls", failure_evidence.GUIDE.as_posix(), 1, str(exc)))
    try:
        audit.settlement_summary = settlement_evidence.check(root, runs)
    except (KeyError, IndexError, OSError, TypeError, ValueError, StopIteration) as exc:
        audit.errors.append(Finding("settlement-measurements", settlement_evidence.GUIDE.as_posix(), 1, str(exc)))
    try:
        audit.udp_summary = weak_evidence.check(root, runs)
    except (KeyError, IndexError, OSError, TypeError, ValueError, StopIteration) as exc:
        audit.errors.append(Finding("udp-measurements", weak_evidence.GUIDE.as_posix(), 1, str(exc)))
    managed = {ident: a for ident, a in articles.items() if a.domain == "管理能力"}
    seen = set()
    for run in runs:
        source, record, version, env = (run.get(k, "").strip() for k in
                                       ("source", "record", "version", "environment"))
        path = (root / source).resolve()
        if not path.is_relative_to(root) or not path.is_file() or path.suffix != ".md":
            audit.errors.append(Finding("run-source", REGISTRY.as_posix(), 1, f"缺少运行记录 {source}"))
            continue
        text = visible_text(path.read_text(encoding="utf-8-sig"))
        headings = list(sections(text))
        parts = {h: body for h, _, body in headings}
        if sum(h == record for h, _, _ in headings) != 1:
            audit.errors.append(Finding("run-metadata", source, 1, f"运行章节「{record}」缺失或重复"))
            continue
        result = parts.get(record, "")
        revision = run.get("revision", "")
        date = re.search(r"\b\d{4}-\d{2}-\d{2}", result)
        kind = run.get("kind", "local")
        identity = (source, record)
        if identity in seen:
            audit.errors.append(Finding("run-metadata", source, 1, f"重复登记「{record}」"))
            continue
        seen.add(identity)
        repo = run.get("repository")
        if repo not in WORKFLOWS:
            audit.errors.append(Finding("run-metadata", source, 1, "未知证据仓库"))
            continue
        if kind == "ci":
            # The workflow revision pins the matrix, each row links specific jobs.
            pinned = f"https://github.com/{repo}/blob/{revision}/{WORKFLOWS[repo]}"
            versioned = not empty(version) and any(link.target == pinned for link in links_in(result))
        else:
            versioned = (kind == "local" and re.search(r"\d+\.\d+", version)
                         and any(link.target.startswith((f"https://github.com/{repo}/blob/{revision}/",
                                                        f"https://github.com/{repo}/tree/{revision}/"))
                                 for link in links_in(text)))
        if (not versioned or empty(env) or version not in result or env not in result
                or not isinstance(run.get("topics"), dict) or not run["topics"] or not date
                or not re.fullmatch("[a-f0-9]{40}", revision) or revision[:7] not in result):
            audit.errors.append(Finding("run-metadata", source, 1, f"「{record}」缺版本、环境、日期、提交依据或主题登记"))
            continue
        try:
            stages = re.findall(r"^\|\s*`([^`]+)`\s*\|([^|\n]+)\|", result, re.M)
            if len(dict(stages)) != len(stages):
                raise ValueError("重复阶段")
            phone = None
            android = verify_offline(root, run, date[0], {s: v.strip() for s, v in stages})
            if repo == DEMO and kind == "ci":
                phone = journey.check(root, run)
                check_case_links(root, run, articles, targets)
                audit.cross_cases.extend(run["cross_cases"])
        except (KeyError, ValueError, TypeError, OSError, AttributeError) as exc:
            audit.errors.append(Finding("run-validity", source, 1, f"「{record}」{exc}"))
            continue
        for ident, item in run["topics"].items():
            article = articles.get(ident)
            scope, stage = item.get("scope", ""), item.get("stage", "")
            backlinks = {p for p, _, _ in destinations(path, parts.get(scope, ""), root)}
            row = re.search(r"^\|\s*`" + re.escape(stage) + r"`\s*\|([^|\n]+)\|[^\n]*", result, re.M)
            if (not article or article.path not in backlinks or not scope or not stage
                    or (source, scope) not in targets[article.path] or not row or empty(row[1])
                    or (kind == "ci" and not ci_jobs_match(run, item, row[0]))
                    or re.match(r"(?:计划|待执行|未执行|未运行|未验证|待测|跳过|暂无|TODO|TBD)", clean(row[1]), re.I)):
                audit.errors.append(Finding("run-proof", source, 1, f"{ident} 缺少对应实验、回链或阶段结果 {stage}"))
                continue
            article.evidence.append(dict(kind=kind, source=source, scope=scope, stage=stage, record=record,
                                         version=version, environment=env, date=date[0], repository=repo,
                                         boundary=run["boundary"], level=item.get("level", run["level"]),
                                         revision=revision, result=row[1].strip()))
            if kind == "ci":
                article.evidence[-1].update(run_id=run["run_id"], jobs=item["jobs"], attempt=run["attempt"])
                if android and ident == "4.3.3":
                    article.evidence[-1].update(android=android, phone=phone)
                if "witness" in item:
                    article.evidence[-1]["witness"] = item["witness"]
                elif repo == DEMO and (ident, stage) in perf.PROBE_TOPICS:
                    article.evidence[-1]["witness"] = perf.PROBE_TOPICS[ident, stage].RAW.name + " · " + stage
                elif repo == DEMO and ident in perf.TOPICS:
                    article.evidence[-1]["witness"] = "Windows-Performance.json · " + perf.TOPICS[ident]
                if android and ident == "4.3.3" and phone:
                    article.evidence.append(dict(
                        kind="local", source=journey.GUIDE.as_posix(), scope="真机复测", stage="usb-cold",
                        record="真机复测", version=version, repository=repo, date=phone["date"],
                        environment=f"Android API {phone['sdk']} · {phone['model']}", level="device",
                        boundary="单台 ARM64 真机冷启动，未覆盖系统切网与耐久", revision=revision,
                        result=f"两次独立进程，每次 {journey.STARTUP_COUNT} + {journey.HOT_COUNT} 项"))

    if managed or any(r.get("source") == management.RECORD for r in runs):
        try:
            audit.management = management.inventory(root, managed, targets, runs)
        except (KeyError, IndexError, OSError, TypeError, ValueError, AttributeError) as exc:
            audit.errors.append(Finding("management", management.RECORD, 1, str(exc)))


def populated(dest):
    if dest.is_dir():
        return any(populated(p) for p in dest.rglob("*") if p.is_file() and not p.name.startswith("."))
    if not dest.is_file() or not dest.stat().st_size:
        return False
    if dest.suffix != ".md":
        return True
    # Legacy sample stubs have a heading, a source label and a quoted invitation.
    lines = []
    for line in visible_text(dest.read_text(encoding="utf-8-sig")).splitlines():
        line = line.lstrip(" >")
        if re.match(r"^(?:对应文章|对应文档)[：:]", line):
            continue
        if re.search(r"待补(?:充)?|欢迎贡献", line) and not line.startswith("|"):
            continue
        lines.append(line)
    return has_material("\n".join(lines))


def practice_targets(paths):
    """Count a code directory and its README once, prefer specific subprojects."""
    canonical = set()
    for path in paths:
        if path.startswith("code/") and path.endswith("/README.md"):
            path = path.removesuffix("/README.md")
        canonical.add(path)
    return sorted(p for p in canonical if not p.startswith("code/")
                  or not any(other.startswith(p + "/") for other in canonical))


REVIEWS = Path("tools/check/version_reviews.json")
REVIEW_RECORD = "docs/历史技术复核.md"


def check_version_review(text, spec, evidence):
    """Check explicit version boundaries without granting runtime credit for reading a source."""
    blocks = [body for title, _, body in sections(visible_text(text)) if title == "版本复核"]
    if len(blocks) != 1 or not re.search(r"^## 版本复核$", visible_text(text), re.M):
        raise ValueError("需要唯一的版本复核章节")
    body = blocks[0]
    fields = {}
    for key in ("适用版本", "替代方案", "验证边界"):
        values = re.findall(r"^\*\*" + key + r"\*\*[^\S\n]*(.*)$", body, re.M)
        if len(values) != 1 or empty(values[0]):
            raise ValueError(f"缺少或重复填写{key}")
        fields[key] = values[0]
    if not spec["version"].strip() or spec["version"] not in fields["适用版本"]:
        raise ValueError("适用版本与登记不一致")
    second = spec.get("round") == 2
    if second:
        versions.metadata(body, spec)
    sources = [spec["source"], *spec.get("references", [])]
    targets = {link.target for link in links_in(body)}
    if any(not url.startswith("https://") or url not in targets for url in sources):
        raise ValueError("缺少登记的版本依据")
    prose = re.sub(r"\s+", "", visible_text(text)).casefold()
    for claim in spec["reject"]:
        if re.sub(r"\s+", "", claim).casefold() in prose:
            raise ValueError(f"旧建议重新出现「{claim}」")
    scope = spec.get("exercise")
    record = versions.GUIDE if second else REVIEW_RECORD
    if scope and not any(e["source"] == record and e["scope"] == scope and e["kind"] == "ci"
                         for e in evidence):
        raise ValueError("版本实验缺少对应的 CI 作业或正文回链")


def check_review_inventory(root, audit, texts):
    specs = json.loads((root / REVIEWS).read_text(encoding="utf-8-sig"))
    if not isinstance(specs, dict) or not specs:
        raise ValueError("版本复核登记不能为空")
    if (root / versions.GUIDE).exists() or any(s.get("round") == 2 for s in specs.values()):
        try:
            versions.inventory(specs)
            versions.check(root, json.loads((root / REGISTRY).read_text(encoding="utf-8-sig")))
        except (ValueError, TypeError, IndexError, KeyError, OSError, AttributeError) as exc:
            audit.errors.append(Finding("version-evidence", versions.GUIDE, 1, str(exc)))
    articles = {doc_id(Path(a.path)): a for a in audit.articles}
    for ident, spec in specs.items():
        article = articles.get(ident)
        if not article:
            audit.errors.append(Finding("version-review", REVIEWS.as_posix(), 1, f"找不到正文 {ident}"))
            continue
        try:
            check_version_review(texts[article.path], spec, article.evidence)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            audit.errors.append(Finding("version-review", article.path, 1, str(exc)))
            continue
        audit.reviews.append(dict(path=article.path, title=article.title, version=spec["version"],
                                  source=spec["source"], exercise=spec.get("exercise"),
                                  reviewed=spec.get("reviewed"), due=spec.get("next_review")))


def audit_content(root: Path = ROOT) -> Audit:
    root = root.resolve()
    docs = build_catalog(root)["docs"]
    parents = {d["p"]: d["parent"] for d in docs}
    domains = {d["c"]: d["t"] for d in docs if not d["parent"]}
    titles = {d["p"]: d["t"] for d in docs}
    cases = {p.relative_to(root).as_posix() for name in ("cases", "ai-cases")
             for p in (root / name).glob("*.md") if p.name != "README.md"}
    leaves = {p for p in parents if parents[p]} - set(parents.values())
    audit = Audit()
    targets = defaultdict(set)
    texts = {}
    for name in sorted(leaves | cases):
        page = root / name
        text = page.read_text(encoding="utf-8-sig")
        texts[name] = text
        lines = visible_text(text).splitlines()
        for dest, fragment, n in destinations(page, text, root):
            targets[name].add((dest, fragment))
            if dest in titles and dest != name:
                for label, href in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", lines[n - 1]):
                    resolved = local_target(page, href, root)
                    if not resolved or resolved[0] != root / dest:
                        continue
                    title = re.sub(r"^\d+(?:\.\d+)*[.、\s]+", "", label)
                    number = re.match(r"^(\d+(?:\.\d+)*)[.、\s]+", label)
                    if ((number and number[1] != doc_id(Path(dest))) or
                            (clean(title) != clean(titles[dest]) and (not resolved[1] or title in titles.values() or number))):
                        audit.warnings.append(Finding("review-title", name, n,
                                                      f"「{label}」指向「{titles[dest]}」，核对简称与标题"))

    edges = {p: {q for q, _ in targets[p]} for p in leaves | cases}
    for name in sorted(cases | leaves):
        peers = edges[name] & (leaves if name in cases else cases)
        if name in cases and not peers:
            audit.errors.append(Finding("orphan-case", name, 1, "案例缺少对应的正文入口"))
        for peer in sorted(peers):
            if name not in edges[peer]:
                audit.errors.append(Finding("missing-return", peer, 1, f"缺少返回 {name} 的链接"))

    for doc in docs:
        name = doc["p"]
        if name not in leaves:
            continue
        page = root / name
        text = texts[name]
        guide = inspect_text(name, text, audit)
        trail = []
        parent = doc["parent"]
        while parent:
            trail.append(parent)
            parent = parents[parent]
        nav = re.search(r"<!-- BEGIN GENERATED:article-nav -->(.*?)<!-- END GENERATED:article-nav -->",
                        text, re.S)
        actual = [q for q, _, _ in destinations(page, nav[1], root)] if nav else []
        if actual != ["README.md", *reversed(trail)]:
            audit.errors.append(Finding("article-nav", name, 1, "上级导航不符，运行 generate_catalog.py"))
        practice = []
        for q in sorted(edges[name]):
            dest = root / q
            code = q.startswith("code/") and len(Path(q).parts) >= 4
            exercise = q.startswith("docs/工程实践/") and (
                q.endswith("实践.md") or any(p == q and anchor for p, anchor in targets[name]))
            if q not in cases and not code and not exercise:
                continue
            if not populated(dest):
                audit.errors.append(Finding("empty-target", name, 1, f"配套目标不存在或无内容 {q}"))
                continue
            practice.append(q)
        audit.articles.append(Article(name, doc["t"], domains[doc["c"]], guide, practice_targets(practice)))
    check_evidence(root, audit, targets)
    check_review_inventory(root, audit, texts)
    for article in audit.articles:
        if not article.evidence:
            for n, line in enumerate(visible_text(texts[article.path]).splitlines(), 1):
                if DECLARED.match(line):
                    audit.errors.append(Finding("unproven-run", article.path, n, "明确声明已运行验证，需登记证据"))
    return audit


def depth(article):
    levels = {item["level"] for item in article.evidence}
    return next((key for key in reversed(LEVELS) if key in levels), None)


def ci_runs(article):
    # Attempts, jobs and named steps of the same workflow run are not independent runs.
    return {(item["repository"], item["run_id"]) for item in article.evidence if item["kind"] == "ci"}


def independence(articles):
    by_run = defaultdict(set)
    counts = defaultdict(int)
    top = defaultdict(int)
    for a in articles:
        top[depth(a)] += 1
        keys = ci_runs(a)
        counts[len(keys)] += 1
        for key in keys:
            by_run[key].add(a.path)
    lines = ["### 验证深度与证据独立性", "",
             "每篇按已登记的最高层级只计一次。层级只适用于被测场景，不能推广到整篇。"
             "例如渲染引用审计验证了快照规则，尚未测量真机帧时间。", "",
             "| 最高验证层级 | 正文 | 仅有一轮 CI |", "|---|---:|---:|"]
    for key, title in [*LEVELS.items(), (None, "未登记")]:
        single = sum(depth(a) == key and len(ci_runs(a)) == 1 for a in articles)
        lines.append(f"| {title} | {top[key]} | {single} |")
    multi = sum(v for k, v in counts.items() if k >= 2)
    lines += ["", f"共有 {len(by_run)} 轮 CI。{counts[1]} 篇仅关联一轮，{multi} 篇关联多轮，"
              f"{counts[0]} 篇没有 CI 记录。按仓库和运行编号去重，同轮的重试、多个作业或步骤只计一次。"
              "多轮也可能共用工具链，不能据此推断测试相互独立。", "",
              "下表模拟单轮记录不可用时的影响。失去唯一记录的正文优先补充其他验证路径，"
              "其余正文仍需检查具体失效的实验。", "",
              "| CI 运行 | 关联正文 | 失去唯一 CI 记录 |", "|---|---:|---:|"]
    for (repo, number), paths in sorted(by_run.items(), key=lambda r: (-len(r[1]), r[0])):
        single = sum(a.path in paths and len(ci_runs(a)) == 1 for a in articles)
        lines.append(f"| [{repo.split('/')[-1]} {number}](https://github.com/{repo}/actions/runs/{number})"
                     f" | {len(paths)} | {single} |")
    return lines + [""]


def planning(articles, ci, link):
    by_id = {doc_id(Path(a.path)): a for a in articles}
    records = {r["source"]: r for r in ci}

    def sources(paths):
        return "、".join(link(Path(p).stem, p, records[p]["record"]) for p in paths)

    def names(ids):
        return "、".join(link(by_id[i].title, by_id[i].path) for i in ids)

    lines = ["### 集中到期风险", "",
             "按北京时间的到期日聚合，同日的正文、运行分别去重。"
             "单日缺口假设只有当天这批失效，累计缺口假设此前各批也未续测。"
             "其他组能保留正文覆盖，未必验证相同故障。", "",
             "| 到期日 | 记录 / 轮次 | 关联正文 | 单日缺口 | 累计缺口 |",
             "|---|---:|---:|---:|---:|"]
    days = plan.concentration(ci)
    for d in days:
        lines.append(f"| {d['due']} | {d['groups']} / {d['runs']} | {len(d['topics'])} | "
                     f"{len(d['isolated'])} | {len(d['cumulative'])} |")
    lines += ["", "<details>", "<summary>按日期查看缺少替代证据的正文及其他验证路径</summary>", ""]
    for d in days:
        other = sorted({r["source"] for r in ci if review_dates(r["date"])[1].isoformat() != d["due"]
                        and set(r["topics"]).intersection(d["topics"])})
        lines += [f"**{d['due']}**", "",
                  "- 无其他日期的 CI 记录　" + (names(d["isolated"]) or "无"),
                  "- 同批其余正文可交叉查阅　" + (sources(other) or "无"), ""]
    lines += ["</details>", "", "### 分批复测排期", "",
              f"提前 {plan.PREPARE_DAYS} 天核对环境，提前 {WARNING_DAYS} 天启动，"
              f"剩余 {plan.URGENT_DAYS} 天内仍未完成则催办，到期当天起巡检失败。"
              f"知识库每批最多 {plan.LIMIT} 组。下表假设每天调度一次，前一批已在下次调度前合入。"
              "未合入时先复用待审 PR，实际排期会顺延。", "",
              "| 最早调度日 | 最早到期日 | 知识库复测范围 |", "|---|---|---|"]
    for b in plan.batches(ci):
        risk = "（预计逾期）" if b["late"] else ""
        lines.append(f"| {b['day']} | {b['due']}{risk} | {sources(b['sources'])} |")
    lines += ["", "| 准备 | 启动 | 催办 | 到期 | 需单独安排 |", "|---|---|---|---|---|"]
    for d in days:
        manual = sources(d["manual"]) or "无"
        lines.append(f"| {d['prepare']} | {d['warn']} | {d['urgent']} | {d['due']} | {manual} |")
    return lines + [""]


def review_schedule(articles, link):
    records = {}
    for article in articles:
        for item in article.evidence:
            record = records.setdefault((item["source"], item["record"]), dict(item, topics=[]))
            record["topics"].append(doc_id(Path(article.path)))
    ci = [e for e in records.values() if e["kind"] == "ci"]
    if not ci:
        return []
    local = len(records) - len(ci)
    lines = planning(articles, ci, link) + ["### 运行证据复测计划", "",
             f"按记录章节统计 {len(ci)} 条 CI 证据和 {local} 条本地历史记录。"
             f"CI 按北京时间从运行日算起，第 {RETEST_DAYS} 天到期，提前 {WARNING_DAYS} 天预警。"
             "同一篇关联多个实验时逐项复测。本地记录不抵扣 CI 到期项。", "",
             "[每日巡检与实时状态](https://github.com/gonglei007/GameDevMind/actions/workflows/evidence-health.yml)"
             " · [预警处理与复测步骤](../tools/check/README.md#处理运行证据预警)"
             " · [自动复测与候选 PR](../tools/check/README.md#自动复测与候选-pr)", "",
             f"下表只列计划日期。在线巡检另查作业、输入和归档。Unity 产物按实际保留期限提前 "
             f"{ARTIFACT_WARNING_DAYS} 天预警，下载过期后可查仓内归档。到期未复测或核对异常时巡检失败，"
             "历史记录仍保留在上方覆盖统计中。", "",
             "| 运行记录 | 作业尝试 | 预警日 | 复测到期日 |", "|---|---|---|---|"]
    for item in sorted(ci, key=lambda e: (e["date"], e["source"], e["record"])):
        warn, due = review_dates(item["date"])
        source = item["source"]
        url = f"https://github.com/{item['repository']}/actions/runs/{item['run_id']}/attempts/{item['attempt']}"
        lines.append(f"| {link(Path(source).stem, source, item['record'])} | "
                     f"[{item['run_id']} / {item['attempt']}]({url}) | {warn} | {due} |")
    return lines + [""]


def render(audit: Audit, root: Path = ROOT) -> str:
    def link(label, path, anchor=""):
        value = md_link(label, relative(path, root / REPORT, root))
        return value[:-1] + "#" + heading_slug(anchor) + ")" if anchor else value

    def counts(rows):
        return [len(rows), sum(a.guide for a in rows),
                sum(bool(a.practice) for a in rows), sum(bool(a.evidence) for a in rows)]

    groups = defaultdict(list)
    for article in audit.articles:
        groups[article.domain].append(article)
    ci_sources = {repo: {a.path for a in audit.articles if any(
        e["kind"] == "ci" and e["repository"] == repo for e in a.evidence)} for repo in (KB, DEMO)}
    by_kind = {k: sum(any(e["kind"] == k for e in a.evidence) for a in audit.articles)
               for k in ("local", "ci")}
    shared = sum(set(e["kind"] for e in a.evidence) == {"local", "ci"} for a in audit.articles)
    has_ci = bool(ci_sources[KB] or ci_sources[DEMO])
    shortcuts = ["[人工复核队列](#人工复核队列) · [集中到期风险](#集中到期风险) · "
                 "[分批复测排期](#分批复测排期)", ""] if has_ci else []
    lines = [
        "# 内容成熟度报告", "",
        "由 `python tools/check/check_quality.py --write` 生成。"
        "[维护与检查](../tools/check/README.md#内容成熟度与质量检查) · [文档索引](../INDEX.md) · [工程专题](工程专题/README.md)", "",
        *shortcuts, "## 覆盖概览", "",
        "只统计能力目录下的正文，按逻辑归属分组。四项标记可以重叠，不能相加。"
        "它们说明可以找到哪些材料，不代表整篇结论已经通过生产验收。", "",
        "| 能力域 | 知识索引 | 工程指南 | 实践配套 | 运行验证 |", "|---|---:|---:|---:|---:|"]
    for domain, rows in groups.items():
        lines.append(f"| [{domain}](#{domain}) | " + " | ".join(map(str, counts(rows))) + " |")
    lines += ["| 合计 | " + " | ".join(map(str, counts(audit.articles))) + " |", "",
              "- **知识索引**　已进入目录的全部正文。以下各表每行都是一篇。",
              "- **工程指南**　有适用条件、方案取舍、不适用场景和验证方法四项内容。基础概念等文章无需凑齐四项。",
              "- **实践配套**　正文直接关联具体案例、AI 协作记录、示例代码或工程实践。同一代码目录与 README 合并，有子项目时只计具体入口。",
              "- **运行验证**　仅限[已登记的实验](#运行证据)。记录包括失败与复测，不等于全部通过。"
              "未登记、只有操作步骤或待执行计划均不计入。", "",
              *readability.overview(root, audit.articles, link),
              *management.summary(audit.management, link),
              "## 运行证据", "",
              f"本地实跑关联 {by_kind['local']} 篇，仓库 CI 关联 {by_kind['ci']} 篇，"
              f"其中 {shared} 篇同时具备两类记录。概览按正文去重。", "",
              f"GameDevMind CI 关联 {len(ci_sources[KB])} 篇，Demo 的 Unity CI 关联 {len(ci_sources[DEMO])} 篇，"
              f"两仓重叠 {len(ci_sources[KB] & ci_sources[DEMO])} 篇。"
              "同一次集成运行可以支持多个问题，覆盖篇数与独立实验次数分别统计。", ""]
    lines += ["### 验证深度与有效性", "",
              "按正文统计各层的登记范围，同一篇可以出现在多层。组件集成包括本地文件、回环或测试数据库。"
              "桌面 Player 不计入移动真机。没有登记只表示缺少相应证据。", "",
              "| 验证层级 | 关联正文 | 证据可说明的范围 |", "|---|---:|---|"]
    scope = {"example": "给定输入和反例下的规则结果", "component": "实测组件之间的数据交接和故障行为",
             "unity": "指定 Editor 或桌面 Player 的断言与采样",
             "device": "指定设备、系统和构建的运行记录", "live": "已审查的线上环境、流量范围与观察窗口"}
    for key, title in LEVELS.items():
        total = sum(any(e["level"] == key for e in a.evidence) for a in audit.articles)
        lines.append(f"| {title} | {total} | {scope[key]} |")
    lines += ["", "本地记录保留历史结果。知识库 CI 按记录提交核对示例、测试和相关命令的内容摘要。"
              "Unity CI 按固定提交核对归档和阶段表。外部链接、主线变化与产物保留状态见"
              "[在线复核](https://github.com/gonglei007/GameDevMind/actions/workflows/evidence-health.yml)。"
              "静态报告不保证外部服务当前可用。", ""]
    if has_ci:
        lines += ["### 人工复核队列", "",
                  "[集中到期风险](#集中到期风险) · [分批复测排期](#分批复测排期) · [逐条登记](#运行证据复测计划)", "",
                  "以下为台账依据。作业异常、外部主线变化、下载期限与临期催办见"
                  "[在线巡检摘要](https://github.com/gonglei007/GameDevMind/actions/workflows/evidence-health.yml)。", ""]
        if audit.reviews:
            missing = sum(not r["due"] for r in audit.reviews)
            lines.append(f"- **版本资料**　{missing} 篇尚未登记下次复核日。查看[历史技术复核](#历史技术复核)和"
                         "[来源巡检](https://github.com/gonglei007/GameDevMind/actions/workflows/version-source-health.yml)，"
                         "核实拒访、跳转和版本差异。")
        if ci_sources[DEMO]:
            lines.append("- **Unity**　单独安排授权 runner，核对锁文件、Demo 主线和原始归档。"
                         "桌面运行和 APK 构建不能替代真机冷启动。")
        if not any(e["level"] == "device" for a in audit.articles for e in a.evidence):
            lines.append("- **移动真机**　尚无登记。取得设备后单独记录机型、包摘要、冷启动和退出结果。")
        if audit.management:
            signed = sum(bool(r["note"]) for r in audit.management)
            lines.append(f"- **真实项目**　管理交付已登记签收 {signed}/{len(audit.management)} 篇。"
                         "复核原始交付与签收材料，模板演练不计入。")
        lines += ["- **独立验证**　依据下表先复核仅有一轮 CI 的正文，优先增加不同环境或不同故障条件的实测。", ""]
    lines += independence(audit.articles)
    lines += review_schedule(audit.articles, link)
    if audit.reviews:
        exercises = {(r["due"] is not None, r["exercise"]) for r in audit.reviews if r["exercise"]}
        covered = sum(bool(item["exercise"]) for item in audit.reviews)
        lines += ["### 历史技术复核", "",
                  f"复核 {len(audit.reviews)} 篇，{covered} 篇关联 {len(exercises)} 个版本实验，"
                  f"另 {len(audit.reviews) - covered} 篇仅核对资料。"
                  "同轮共用实验按名称去重。仅核对资料不增加运行篇数，其他主题的既有实验不计入本表。", ""]
        for second, name, record in [(False, "第一轮", REVIEW_RECORD), (True, "第二轮", versions.GUIDE)]:
            items = [r for r in audit.reviews if bool(r["due"]) == second]
            if not items:
                continue
            tested = sum(bool(r["exercise"]) for r in items)
            lines += [f"**{link(name, record)}**　{len(items)} 篇，{tested} 篇有运行对照，"
                      f"{len(items) - tested} 篇仅核对资料。", ""]
            if second:
                lines += ["Windows 和 Linux 各运行一次。模块、栈映射和 TCP 为组件验证，"
                          "追击意图为规则样例。四项共用一个 CI 作业。", ""]
            lines += ["| 正文 | 版本与依据 | 本轮验证 |" + (" 复核日 → 下次复核 |" if second else ""),
                      "|---|---|---|" + ("---|" if second else "")]
            for item in items:
                page = link(item["title"], item["path"], "版本复核")
                scope = item["exercise"]
                proof = link(scope, record, scope) if scope else "资料核对"
                dates = f" {item['reviewed']} → {item['due']} |" if second else ""
                lines.append(f"| {page} | [{item['version']}]({item['source']}) | {proof} |{dates}")
            lines.append("")
    lines += audit.udp_summary
    lines += audit.settlement_summary
    lines += audit.failure_summary
    if audit.cross_cases:
        topics = {i for case in audit.cross_cases for i in case["topics"]}
        total = sum(len(case["required"]) for case in audit.cross_cases)
        lines += ["### 跨模块综合案例", "",
                  f"{len(audit.cross_cases)} 个案例关联 {len(topics)} 篇正文，Editor 与 Windows Player 各核对 "
                  f"{total} 条不同断言。它们来自同一次[完整回归](工程实践/GGFramework工程验证.md#完整回归)，"
                  "已计入下方阶段结果，不重复累计。", "",
                  "| 案例 | 协作模块 | 阶段 | 每端断言 |", "|---|---|---|---:|"]
        for case in audit.cross_cases:
            name = link(case["title"], f"cases/{case['file']}.md")
            lines.append(f"| {name} | {'、'.join(case['modules'])} | `{case['stage']}` | {len(case['required'])} |")
        lines.append("")
    for article in audit.articles:
        for item in article.evidence:
            if "android" not in item:
                continue
            build = item["android"]
            if (root / perf.RAW).is_file():
                sample = json.loads((root / perf.RAW).read_bytes())
                stats = perf.summarize(sample)
                lines += ["### Windows Player 性能实测", "",
                          f"{item['date']} · `{item['revision'][:7]}` · {sample['gpu']} · "
                          "D3D11 · 1280 × 720 · 四组逐帧对照 3,200 帧，另有 8 次进退场、800 帧透明层绘制。"
                          "与桌面回归共用一次 CI，单独启动开发版 Player。", "",
                          "| 实验 | 工作段 P50 ms，A → B | 帧间隔 P95 ms，A → B |",
                          "|---|---:|---:|"]
                for case, label in perf.CASES.items():
                    a, b = stats[case, "A"], stats[case, "B"]
                    lines.append(f"| {label} | {a['p50']:.4f} → {b['p50']:.4f} | "
                                 f"{a['interval']:.4f} → {b['interval']:.4f} |")
                lines += ["", "**进场、透明特效与退场**　A 一次创建、四层叠加、延后释放。"
                          "B 分八帧创建、单层等亮、退场释放。各阶段分开计时，"
                          "四轮取中位数，绘制按每侧 400 帧统计。纹理计数只覆盖实验对象。", "",
                          perf.transition_table(sample)]
                lines += ["", link("实测、取舍与复现", perf.GUIDE.as_posix()) + " · "
                          + link("逐帧原始数据", perf.RAW.as_posix()) + " · "
                          + link("归档与作业", item["source"], "性能与渲染对照"), "",
                          "工作段为主线程调用的墙钟时间，包含等待。帧间隔不能当作 GPU 耗时，"
                          "开发版结果不外推到移动设备。", ""]
            if (root / receipt.RAW).is_file():
                trace = receipt.replay(json.loads((root / receipt.RAW).read_bytes()))
                checkpoints = trace["checkpoints"]
                counts = " → ".join(str(len(c["ledger"])) for c in checkpoints)
                lines += ["### Unity 客户端与服务端结算联调", "",
                          link("断线后如何确认结算", receipt.GUIDE.as_posix()) + " · "
                          + link("客户端观测与账本", receipt.RAW.as_posix()) + " · "
                          + link("作业与范围", item["source"], "结算断线联调"), "",
                          f"同一 Windows Player 连接 {len(checkpoints)} 个先后启动的服务端进程，"
                          f"记录 {len(trace['events'])} 次观测。各进程退出后，流水数为 {counts}。"
                          f"最终余额 {trace['events'][-1]['label']}。旧回执未覆盖新快照，同键冲突未入账。", "",
                          "与图形实验共用一次 CI。仅核对回环 TCP、SQLite 和 Text 组件值，"
                          "未覆盖真实支付、跨机故障或屏幕显示。", ""]
            if (root / motion.RAW).is_file():
                frames = motion.replay(json.loads((root / motion.RAW).read_bytes()))
                edges = [s for s in frames if not s["ray"] and s["hit"] > 0]
                lines += ["### Unity 角色碰撞与镜头恢复", "",
                          link("移动、遮挡与恢复实测", motion.GUIDE.as_posix()) + " · "
                          + link("逐步观测", motion.RAW.as_posix()) + " · "
                          + link("作业与范围", item["source"], motion.SCOPE), "",
                          f"Windows D3D11 两轮共 {len(frames)} 步，原位和修正后共 {len(frames)*2} 次像素读回。"
                          f"中心射线未中、球扫命中 {len(edges)} 步。"
                          f"角色退离侧墙后，镜头恢复至 {frames[-1]['arm']:.2f} 米。", "",
                          "物理、摄像机控制和角色共用这次作业。验证了固定场景的几何与色块可见性，"
                          "未测动画、真机或镜头舒适度。", ""]
            if (root / pursuit.RAW).is_file():
                trials = pursuit.replay(json.loads((root / pursuit.RAW).read_bytes()))
                lines += ["### Unity 游戏 AI 寻路与目标恢复", "",
                          link("绕障、停追与重新寻路", pursuit.GUIDE.as_posix()) + " · "
                          + link("逐条轨迹", pursuit.RAW.as_posix()) + " · "
                          + link("作业与范围", item["source"], pursuit.SCOPE), "",
                          f"两轮反向追击共 {sum(len(t['rows']) for t in trials)} 条记录。"
                          f"目标丢失后共待机 {sum(t['idle'] for t in trials)} 帧，"
                          f"最大漂移 {max(t['drift'] for t in trials):.3f} 米。"
                          f"撤障后均穿过原障碍区，最大到达误差约为 {max(t['error'] for t in trials):.3f} 米。", "",
                          "与角色和镜头共用一次 CI。感知由脚本触发，未测视野判断、群体避让或移动设备。", ""]
            if (root / audio.RAW).is_file():
                rounds = audio.replay(json.loads((root / audio.RAW).read_bytes()))
                drift = max(abs(t[k] - t["paused"]) for t in rounds for k in ("held", "partial"))
                progress = min(t["resumed"] - t["unpaused"] for t in rounds)
                advance = min(t["afterUnload"] - t["beforeUnload"] for t in rounds)
                lines += ["### Unity 声音并发与切场释放", "",
                          link("声源抢占、暂停与恢复", audio.GUIDE.as_posix()) + " · "
                          + link("播放游标与清场记录", audio.RAW.as_posix()) + " · "
                          + link("作业与范围", item["source"], audio.SCOPE), "",
                          f"业务声源池完成 {len(rounds)} 轮抢占与复用。背景音通道暂停期间游标最大偏移 {drift} 个采样点，"
                          f"恢复后至少前进 {progress} 个采样点。对比旧场景卸载前后，新场景共享片段的游标"
                          f"至少前进 {advance} 个采样点。最终跟踪到的残留对象共 {sum(t['remaining'] for t in rounds)} 个。", "",
                          "与追击实验共用一次 CI。Windows Player 使用静音 PCM 观测播放游标，未测听感、设备输出或引擎全局并发上限。", ""]
            if (root / life.RAW).is_file():
                trace = json.loads((root / life.RAW).read_bytes())
                visits = life.replay(trace)
                lines += ["### Unity 场景生命周期与状态恢复", "",
                          link("切场与复用实测", life.GUIDE.as_posix()) + " · "
                          + link("逐次记录", life.RAW.as_posix()) + " · "
                          + link("作业与范围", item["source"], life.SCOPE), "",
                          f"Windows Player 加载并卸载房间 {len(visits)} 次，只创建 {trace['created']} 个角色。"
                          f"{sum(v['restored'] for v in visits)} 次回访按房间恢复位置和生命值。"
                          f"闲置期间拒绝 {sum(v['idleBlocked'] for v in visits)} 次旧命令，"
                          f"再次租用后拒绝 {sum(v['staleBlocked'] for v in visits)} 次。"
                          f"清池后剩余 {trace['pooled']} 个池对象和 {trace['listeners']} 个广播订阅。", "",
                          "两轮使用同一场景模板与进程内存档，未测重启恢复或并发加载。与声音实测共用一次 CI。", ""]
            if (root / leases.RAW).is_file():
                trials = leases.replay(json.loads((root / leases.RAW).read_bytes()))
                lines += ["### Unity 共享资源与异步取消", "",
                          link("共享与取消实测", leases.GUIDE.as_posix()) + " · "
                          + link("分组记录", leases.RAW.as_posix()) + " · "
                          + link("作业与范围", item["source"], leases.SCOPE), "",
                          f"Windows Player 完成 {len(trials)} 轮相反顺序的归还，"
                          f"共发起 {sum(t['reads'] for t in trials)} 次异步读取。"
                          f"已取消的等待者收到 {sum(t['cancelled'] for t in trials)} 次回调，"
                          f"旧组迟到的副本销毁 {sum(t['oldGone'] for t in trials)} 份。"
                          "两轮持有数均为 2 → 1 → 0，最后归还后包内原件仍可读，卸载后失效。", "",
                          "与场景实测共用一次 CI。使用本地文本资源，未验证物理读取消、图集或设备内存回落。", ""]
            if (root / middleware.RAW).is_file():
                trials = middleware.replay(json.loads((root / middleware.RAW).read_bytes()))
                lines += ["### Unity 插件初始化与回调隔离", "",
                          link("初始化与重进实测", middleware.GUIDE.as_posix()) + " · "
                          + link("逐轮记录", middleware.RAW.as_posix()) + " · "
                          + link("作业与范围", item["source"], middleware.SCOPE), "",
                          f"在初始化中和登录中分别退出。工作线程共投递 {sum(t['posted'] for t in trials)} 条通知，"
                          f"主线程处理 {sum(t['pumped'] for t in trials)} 条。"
                          f"两个新会话各重试一次初始化，各接受一次登录。共销毁 {sum(t['destroyed'] for t in trials)} 个宿主，"
                          f"插件释放 {sum(t['disposed'] for t in trials)} 次，队列剩余 {sum(t['queued'] for t in trials)} 条。", "",
                          "使用 GGUser Channels 和测试适配器，与资源实测共用一次 CI。未接入厂商原生 SDK、真实帐号或支付。", ""]
            if (root / imports.RAW).is_file():
                trace = json.loads((root / imports.RAW).read_bytes())
                observations = imports.replay(trace)
                lines += ["### Unity 资源导入与错误恢复", "",
                          link("资源导入实测", imports.GUIDE.as_posix()) + " · "
                          + link("逐次读回", imports.RAW.as_posix()) + " · "
                          + link("作业与范围", item["source"], imports.SCOPE), "",
                          f"两个 Editor 进程共读回 {len(observations)} 次。拒收 {trace['rejectedWidth']}×{trace['rejectedHeight']} "
                          f"候选图，写入目标 {trace['writes']} 次，回滚 {trace['restores']} 次。"
                          "重开时读到原图，重试后读到新图，预制体始终指向原 GUID。", "",
                          "使用临时 PNG 与 RawImage 预制体。只验证捕获异常后的单文件恢复，与 Player 实验共用一轮 CI。", ""]
            if (root / scopes.RAW).is_file():
                rounds = scopes.replay(json.loads((root / scopes.RAW).read_bytes()))
                shop_count = len(scopes.SHOP)
                timing = scopes.shop_timing(json.loads((root / journey.DESKTOP).read_bytes()))
                lines += ["### Unity 实现替换与作用域隔离", "",
                          link("作用域隔离实测", scopes.GUIDE.as_posix()) + " · "
                          + link("逐页响应", scopes.RAW.as_posix()) + " · "
                          + link("作业与范围", item["source"], scopes.SCOPE), "",
                          f"两轮分别从内存换到文件、从文件换回内存。共拒绝 {sum(t['rejected'] for t in rounds)} 次版本不符的读取，"
                          f"忽略 {sum(t['ignored'] for t in rounds)} 次过期回调，释放 {sum(t['releases'] for t in rounds)} 个页面。"
                          f"第二轮捕获 {rounds[1]['errors']} 个预设清理异常。两轮停止后订阅与测试对象均归零。", "",
                          f"Editor 的商店阶段耗时 {timing['phaseMs']} ms，共 {timing['delta']} 条断言，"
                          f"其中 {shop_count} 条验证图标批次，Player 也逐项通过这 {shop_count} 条。"
                          "记录与双向替换实验共用一次 CI。阶段耗时包含测试等待，不能当作加载性能。", ""]
            if (root / rename.RAW).is_file():
                observations = rename.replay(json.loads((root / rename.RAW).read_bytes()))
                lines += ["### Unity 批量改名与引用保持", "",
                          link("编辑器实测", rename.GUIDE.as_posix()) + " · "
                          + link("移动与槽位记录", rename.RAW.as_posix()) + " · "
                          + link("作业与范围", item["source"], rename.SCOPE), "",
                          f"三次启动 Editor，共 {len(observations)} 次观测。重名和占用均在移动前拦截。"
                          f"第 {observations[3]['moves']} 步后注入异常，逆序恢复，重开后互换成功。"
                          "两个材质槽始终保留原 GUID。与其他 Unity 实验共用一轮 CI，未测进程强杀。", ""]
            if (root / delivery.RAW).is_file():
                checks = delivery.replay(json.loads((root / delivery.RAW).read_bytes()))
                lines += ["### Unity 资源依赖与交付验收", "",
                          link("数字内容生产实测", delivery.GUIDE.as_posix()) + " · "
                          + link("依赖与验收记录", delivery.RAW.as_posix()) + " · "
                          + link("作业与范围", item["source"], delivery.SCOPE), "",
                          f"两个 Editor 进程共 {len(checks)} 次观测。改动共享贴图或其导入设置均影响 A 和 B，C 保持不变。"
                          "漏交贴图与错绑均未覆盖初版，修复后重开仍匹配新版。只验临时目录内的静态依赖和清单，"
                          "与其他 Unity 实验共用一轮 CI。", ""]
            if (root / candidate.RAW).is_file():
                checks = candidate.replay(json.loads((root / candidate.RAW).read_bytes()))
                lines += ["### Unity 候选资源复核与交付隔离", "",
                          link("候选图复核实测", candidate.GUIDE.as_posix()) + " · "
                          + link("入库与交付记录", candidate.RAW.as_posix()) + " · "
                          + link("作业与范围", item["source"], candidate.SCOPE), "",
                          f"两个 Editor 进程共 {len(checks)} 次观测。换图或只换来源时拦截旧审批。"
                          "新版入库后，含模拟备注的包未替换旧版。重建后只读到一张图。"
                          "使用固定图样和模拟复核记录，未验证模型或授权。与其他 Unity 实验共用一轮 CI。", ""]
            if (root / boot.RAW).is_file():
                rows = boot.replay(json.loads((root / boot.RAW).read_bytes()))
                lines += ["### Unity 客户端启动与退出恢复", "",
                          link("启动与恢复实测", boot.GUIDE.as_posix()) + " · "
                          + link("九次观测", boot.RAW.as_posix()) + " · "
                          + link("作业与范围", item["source"], boot.SCOPE), "",
                          f"五次启动共 {len(rows)} 个检查点。取消后及退出后共拒收 {rows[-1]['staleRejected']} 次迟到会话。"
                          f"销毁 {rows[-1]['ownersDestroyed']} 个宿主后，实验对象与订阅均归零。"
                          "使用受控会话，与完整启动断言共用一轮 CI。", ""]
            guide = journey.GUIDE.as_posix()
            phone = item.get("phone")
            status = ("真机两轮冷启动未执行（`NotRun`）。" if not phone else
                      link("两次冷启动通过", journey.PHONE.as_posix()) + " · "
                      + link("对应本地构建", journey.LOCAL.as_posix()) + "。")
            lines += ["### GGFramework 完整业务流程", "",
                      link("从登录到连续重玩", guide) + " · " + link("逐条断言", journey.DESKTOP.as_posix()), "",
                      f"Editor 与 Windows Player 各 {journey.STARTUP_COUNT} 条启动断言"
                      f"（含 {len(journey.ORDER)} 条顺序检查）和 {journey.HOT_COUNT} 条热更相关断言。"
                      + link("协程回退", journey.COROUTINE.as_posix())
                      + f"在另一份检出中移除可选依赖，两端各 {journey.FALLBACK_COUNT} 条启动断言。"
                      "五条路径共用同一轮 CI，后台事件由测试触发，三局训练使用回环积分。", "",
                      " · ".join(link(t, guide, t) for t in journey.PATHS), "",
                      "### Android ARM64 IL2CPP 构建", "",
                      f"{item['date']} · `{item['revision'][:7]}` · {link(article.title, article.path)}", "",
                      f"开发 APK 已通过签名、原生库（含 ToLua）、元数据和 {build['fixtureCount']} 个样本文件检查，"
                      f"共 {build['bytes']:,} 字节。{status}构建本身不增加移动真机覆盖数。", "",
                      link("构建与真机边界", item["source"], "android-构建与真机验证") + " · "
                      + link("开发包摘要", ANDROID_REPORT.as_posix()) + " · " + link("真机复测", guide, "真机复测"), ""]
    runs = defaultdict(list)
    for a in audit.articles:
        for item in a.evidence:
            runs[(item["source"], item["record"], item["version"], item["environment"],
                  item["date"], item["revision"])].append((a, item))
    for (source, record, version, environment, date, revision), rows in runs.items():
        first = rows[0][1]
        provenance = f"{date} · `{revision[:7]}`"
        if first["kind"] == "ci":
            url = f"https://github.com/{first['repository']}/actions/runs/{first['run_id']}/attempts/{first['attempt']}"
            provenance += f" · [CI {first['run_id']} / 第 {first['attempt']} 次]({url})"
        lines += [f"### {Path(source).stem} · {environment} · {version}", "",
                  f"{provenance} · {first['boundary']}", "",
                  link("运行记录与限制", source, record) + "。表中数量按阶段统计，多个主题可共用同一阶段。", "",
                  "| 正文 | 级别 | 验证范围 | 阶段及结果 |", "|---|---|---|---|"]
        for a, item in rows:
            lines.append(f"| {link(a.title, a.path)} | {LEVELS[item['level']]} | {link(item['scope'], source, item['scope'])} | "
                         f"`{item['stage']}` · {item['result']} |")
        if first["kind"] == "ci" and first["repository"] == DEMO:
            lines += ["", "<details>", "<summary>核对 Unity 断言和产物</summary>", "",
                      "[桌面回归](工程实践/验证记录/Unity-Demo.json) · [性能实测](工程实践/验证记录/Windows-Performance.json) · "
                      "[结算联调](工程实践/验证记录/Unity-Settlement.json) · [角色与镜头](工程实践/验证记录/Unity-Motion.json) · "
                      "[NPC 追击](工程实践/验证记录/Unity-Pursuit.json) · "
                      "[声音并发](工程实践/验证记录/Unity-Audio.json) · "
                      "[安卓构建](工程实践/验证记录/Android-Demo.json)", ""]
            lines += [f"- {item['scope']}　`{item['witness']}`" for _, item in rows]
            lines += ["", "</details>"]
        lines.append("")
    if not runs:
        lines += ["暂无已登记的运行证据。", ""]
    for domain, rows in groups.items():
        lines += [f"## {domain}", ""]
        if domain == "管理能力" and audit.management:
            lines += ["评审管理实践时先看[管理交付材料](#管理交付材料)。下表仅列配套实验的验证深度。", ""]
        lines += ["| 正文 | 指南 | 配套 | 最高层级 / CI 轮数 | 运行范围 |", "|---|---|---|---|---|"]
        for a in rows:
            practice = link(str(len(a.practice)) + " 项", a.path, "延伸实践") if a.practice else "—"
            proof = " · ".join(link(("CI " if e["kind"] == "ci" else "本地 ") + e["scope"],
                                    e["source"], e["record"] if e["repository"] == DEMO and e["kind"] == "ci"
                                    and e["stage"] in STAGES else e["scope"]) for e in a.evidence)
            lines.append(f"| {link(a.title, a.path)} | {'有' if a.guide else '—'} | {practice} | "
                         f"{LEVELS.get(depth(a), '—')} / {len(ci_runs(a))} | {proof or '—'} |")
        lines += ["", "[回到概览](#覆盖概览)", ""]
    return "\n".join(lines)


def main(root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="Refresh the report after structural checks pass")
    mode.add_argument("--check", action="store_true", help="Read-only check (default)")
    parser.add_argument("--summary", type=Path, help="Append a review queue to the GitHub Actions summary")
    parser.add_argument("--json", action="store_true", help="Emit the full inventory and findings on stdout")
    args = parser.parse_args()
    audit = audit_content(root)
    target = root / REPORT
    content = render(audit, root)
    if args.write:
        if not audit.errors:
            target.write_text(content, encoding="utf-8", newline="\n")
    elif not target.is_file() or target.read_text(encoding="utf-8-sig") != content:
        audit.errors.append(Finding("stale-report", REPORT.as_posix(), 1,
                                    "请运行 python tools/check/check_quality.py --write"))
    totals = f"{len(audit.articles)} 篇正文，{len(audit.errors)} 项错误，{len(audit.warnings)} 项人工复核"
    messages = [f"{item.path}:{item.line} [{item.rule}] {item.message}"
                for item in audit.errors + audit.warnings]
    if args.json:
        print(json.dumps(asdict(audit), ensure_ascii=False, indent=2))
    else:
        print(totals)
        for msg in messages:
            print("  " + msg)
    if args.summary:
        with args.summary.open("a", encoding="utf-8") as f:
            f.write(f"## 内容质量检查\n\n{totals}。review- 开头的提示不阻断合并。\n\n")
            if messages:
                f.write("<pre>" + escape("\n".join(messages[:60])) + "</pre>\n")
                if len(messages) > 60:
                    f.write("\n其余条目见检查日志。\n")
    return int(bool(audit.errors))


if __name__ == "__main__":
    raise SystemExit(main())
