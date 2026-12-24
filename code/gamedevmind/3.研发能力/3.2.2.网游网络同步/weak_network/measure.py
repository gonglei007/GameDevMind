"""Recompute measurements from the endpoint logs, independently of the live predictor."""
from bisect import bisect_right
import math
from statistics import mean

COUNT, TICK, SEED = 40, 40000, 314159
CASES = [(p, 60) for p in ("baseline", "delay", "loss", "jitter", "reorder", "duplicate", "outage")]
CASES += [("baseline", fps) for fps in (30, 120)]


def direction(index):
    return 5 if index <= 20 else -3


def require(ok, message):
    if not ok:
        raise ValueError(message)


def p95(values):
    return sorted(values)[math.ceil(len(values) * .95) - 1]


def interpolate(points, target):
    """Past samples only. Never extrapolate beyond the most recent authority."""
    for (left, a), (right, b) in zip(points, points[1:]):
        if left <= target <= right:
            return a + (b - a) * (target - left) / (right - left)
    return None


def verify(row):
    client, server, relay = (row[key] for key in ("client", "server", "relay"))
    profile, fps = row["profile"], row["fps"]
    sent, received, frames = (client[key] for key in ("sent", "received", "frames"))
    times = [t for t, _, _ in sent]
    end = client["end"]
    require((profile, fps) in CASES and len(times) >= COUNT and times == sorted(times)
            and all(i*TICK <= t <= end for i, t in enumerate(times)), "send timeline")
    require(all(0 < size < 4096 and gen in (1, 2) for _, gen, size in sent), "datagram")
    require(all(t <= end and slot == t*fps//1000000 and 0 <= n <= COUNT
                for t, slot, n, _ in frames) and
            all(a[1] < b[1] for a, b in zip(frames, frames[1:])), "frame slots")
    require(frames[-1][2] == COUNT and end >= times[COUNT-1], "last input not presented")
    # Independent oracle for exactly-once ordered execution, including two impulses.
    path = [0]
    for i in range(1, COUNT + 1):
        path.append(path[-1] + direction(i) - 12*(i == 10) + 8*(i == 26))
    require(server["executed"] == [[i, path[i]] for i in range(1, COUNT+1)], "authority")
    serial = ack = previous = stale = 0
    corrections, acked, snapshots = [], [], []
    recovered = None
    for at, gen, seq, through, pos, delta, predicted, size in received:
        issued = bisect_right(times, at)
        require(previous <= at <= end and 0 < size < 4096 and issued
                and 0 < seq <= server["snapshots"], "receive timeline")
        previous = at
        if gen != sent[issued-1][1] or seq <= serial:
            require(delta is None, "stale snapshot applied")
            stale += 1
            continue
        require(ack <= through <= min(COUNT, issued) and pos == path[through], "snapshot")
        expected = pos - path[ack] - sum(map(direction, range(ack+1, through+1)))
        require(delta == expected and predicted == pos + sum(map(direction, range(through+1, min(COUNT, issued)+1))),
                "prediction or replay")
        if through > ack:
            acked.extend([at] * (through - ack))
            corrections.append(abs(delta))
            snapshots.append((at, (through-1)*TICK, pos))
        if gen == 2 and at >= 1000000 and through >= 25 and recovered is None:
            recovered = at - 1000000
        serial, ack = seq, through
    require(len(snapshots) > 0 and max(corrections) == 12 and sum(corrections) == 20, "missing corrections")
    for t, _, n, observed in frames:
        offset = sum(event[5] or 0 for event in received if event[0] <= t)
        require(observed == sum(map(direction, range(1, n+1))) + offset, "display prediction")
    require(ack == COUNT and received[-1][-2] == path[-1], "no convergence")
    require(all(n == min(COUNT, bisect_right(times, t)) for t, _, n, _ in frames), "presentation order")
    response = [next(t for t, _, count, _ in frames if count >= i) - times[i-1] for i in range(1, COUNT+1)]
    gaps = [t - start for t, start in zip(acked, times)]
    require(min(response + gaps) >= 0, "negative latency")
    # A second viewer plays the same trajectory at two offsets. Only compare
    # timestamps after both buffers could have filled and before input stops.
    misses = []
    for buffer in (40000, 160000):
        misses.append(sum(interpolate([(tick, pos) for arrived, tick, pos in snapshots if arrived <= t],
                                      t-buffer) is None
                          for t, _, _, _ in frames if 200000 <= t < (COUNT-1)*TICK))
    drops = relay["dropped"]
    copies = relay["duplicated"]
    require(all(len(relay[k]) == 2 and all(type(v) is int and v >= 0 for v in relay[k])
                for k in ("packets", "dropped", "duplicated", "forwardedBytes")), "proxy counters")
    for lane, delays in enumerate(relay["delayUs"]):
        require(delays and len(delays) <= relay["packets"][lane], "missing delays")
        if lane == 1 and profile == "jitter":
            require(min(delays) >= 10000 and max(delays) <= 80000 and len(set(delays)) > 1, "jitter")
        elif lane == 1 and profile == "reorder":
            require(delays == [105000 if i % 4 == 0 else 10000 for i in range(len(delays))], "reorder")
        else:
            require(set(delays) == {80000 if profile == "delay" else 10000}, "delay")
    require(all(relay["forwardedBytes"]) and len(received) <= relay["packets"][1]+copies[1]
            and relay["packets"][0] <= len(sent), "transport counts")
    require((sum(drops) > 0) == (profile in ("loss", "outage")), "loss injection")
    require((sum(copies) > 0) == (profile == "duplicate"), "duplicate injection")
    if profile == "loss":
        require(all(drops) and server["ignored"] > 0, "bidirectional loss and retransmission")
    if profile in ("reorder", "duplicate"):
        require(stale > 0, "no stale rejection")
    if profile == "duplicate":
        require(all(copies) and server["ignored"] > 0, "no duplicate suppression")
    require((sent[-1][1] == 2) == (profile == "outage"), "unexpected resumption")
    if profile == "outage":
        require(recovered is not None and all(drops) and
                not any(600000 <= t < 1000000 for t, *_ in received), "gap recovery")
    require(sent[0][1] == 1 and all(a[1] <= b[1] for a, b in zip(sent, sent[1:])), "epoch")
    require(frames and min(len(frames), len(snapshots)) > 2, "empty trial")
    return dict(meanCm=round(mean(corrections), 3), p95Cm=p95(corrections), maxCm=max(corrections),
                rollbacks=sum(d > 0 for d in corrections), samples=len(corrections), stale=stale,
                responseP95=round(p95(response)/1000, 2), ackP95=round(p95(gaps)/1000, 2),
                convergeMs=round(gaps[-1]/1000, 2), recoveryMs=None if recovered is None else round(recovered/1000, 2),
                bytesPerSec=round((sum(a[-1] for a in sent) + sum(a[-1] for a in received))*1000000/end),
                misses=misses, views=sum(200000 <= t < (COUNT-1)*TICK for t, *_ in frames))
