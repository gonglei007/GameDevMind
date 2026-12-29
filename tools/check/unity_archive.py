"""Preserve the exact public Unity artifact at registration. Never extract or repackage it."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import stat
import subprocess
from zipfile import BadZipFile, ZipFile
from zlib import error as ZlibError

ARCHIVES = Path("tools/check/archives/unity")
ROOT = Path(__file__).resolve().parents[2]
REPO = "gonglei007/GGFramework-Demo"
LIMIT = 16 * 1024 * 1024


def archive_path(run):
    artifact = run["artifact"]
    ids = run["run_id"], run["attempt"], artifact["id"]
    if (run["repository"] != REPO or any(type(n) is not int or n <= 0 for n in ids)
            or not re.fullmatch("[0-9a-f]{40}", run["revision"])
            or not re.fullmatch("sha256:[0-9a-f]{64}", artifact["digest"])):
        raise ValueError("Unity 归档来源或摘要无效")
    return ARCHIVES / ("%d-%d-%d.zip" % ids)


def download(run):
    """Only fetch the previously reviewed, pinned artifact, never the latest by name."""
    archive_path(run)
    artifact = run["artifact"]
    endpoint = f"repos/{REPO}/actions/artifacts/{artifact['id']}"

    def get(path):
        return subprocess.check_output(["gh", "api", "--hostname", "github.com", path], timeout=90)

    info = json.loads(get(endpoint))
    workflow = info["workflow_run"]
    if (info["id"] != artifact["id"] or info["digest"] != artifact["digest"]
            or info["name"] != "unity-regression-" + run["revision"]
            or workflow["id"] != run["run_id"] or workflow["head_sha"] != run["revision"]
            or workflow["head_branch"] != "main" or info["expired"] or not 0 < info["size_in_bytes"] <= LIMIT):
        raise ValueError("Actions 产物已过期或与登记不符")
    data = get(endpoint + "/zip")
    if len(data) != info["size_in_bytes"]:
        raise ValueError("下载长度不符")
    return data


def inspect_zip(data, digest, reports, root=None, *, revision=None):
    if len(data) > LIMIT or "sha256:" + sha256(data).hexdigest() != digest:
        raise ValueError("归档摘要错误")
    hashes = {}
    try:
        with ZipFile(BytesIO(data)) as package:
            names = package.namelist()
            if revision is not None and "results.json" not in reports:
                raise ValueError("归档清单缺少主报告")
            for name in reports:
                if names.count(name) != 1:
                    raise ValueError("缺少或重复 " + name)
            if len(names) != len(reports) or sum(f.file_size for f in package.infolist()) > LIMIT:
                raise ValueError("归档含额外文件或超出大小限制")
            for name, path in reports.items():
                info = package.getinfo(name)
                if (info.orig_filename != name or not re.fullmatch(r"[a-z-]+\.json", name)
                        or stat.S_IFMT(info.external_attr >> 16) not in (0, stat.S_IFREG)
                        or info.flag_bits & 1):
                    raise ValueError("归档成员无效 " + name)
                raw = package.read(info)
                if revision is not None and name == "results.json":
                    result = json.loads(raw)
                    if (not isinstance(result, dict) or result.get("repository") != REPO
                            or result.get("commit") != revision or result.get("result") != "Passed"):
                        raise ValueError("归档主报告与来源、提交或通过状态不符")
                if root is not None and raw.replace(b"\r\n", b"\n") != (root / path).read_bytes().replace(b"\r\n", b"\n"):
                    raise ValueError("归档文件不同 " + name)
                hashes[name] = sha256(raw).hexdigest()
    except (BadZipFile, ZlibError, NotImplementedError, EOFError) as exc:
        raise ValueError("ZIP 损坏或不支持") from exc
    return hashes


def metadata(run, data, hashes):
    return {"repository": REPO, "revision": run["revision"], "run_id": run["run_id"],
            "attempt": run["attempt"], "artifact": {k: run["artifact"][k] for k in ("id", "digest")},
            "size": len(data), "files": hashes}


def read_zip(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > LIMIT:
        raise ValueError(f"原始 ZIP 缺失或无效 {path.name}")
    return path.read_bytes()


def store_new(path, data):
    if path.is_symlink():
        raise ValueError("归档不允许符号链接")
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"不覆盖已有归档 {path.name}")
        return
    with path.open("xb") as output:
        output.write(data)


def preserve(root, run, reports, source=None):
    relative = archive_path(run)
    target = root / relative
    if target.parent.resolve() != root.resolve() / ARCHIVES:
        raise ValueError("归档目录不能重定向")
    if source is not None:
        data = read_zip(source)
    elif target.exists():
        data = read_zip(target)
    else:
        data = download(run)
    hashes = inspect_zip(data, run["artifact"]["digest"], reports, root, revision=run["revision"])
    record = json.dumps(metadata(run, data, hashes), indent=2, sort_keys=True) + "\n"
    target.parent.mkdir(parents=True, exist_ok=True)
    store_new(target, data)
    store_new(target.with_suffix(".json"), record.encode())
    run["artifact"]["archive"] = relative.as_posix()
    return relative


def verify(root, run, reports):
    """Audit the active registration and all older ZIP/manifest pairs without network access."""
    relative = archive_path(run)
    if run["artifact"].get("archive") != relative.as_posix():
        raise ValueError("原始 ZIP 路径与登记不符")
    folder = root / ARCHIVES
    if folder.resolve() != root.resolve() / ARCHIVES:
        raise ValueError("归档目录不能重定向")
    active = root / relative
    entries = set(folder.glob("*.zip")) | {p.with_suffix(".zip") for p in folder.glob("*.json")}
    for path in entries | {active}:
        manifest = path.with_suffix(".json")
        if manifest.is_symlink() or not manifest.is_file():
            raise ValueError("缺少归档清单 " + manifest.name)
        record = json.loads(manifest.read_bytes())
        if root / archive_path(record) != path:
            raise ValueError("归档清单来源有误")
        data = read_zip(path)
        current = path == active
        expected = run if current else record
        hashes = inspect_zip(data, expected["artifact"]["digest"],
                             reports if current else record["files"], root if current else None,
                             revision=expected["revision"])
        if record != metadata(expected, data, hashes):
            raise ValueError("归档清单或成员哈希不符 " + manifest.name)
    return relative.as_posix()


def register(root, source=None):
    from evidence import REGISTRY
    from player_performance import REPORTS
    registry = root / REGISTRY
    rows = json.loads(registry.read_bytes())
    run, = [row for row in rows if row.get("repository") == REPO and row.get("kind") == "ci"]
    previous = run["artifact"].get("archive")
    path = preserve(root, run, REPORTS, source)
    verify(root, run, REPORTS)
    if previous != path.as_posix():
        registry.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return path


if __name__ == "__main__":
    from evidence import REGISTRY
    from player_performance import REPORTS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Archive the registered ZIP from GitHub or --archive")
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    if args.archive and not args.write:
        parser.error("--archive requires --write")
    if args.write:
        register(ROOT, args.archive)
    current, = [row for row in json.loads((ROOT / REGISTRY).read_bytes())
                if row.get("repository") == REPO and row.get("kind") == "ci"]
    print("Verified", verify(ROOT, current, REPORTS), current["artifact"]["digest"], len(REPORTS), "reports")
