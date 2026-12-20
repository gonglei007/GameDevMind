"""单线程事件回放。调用方负责按顺序投递场景、触摸和平台事件。"""
from collections import Counter
from dataclasses import dataclass


class Scene:
    def __init__(self):
        self.active = self.marker = None

    def enter(self):
        self.active = object()
        self.marker = None
        return self.active

    def loaded(self, token, marker):
        if self.active is None or token is not self.active or self.marker is not None:
            return False
        self.marker = marker
        return True

    def exit(self):
        self.active = self.marker = None


class Icons:
    def __init__(self):
        self.tickets, self.counts, self.unloaded = {}, Counter(), []

    def acquire(self, name):
        token = object()
        self.tickets[token] = name
        self.counts[name] += 1
        return token

    def release(self, token):
        if token not in self.tickets:
            return False
        name = self.tickets.pop(token)
        self.counts[name] -= 1
        if self.counts[name] == 0:
            del self.counts[name]
            self.unloaded.append(name)
        return True


class Gesture:
    def __init__(self, view):
        self.view, self.modal, self.owner = view, False, None

    def cancel(self):
        self.owner = None

    def dialog(self, visible):
        if visible:
            self.cancel()
        self.modal = visible

    def down(self, pointer, pixel):
        if self.owner is None and not self.modal and self.view.pick(pixel) is not None:
            self.owner = pointer

    def up(self, pointer, pixel):
        if self.owner is None or pointer != self.owner:
            return None
        self.cancel()
        return None if self.modal else self.view.pick(pixel)


class Lifecycle:
    def __init__(self):
        self.flags = {"visible": False, "focused": False}
        self.closed = False
        self.actions = []

    @property
    def running(self):
        return not self.closed and all(self.flags.values())

    def send(self, event, value=True):
        before = self.running
        if event == "exit":
            self.closed = True
        elif event in self.flags and type(value) is bool:
            self.flags[event] = value
        else:
            raise ValueError("event")
        if before != self.running:
            self.actions.append("start" if self.running else "stop")


@dataclass(frozen=True)
class Frame:
    tick: int
    actor: tuple
    pixel: tuple
    arrived: bool


class Walker:
    def __init__(self, view, path):
        if not path:
            raise ValueError("empty path")
        self.view, self.path = view, tuple(path)
        self.index = 0
        self.last = None

    def advance(self, tick, running):
        if self.last and tick < self.last.tick:
            raise ValueError("stale tick")
        if self.last and tick == self.last.tick:
            return self.last
        moved = running and self.index+1 < len(self.path)
        next_index = self.index + int(moved)
        pos = self.path[next_index]
        self.last = Frame(tick, pos, self.view.center(pos), moved and next_index == len(self.path)-1)
        self.index = next_index
        return self.last
