"""真实 TCP 回环，单线程依次驱动两端。只绑定本机自动分配端口。"""
import json
import socket


def request(arena, role, match, fault="normal"):
    """角色由测试会话提供，故障点由测试端指定。超时只表示没有收到回执。"""
    if fault not in {"normal", "before_commit", "after_commit", "lost_response"}:
        raise ValueError("未知故障")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.settimeout(5)
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        with socket.create_connection(listener.getsockname(), timeout=5) as client:
            peer, _ = listener.accept()
            with peer:
                peer.settimeout(5)
                data = json.dumps({"match": match}).encode()
                client.sendall(data)
                client.shutdown(socket.SHUT_WR)
                with peer.makefile("rb") as stream:
                    key = json.load(stream)["match"]
                if fault != "before_commit":
                    receipt = arena.claim(role, key, 10)
                    if fault == "normal":
                        peer.sendall(json.dumps(receipt).encode())
                    if fault != "after_commit":
                        peer.shutdown(socket.SHUT_WR)
                if fault in {"before_commit", "after_commit"}:
                    # 服务端故意保持静默，不用延时猜测两个线程的执行顺序。
                    client.settimeout(0.05)
                with client.makefile("rb") as stream:
                    try:
                        reply = stream.read()
                    except TimeoutError:
                        return "timeout", None
                if not reply:
                    return "eof", None
                receipt = json.loads(reply)
                if (receipt["role"], receipt["match"]) != (role, match):
                    raise ValueError("回执不属于当前请求")
                return "ok", receipt
