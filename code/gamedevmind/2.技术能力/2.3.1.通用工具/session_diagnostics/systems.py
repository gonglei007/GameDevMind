"""Fixed-input experiments for callback lifetime, locks, memory layout and TCP."""
import socket
import struct
import weakref
from threading import Lock


class Actor:
    hits = 0


def skill(actor):
    observer = weakref.ref(actor)
    pending = True

    def complete(cancel=False):
        nonlocal pending
        if not pending:
            return False
        pending = False
        target = observer()
        if cancel or target is None:
            return False
        target.hits += 1
        return True

    return complete


class Wallets:
    def __init__(self):
        self.balances = {1: 100, 2: 100}
        self.locks = {i: Lock() for i in self.balances}

    def transfer(self, src, dst, amount):
        if src == dst or type(amount) is not int or amount <= 0:
            raise ValueError("invalid transfer")
        first, second = sorted((src, dst))
        with self.locks[first], self.locks[second]:
            if self.balances[src] < amount:
                return False
            self.balances[src] -= amount
            self.balances[dst] += amount
            return True


def scan(scores, stride, block=64, offset=0):
    """Little-endian 32-bit scores. Count logical blocks, not CPU misses."""
    if stride < 4 or block < 1 or offset < 0:
        raise ValueError("invalid layout")
    data = bytearray(offset + len(scores)*stride)
    for i, score in enumerate(scores):
        struct.pack_into("<I", data, offset+i*stride, score)
    total, blocks = 0, set()
    for i in range(len(scores)):
        pos = offset + i*stride
        total += struct.unpack_from("<I", data, pos)[0]
        blocks.update(range(pos//block, (pos+3)//block + 1))
    return total, len(blocks)


class Decoder:
    def __init__(self):
        self.data = bytearray()

    def feed(self, chunk):
        self.data.extend(chunk)
        messages = []
        while len(self.data) >= 2:
            size = int.from_bytes(self.data[:2], "big")
            if not 1 <= size <= 64:
                raise ValueError("invalid receipt length")
            if len(self.data) < 2+size:
                break
            messages.append(bytes(self.data[2:2+size]))
            del self.data[:2+size]
        return messages

    def finish(self):
        if self.data:
            raise EOFError("incomplete receipt")


def loopback(payload):
    with socket.socket() as server:
        server.settimeout(3)
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        with socket.create_connection(server.getsockname(), timeout=3) as sender:
            receiver, _ = server.accept()
            with receiver:
                receiver.settimeout(3)
                sender.sendall(payload)
                sender.shutdown(socket.SHUT_WR)
                decoder, result = Decoder(), []
                while chunk := receiver.recv(1):
                    result.extend(decoder.feed(chunk))
                decoder.finish()
                return result
