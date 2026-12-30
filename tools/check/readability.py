"""从正文的 Markdown 结构生成复核线索，不为可读性打分。"""
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import median

from markdown_it import MarkdownIt

MARKDOWN = MarkdownIt("commonmark").enable("table")


@dataclass
class Metrics:
    tables: int = 0
    single_column: int = 0
    single_row: int = 0
    repeated_headers: int = 0
    adjacent_pairs: int = 0
    table_chars: int = 0
    chars: int = 0
    toc: bool = False


def measure(text: str) -> Metrics:
    result = Metrics()
    lines = text.splitlines()
    headers = set()
    previous_end = None
    in_table = in_header = in_toc = False
    for token in MARKDOWN.parse(text):
        kind = token.type
        if kind == "table_open":
            start, end = token.map
            if previous_end is not None and not any(line.strip() for line in lines[previous_end:start]):
                result.adjacent_pairs += 1
            previous_end = end
            result.tables += 1
            in_table = True
            header = []
            rows = 0
        elif kind == "thead_open":
            in_header = True
        elif kind == "thead_close":
            in_header = False
            result.single_column += len(header) == 1
            result.repeated_headers += tuple(header) in headers
            headers.add(tuple(header))
        elif kind == "tr_open" and in_table and not in_header:
            rows += 1
        elif kind == "table_close":
            result.single_row += rows == 1
            in_table = False
        elif kind == "heading_open":
            in_toc = lines[token.map[0]].strip().lstrip("#").strip() == "目录"
        elif kind == "inline":
            visible = "".join(c.content for c in token.children if c.type in ("text", "code_inline"))
            compact = "".join(visible.split())
            result.chars += len(compact)
            if in_table:
                result.table_chars += len(compact)
                if in_header:
                    header.append(compact)
            if in_toc and any(c.type == "link_open" and (c.attrGet("href") or "").startswith("#")
                              for c in token.children):
                result.toc = True
    return result


def inventory(root, paths):
    return {p: measure((root / p).read_text(encoding="utf-8-sig")) for p in paths}


def overview(root, articles, link):
    if not articles:
        return []
    stats = inventory(root, [a.path for a in articles])
    rows = list(stats.values())
    share = 100 * sum(r.table_chars for r in rows) / max(1, sum(r.chars for r in rows))
    repeated = sorted((a for a in articles if stats[a.path].repeated_headers),
                      key=lambda a: (-stats[a.path].repeated_headers, a.path))
    examples = "、".join(f"{link(a.title, a.path)}（{stats[a.path].repeated_headers} 张）"
                        for a in repeated[:3])
    return [
        "## 正文可读性", "",
        f"- **阅读路径**　{sum(r.toc for r in rows)}/{len(rows)} 篇有带页内链接的目录。"
        f"共 {sum(r.tables for r in rows)} 张表，每篇中位数 {median(r.tables for r in rows):g} 张，"
        f"表格占正文行内文字的 {share:.1f}%。",
        f"- **复核线索**　单列表 {sum(r.single_column for r in rows)} 张，"
        f"只有一行数据的表 {sum(r.single_row for r in rows)} 张，"
        f"相邻表格 {sum(r.adjacent_pairs for r in rows)} 对，"
        f"同篇重复表头 {sum(r.repeated_headers for r in rows)} 张。各项可重叠。",
        *([f"- **抽查重复表头**　{examples}。先判断读者是否需要反复对照相同维度。"] if examples else []),
        "", "这些指标只用于定位阅读负担，不参与成熟度分级。"
        "[统计口径与逐篇明细](../tools/check/README.md#正文可读性)", "",
    ]


if __name__ == "__main__":
    import json
    from content_catalog import build_catalog

    root = Path(__file__).resolve().parents[2]
    docs = build_catalog(root)["docs"]
    parents = {d["parent"] for d in docs}
    paths = sorted(d["p"] for d in docs if d["parent"] and d["p"] not in parents)
    print(json.dumps({p: asdict(m) for p, m in inventory(root, paths).items()}, ensure_ascii=False, indent=2))
