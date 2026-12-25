"""Shared calendar for the offline report, health check and main-only renewal."""
from collections import defaultdict
from datetime import timedelta

from evidence import KB, WARNING_DAYS, review_dates

PREPARE_DAYS = 30
URGENT_DAYS = 7
LIMIT = 3


def stage(days_left):
    if days_left <= 0:
        return "overdue"
    if days_left <= URGENT_DAYS:
        return "urgent"
    if days_left <= WARNING_DAYS:
        return "warning"
    if days_left <= PREPARE_DAYS:
        return "prepare"
    return "ok"


def queue(runs):
    return sorted((r for r in runs if r.get("kind") == "ci" and r["repository"] == KB),
                  key=lambda r: (r["date"], r["source"]))


def select(runs, today, preview):
    ordered = queue(runs)
    if preview:
        return ordered
    return [r for r in ordered if review_dates(r["date"])[0] <= today][:LIMIT]


def batches(runs, today=None):
    """Earliest daily batches, assuming previous PR merged before the next slot."""
    result = []
    slot = None
    for run in queue(runs):
        start, due = review_dates(run["date"])
        earliest = max(start, today) if today else start
        if slot is None or earliest > slot or len(result[-1]["sources"]) == LIMIT:
            slot = max(earliest, slot + timedelta(days=1)) if slot else earliest
            result.append(dict(day=slot.isoformat(), sources=[], due=due.isoformat(),
                               late=slot >= due))
        result[-1]["sources"].append(run["source"])
    return result


def concentration(runs):
    """Compare isolated expiry with loss of all dates up to each deadline."""
    groups = defaultdict(list)
    deadlines = defaultdict(set)
    for run in runs:
        if run.get("kind") != "ci":
            continue
        _, due = review_dates(run["date"])
        groups[due].append(run)
        for topic in run["topics"]:
            deadlines[topic].add(due)
    result = []
    for due, records in sorted(groups.items()):
        topics = sorted(t for t, days in deadlines.items() if due in days)
        result.append(dict(
            due=due.isoformat(), prepare=(due - timedelta(days=PREPARE_DAYS)).isoformat(),
            warn=(due - timedelta(days=WARNING_DAYS)).isoformat(),
            urgent=(due - timedelta(days=URGENT_DAYS)).isoformat(),
            groups=len(records), runs=len({(r["repository"], r["run_id"]) for r in records}),
            manual=[r["source"] for r in records if r["repository"] != KB],
            topics=topics, isolated=[t for t in topics if len(deadlines[t]) == 1],
            cumulative=sorted(t for t, days in deadlines.items() if max(days) <= due)))
    return result
