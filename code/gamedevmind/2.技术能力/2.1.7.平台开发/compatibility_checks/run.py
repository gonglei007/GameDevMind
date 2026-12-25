"""Small, offline observations. No model, external server or game client required."""
import json
import os
import platform
import socket
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent


def node(*args):
    return subprocess.run(["node", *args], capture_output=True, encoding="utf-8",
                          timeout=10, cwd=HERE, env={**os.environ, "NODE_OPTIONS": ""})


def trace():
    # Source Map v3 AACA maps generated line 1, column 0 to original line 2, column 0.
    with tempfile.TemporaryDirectory() as temp:
        bundle = Path(temp) / "bundle.cjs"
        bundle.write_text("throw Error('probe');\n//# sourceMappingURL=bundle.map\n", encoding="utf8")
        bundle.with_name("bundle.map").write_text(json.dumps({
            "version": 3, "sources": ["handler.ts"], "names": [], "mappings": "AACA",
            "sourcesContent": ["// entry\nthrow Error('probe');\n"]
        }), encoding="utf8")
        locations = []
        for flags, location in [([], "bundle.cjs:1"), (["--enable-source-maps"], "handler.ts:2")]:
            result = node(*flags, str(bundle))
            frame = next(line for line in result.stderr.splitlines() if line.strip().startswith("at "))
            if result.returncode != 1 or "Error: probe" not in result.stderr or location + ":" not in frame:
                raise ValueError(result.stderr)
            locations.append(location)
        return locations


def pack(text):
    body = text.encode()
    return len(body).to_bytes(2, "big") + body


def decode(chunks):
    buffer = bytearray()
    for chunk in chunks:
        buffer.extend(chunk)
        while len(buffer) >= 2:
            size = int.from_bytes(buffer[:2], "big")
            if not 1 <= size <= 1024:
                raise ValueError("invalid length")
            if len(buffer) < size + 2:
                break
            yield buffer[2:2+size].decode()
            del buffer[:2+size]
    if buffer:
        raise EOFError("incomplete frame")


def loopback(payload, limit):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.settimeout(3)
        server.bind(("127.0.0.1", 0))
        server.listen()
        with socket.create_connection(server.getsockname(), timeout=3) as client, server.accept()[0] as peer:
            peer.settimeout(3)
            client.sendall(payload)
            client.shutdown(socket.SHUT_WR)
            yield from iter(lambda: peer.recv(limit), b"")


def transport():
    wire = pack("区") + pack("ok")
    try:
        list(decode(loopback(wire[:-1], 2)))
    except EOFError:
        return {"bytes": len(wire), "frames": list(decode(loopback(wire, 1))), "short": "EOFError"}
    raise ValueError("accepted truncated frame")


def decide(intent, tick, visible):
    if (isinstance(intent, dict) and set(intent) == {"action", "target", "tick"}
            and intent["action"] == "chase" and type(intent["tick"]) is int
            and intent["tick"] == tick and type(intent["target"]) is int and intent["target"] in visible):
        return "chase"
    return "patrol"


def decisions():
    valid = {"action": "chase", "target": 1, "tick": 25}
    return [decide(item, 25, {1}) for item in
            (valid, None, dict(valid, tick=24), dict(valid, target=2), dict(valid, action="grant"))]


def validate(data):
    version = data["js"]["node"]
    if not version.startswith("22.") or data["js"] != {
            "node": version, "esm": "undefined", "common": "function", "events": ["deadline", "side-effect"]}:
        raise ValueError("unexpected Node runtime or race")
    if data["trace"] != ["bundle.cjs:1", "handler.ts:2"]:
        raise ValueError("source mapping failed")
    if data["tcp"] != {"bytes": 9, "frames": ["区", "ok"], "short": "EOFError"}:
        raise ValueError("unexpected TCP records")
    if data["ai"] != ["chase"] + ["patrol"] * 4:
        raise ValueError("unsafe intent")


if __name__ == "__main__":
    js = node("runtime.mjs")
    js.check_returncode()
    result = {"revision": os.environ.get("LAB_REVISION", "working-tree"),
              "utc": datetime.now(timezone.utc).isoformat(), "os": platform.system(),
              "python": platform.python_version(), "js": json.loads(js.stdout),
              "trace": trace(), "tcp": transport(), "ai": decisions()}
    validate(result)
    print(json.dumps(result, indent=2))
