"""Validate the raw trace without a database or third-party packages."""
import re


def verify(data):
    def equal(actual, expected, stage):
        if actual != expected:
            raise ValueError(f"{stage}: {actual!r} != {expected!r}")

    first, second = "S1/M1/R1", "S1/M2/R1"
    empty = [[0, 0], []]
    one = [[10, 1], [[first, 10, 10, 1]]]
    both = [[30, 2], [*one[1], [second, 20, 30, 2]]]
    equal(data["gateway"], [70, 2, "stale"], "session fencing")
    equal(data["room"], ["saved", 71, "conflict", 10], "room replay")
    msg = data["timeout"][0][0]
    equal(data["timeout"], [[msg, "55P03"], [[msg, 1]]], "lock timeout")
    equal(data["rollback"], [72, empty, [[msg, 2]]], "uncommitted")
    equal(data["unknown"], [73, one, [[msg, 3]]], "committed before ACK")
    equal(data["takeover"], [[msg, "replay", 10, 1], one, [], []], "redelivery")
    equal(data["warm"], ["refill", 10, 1], "initial read")
    equal(data["cacheExit"], -9, "cache SIGKILL")
    equal(data["offline"], [["database", 10, 1], ["database", 30, 2]], "fallback")
    ids, results, state = data["parallel"]
    bad = data["conflict"][0]
    deliveries = [msg, *ids, bad]
    if len(ids) != 2 or len(set(deliveries)) != 4 or not all(
            re.fullmatch(r"[0-9]+-[0-9]+", v) for v in deliveries):
        raise ValueError("distinct stream IDs required")
    equal(sorted(r[0] for r in results), sorted(ids), "delivery coverage")
    equal(sorted(r[1:] for r in results), [["granted", 30, 2], ["replay", 30, 2]], "dedup")
    equal(state, both, "parallel ledger")
    equal(data["conflict"], [bad, [bad, "conflict"]], "wrong amount")
    equal(data["rebuild"], [1, ["refill", 30, 2], 0, ["hit", 30, 2], ["pending"]], "rank")
    equal(data["final"], [[[first, 10], [second, 20]], both, [],
                          [[bad, second, 200]], []], "reconciliation")
