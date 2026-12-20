"""可选插件、区块请求和跟随镜头。每个对象在一个逻辑线程上更新。"""
from math import isfinite


class Plugin:
    def __init__(self):
        self.token = None
        self.state = "off"

    def start(self, available=True):
        self.token = object() if available else None
        self.state = "waiting" if available else "fallback"
        return self.token

    def complete(self, token, ok):
        if token is not self.token or self.state != "waiting":
            return False
        self.state = "ready" if ok else "fallback"
        self.token = None
        return True

    def stop(self):
        self.token = None
        self.state = "off"


class Chunks:
    """一个请求只回调一次。每次成功回调都移交一个独立的释放凭据。"""
    def __init__(self, release):
        self.pending = {}
        self.live = {}
        self.release = release

    def move(self, q, r, width=4):
        if type(width) is not int or width <= 0:
            raise ValueError("invalid chunk width")
        key = (q // width, r // width)
        for old in list(self.pending):
            if old != key:
                del self.pending[old]
        for old in list(self.live):
            if old != key:
                self.release(self.live.pop(old))
        if key in self.live or key in self.pending:
            return None
        token = self.pending[key] = object()
        return key, token

    def complete(self, key, token, lease):
        if key not in self.pending or token is not self.pending[key]:
            self.release(lease)
            return False
        del self.pending[key]
        self.live[key] = lease
        return True

    def close(self):
        self.pending.clear()
        for lease in self.live.values():
            self.release(lease)
        self.live.clear()


class Camera:
    """输入为沿镜头臂的最近阻挡距离。空值表示无遮挡，单位为米和秒。"""
    def __init__(self):
        self.distance = 5.0
        self.clear_seconds = 0.0

    def step(self, hit, dt):
        if not isfinite(dt) or dt <= 0 or (hit is not None and (not isfinite(hit) or hit < 0)):
            raise ValueError("invalid sample")
        limit = 5.0 if hit is None else max(0.0, min(5.0, hit - 0.25))
        if limit <= self.distance:
            self.clear_seconds = 0.0
            self.distance = limit
        else:
            # 只对持续放宽超过 0.1 秒的部分积分，不能把等待期也算入移动。
            elapsed = max(0.0, dt - max(0.0, 0.1 - self.clear_seconds))
            self.clear_seconds += dt
            self.distance = min(limit, self.distance + elapsed * 4.0)
        return self.distance
