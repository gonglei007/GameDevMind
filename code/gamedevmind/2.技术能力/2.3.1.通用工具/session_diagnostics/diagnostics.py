"""Only use the file exercises with small, trusted, private scratch directories."""
from math import ceil, isfinite
from pathlib import Path
import unicodedata


def manifest(root):
    """Flat directory of UTF-8 text files, compare after newline normalization."""
    rows = {}
    for p in sorted(Path(root).iterdir()):
        if p.is_symlink() or not p.is_file():
            raise ValueError("plain files only")
        rows[p.name] = p.read_text(encoding="utf-8")
    return rows


def compare(left, right):
    a, b = manifest(left), manifest(right)
    return (sorted(a.keys()-b.keys()), sorted(b.keys()-a.keys()),
            sorted(k for k in a.keys() & b.keys() if a[k] != b[k]))


def frame_delta(off, on):
    def keyed(rows):
        data = {}
        for frame, ms in rows:
            if frame in data or not isfinite(ms) or ms < 0:
                raise ValueError("invalid frame")
            data[frame] = ms
        return data

    a, b = keyed(off), keyed(on)
    if not a or a.keys() != b.keys():
        raise ValueError("frame sets differ")
    delta = sorted(b[k]-a[k] for k in a)
    return delta[ceil(.5*len(delta))-1], delta[ceil(.95*len(delta))-1]


def spans(duration, intervals):
    """One request, one monotonic clock, offsets in milliseconds."""
    if not isfinite(duration) or duration < 0:
        raise ValueError("invalid duration")
    end = covered = summed = 0
    for start, stop in sorted(intervals):
        if not 0 <= start <= stop <= duration:
            raise ValueError("span outside request")
        summed += stop - start
        covered += max(0, stop-max(start, end))
        end = max(end, stop)
    return summed, covered, duration-covered


def exits(graph, entry, terminal):
    if entry not in graph or terminal not in graph or graph[terminal]:
        raise ValueError("invalid endpoints")
    incoming = {k: set() for k in graph}
    for src, targets in graph.items():
        for dst in targets:
            if dst not in graph:
                raise ValueError("unknown target")
            incoming[dst].add(src)

    def reach(edges, start):
        pending, seen = [start], set()
        while pending:
            node = pending.pop()
            if node not in seen:
                seen.add(node)
                pending.extend(edges[node])
        return seen

    live = reach(graph, entry)
    return sorted(graph.keys() - live), sorted(live - reach(incoming, terminal))


def archive(source, dest, plan, *, apply=False):
    """Flat files in separate existing folders. Never delete sources or overwrite."""
    src, dst = Path(source), Path(dest)
    if src.samefile(dst):
        raise ValueError("separate folders required")

    def key(name):
        return unicodedata.normalize("NFC", name).casefold()

    def plain(name):
        return (name not in ("", ".", "..") and not name.endswith((" ", "."))
                and not any(c in name for c in '/\\:') and Path(name).name == name)

    if any(not plain(a) or not plain(b) for a, b in plan.items()):
        raise ValueError("flat names only")
    inputs = list(src.iterdir())
    if set(plan) != {p.name for p in inputs} or any(p.is_symlink() or not p.is_file() for p in inputs):
        raise ValueError("incomplete source list")
    existing = list(dst.iterdir())
    names = {key(p.name): p for p in existing}
    if len(names) != len(existing) or len({key(n) for n in plan.values()}) != len(plan):
        raise ValueError("ambiguous names")
    pending = {}
    for old, new in sorted(plan.items()):
        data = (src / old).read_bytes()
        target = names.get(key(new))
        if target is None:
            pending[new] = data
        elif (target.name != new or target.is_symlink() or not target.is_file()
              or target.read_bytes() != data):
            raise FileExistsError(new)
    if apply:
        for name, data in pending.items():
            with (dst / name).open("xb") as stream:
                stream.write(data)
    return list(pending)
