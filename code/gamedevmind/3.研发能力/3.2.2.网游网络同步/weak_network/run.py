"""Three processes, one monotonic clock, real loopback UDP. No service outside this host."""
import argparse
import heapq
import json
import multiprocessing as mp
import os
from pathlib import Path
import platform
import random
import socket
import time
from datetime import datetime, timezone

from measure import CASES, COUNT, TICK, SEED, direction, verify


def clock():
    return time.perf_counter_ns() // 1000


def encode(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


class Authority:
    def __init__(self):
        self.ack = self.position = self.sequence = self.duplicates = 0
        self.executed = []
        self.pending = {}
        self.generation = 1

    def receive(self, message):
        generation, inputs = message
        if generation < self.generation:
            return None
        self.generation = generation
        for index, dx in inputs:
            if index <= self.ack or index in self.pending:
                self.duplicates += 1
            else:
                self.pending[index] = dx
        while self.ack + 1 in self.pending:
            self.ack += 1
            dx = self.pending.pop(self.ack)
            # Two server-only displacements, in centimetres.
            self.position += dx + {10: -12, 26: 8}.get(self.ack, 0)
            self.executed.append([self.ack, self.position])
        self.sequence += 1
        return [self.generation, self.sequence, self.ack, self.position]


class Predictor:
    def __init__(self):
        self.position = self.sequence = self.ack = 0
        self.generation = 1
        self.pending = []

    def move(self, index):
        dx = direction(index)
        self.position += dx
        self.pending.append([index, dx])

    def apply(self, snapshot):
        generation, number, ack, position = snapshot
        if generation != self.generation or number <= self.sequence:
            return None
        if not self.ack <= ack <= self.ack + len(self.pending):
            raise ValueError("invalid acknowledgement")
        del self.pending[:ack - self.ack]
        before = self.position
        self.ack, self.sequence = ack, number
        self.position = position + sum(dx for _, dx in self.pending)
        return self.position - before


def server(sock, relay, stop):
    world = Authority()
    sock.settimeout(0.1)
    while not stop.is_set():
        try:
            data, source = sock.recvfrom(4096)
        except socket.timeout:
            if world.sequence and not stop.is_set():
                sock.sendto(encode(world.receive([world.generation, []])), relay)
            continue
        if source == relay:
            reply = world.receive(json.loads(data))
            if reply:
                sock.sendto(encode(reply), relay)
    return dict(executed=world.executed, ignored=world.duplicates, snapshots=world.sequence)


def route(sock, endpoints, profile, origin, stop):
    # Direction 0 goes to the server, 1 goes to the client.
    queue = []
    delays = [[], []]
    rng = [random.Random(SEED + i) for i in range(2)]
    seen, dropped, duplicated, forwarded = ([0, 0] for _ in range(4))
    while not stop.is_set():
        now = clock() - origin
        while queue and queue[0][0] <= now:
            _, lane, packet = heapq.heappop(queue)
            if profile == "outage" and 600000 <= now < 1000000:
                dropped[lane] += 1
                continue
            sock.sendto(packet, endpoints[1 - lane])
            forwarded[lane] += len(packet)
        try:
            packet, source = sock.recvfrom(4096)
        except BlockingIOError:
            time.sleep(0.0006)
            continue
        if source not in endpoints:
            continue
        lane = endpoints.index(source)
        seen[lane] += 1
        i = seen[lane]
        if ((profile == "loss" and rng[lane].random() < 0.2) or
                (profile == "outage" and 600000 <= now < 1000000)):
            dropped[lane] += 1
            continue
        delay = 80000 if profile == "delay" else 10000
        if lane == 1 and profile == "jitter":
            delay += rng[lane].randint(0, 70000)
        if lane == 1 and profile == "reorder" and i % 4 == 1:
            delay += 95000
        delays[lane].append(delay)
        heapq.heappush(queue, (now + delay, lane, packet))
        if profile == "duplicate" and i % 3 == 1:
            heapq.heappush(queue, (now + delay + 5000, lane, packet))
            duplicated[lane] += 1
    return dict(packets=seen, dropped=dropped, duplicated=duplicated, forwardedBytes=forwarded, delayUs=delays)


def client(sock, relay, origin, stop, fps):
    state = Predictor()
    sent, received, frames = [], [], []
    last_reply = 0
    while True:
        now = clock() - origin
        if now > 5000000:
            raise TimeoutError("failed to drain unacknowledged inputs")
        if now >= len(sent) * TICK:
            if last_reply and now - last_reply >= 240000:
                state.generation = 2  # Single simulated interruption per trial.
            if len(sent) < COUNT:
                state.move(len(sent) + 1)
            request = encode([state.generation, state.pending])
            sent.append([now, state.generation, len(request)])
            sock.sendto(request, relay)
        while True:
            try:
                packet, source = sock.recvfrom(4096)
            except BlockingIOError:
                break
            if source == relay:
                snapshot = json.loads(packet)
                delta = state.apply(snapshot)
                at = clock() - origin
                if delta is not None:
                    last_reply = at
                received.append([at, *snapshot, delta, state.position, len(packet)])
        # Observe the local prediction on the next presentation sample. Skip
        # missed presentation slots rather than fabricating frames in a burst.
        at = clock() - origin
        slot = at * fps // 1000000
        if slot >= 0 and (not frames or slot > frames[-1][1]):
            frames.append([at, slot, min(COUNT, len(sent)), state.position])
        if state.ack == COUNT and frames and frames[-1][2] == COUNT:
            stop.set()
            return dict(sent=sent, received=received, frames=frames, end=at)
        time.sleep(0.0007)


def worker(role, ports, profile, fps, barrier, epoch, stop, result):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(("127.0.0.1", 0))
        ports[role] = sock.getsockname()[1]
        sock.setblocking(False)
        barrier.wait(timeout=20)
        barrier.wait(timeout=20)
        addresses = [("127.0.0.1", port) for port in ports]
        if role == 0:
            row = client(sock, addresses[2], epoch.value, stop, fps)
        elif role == 1:
            row = server(sock, addresses[2], stop)
        else:
            row = route(sock, addresses[:2], profile, epoch.value, stop)
        result.put((role, row))


def trial(profile, fps):
    ctx = mp.get_context("spawn")
    barrier, epoch, stop, result = ctx.Barrier(4), ctx.Value("q"), ctx.Event(), ctx.Queue()
    ports = ctx.Array("i", 3)
    children = []
    try:
        for role in range(3):
            process = ctx.Process(target=worker, args=(role, ports, profile, fps, barrier, epoch, stop, result))
            process.start()
            children.append(process)
        barrier.wait(timeout=20)
        epoch.value = clock() + 50000
        barrier.wait(timeout=20)
        reports = dict(result.get(timeout=10) for _ in children)
        for process in children:
            process.join(3)
            if process.exitcode != 0:
                raise RuntimeError(f"child exit {process.exitcode}")
        return dict(profile=profile, fps=fps, client=reports[0], server=reports[1], relay=reports[2])
    finally:
        stop.set()
        for process in children:
            if process.is_alive():
                process.terminate()
            process.join()
        result.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = dict(schema=1, seed=SEED, tickUs=TICK, count=COUNT, os=platform.system(),
                  python=platform.python_version(), revision=os.getenv("LAB_REVISION", "local"),
                  started=datetime.now(timezone.utc).isoformat(), trials=[])
    for profile, fps in CASES:
        row = trial(profile, fps)
        report["trials"].append(row)
        print(profile, fps, verify(row), flush=True)
    report["finished"] = datetime.now(timezone.utc).isoformat()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_bytes((json.dumps(report, separators=(",", ":")) + "\n").encode())


if __name__ == "__main__":
    main()
