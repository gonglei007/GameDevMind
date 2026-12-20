from systems import loopback, scan
from diagnostics import exits, frame_delta, spans


if __name__ == "__main__":
    print("stream", loopback(b"\x00\x02ok\x00\x018"))
    print("layout", scan(range(16), 64), scan(range(16), 4))
    off = [(1, 10), (2, 12), (3, 11), (4, 13)]
    on = [(4, 21), (3, 12), (2, 13), (1, 11)]
    print("capture", frame_delta(off, on))
    print("spans", spans(100, [(30, 80), (10, 60), (35, 45)]))
    graph = {"wait": ["done", "failed"], "failed": ["retry"], "retry": ["failed"], "done": []}
    print("prototype", exits(graph, "wait", "done"))
