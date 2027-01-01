"""Scheduled only. Do not fetch third-party URLs in pull requests."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urldefrag, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

HOSTS = set("""
gcc.gnu.org docs.unity3d.com learn.microsoft.com www.centos.org developer.apple.com
www.unrealengine.com developer.android.com nodejs.org developer.mozilla.org github.com
www.rfc-editor.org openal.org www.openal.org xiph.org www.xiph.org www.spp.gov.cn
eur-lex.europa.eu support.google.com
""".split())


def allowed(url):
    parsed = urlsplit(url)
    return parsed.scheme == "https" and parsed.netloc in HOSTS


class SourceRedirect(HTTPRedirectHandler):
    max_redirections = 3

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise ValueError("redirect outside source list")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, retry=True):
    if not allowed(url):
        return "来源域名待确认"
    try:
        request = Request(url, headers={"User-Agent": "GameDevMind-reference-check/1.0"})
        with build_opener(SourceRedirect).open(request, timeout=10) as response:
            if not response.read(1):
                return "响应为空"
            return "可访问" if response.geturl() == url else "跳转需核对"
    except HTTPError as exc:
        exc.close()
        return f"HTTP {exc.code}"
    except ValueError as exc:
        return type(exc).__name__
    except (OSError, HTTPException) as exc:
        return fetch(url, retry=False) if retry else type(exc).__name__


def plan(specs, today):
    urls, due = {}, []
    for ident, spec in specs.items():
        for url in (spec["source"], *spec.get("references", [])):
            urls.setdefault(urldefrag(url).url, set()).add(ident)
        if "next_review" in spec:
            days = (date.fromisoformat(spec["next_review"]) - today).days
            if days <= 14:
                due.append(f"{ident} {'已到复核日' if days <= 0 else '即将复核'} {spec['next_review']}")
    return urls, due


def review(specs, today):
    urls, warnings = plan(specs, today)
    body = ["| 正文 | 官方来源 | 可访问性 |", "|---|---|---|"]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for url, status in zip(urls, pool.map(fetch, urls), strict=True):
            ids = "、".join(sorted(urls[url]))
            body.append(f"| {ids} | [{urlsplit(url).hostname}]({url}) | {status} |")
            if status != "可访问":
                warnings.append(f"{ids} {status} {url}")
    return len(urls), warnings, body


def main():
    specs = json.loads(Path(__file__).with_name("version_reviews.json").read_text(encoding="utf-8"))
    today = datetime.now(timezone(timedelta(hours=8))).date()
    count, warnings, body = review(specs, today)
    for message in warnings:
        print(f"::warning::{message}")
    lines = [f"## 版本来源巡检 · {today}", "",
             f"{len(specs)} 篇，{count} 个来源，{len(warnings)} 项需复核。"
             "可访问仅表示取得非空响应。跳转、拒访和超时需人工核实，日期提醒仅覆盖已登记计划。", "",
             *["- " + msg for msg in warnings], "", *body]
    print("\n".join(lines))
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            out.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
