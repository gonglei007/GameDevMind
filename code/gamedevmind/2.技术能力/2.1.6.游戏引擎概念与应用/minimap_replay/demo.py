"""从点选到退出的固定输入。直接执行可打印对照结果。"""
from navigation import Grid, View, compact, evaluate, expand, route
from runtime import Gesture, Icons, Lifecycle, Scene, Walker
from media import mix, over, wav_roundtrip

VIEW = View(3, 2, 300, 300)
COSTS = {(x, y): 9 if (x, y) == (1, 0) else 1 for x in range(3) for y in range(2)}
SAMPLES = [("b", 1, True, .8), ("b", 2, False, .6),
           ("c", 1, True, .4), ("c", 2, False, .1)]
TONE = [24000, -24000, 0]
BLACK = (0, 0, 0)


def replay():
    scene, icons, grid = Scene(), Icons(), Grid(2)
    old = scene.enter()
    scene.exit()
    current = scene.enter()
    stale = scene.loaded(old, "old")
    scene.loaded(current, "pin")
    hud, task = icons.acquire(scene.marker), icons.acquire(scene.marker)
    gesture = Gesture(VIEW)
    target = (250, 100)
    gesture.down(1, target)
    gesture.dialog(True)
    gesture.dialog(False)
    cancelled = gesture.up(1, target)
    gesture.down(2, target)
    goal = gesture.up(2, target)
    cost, path = route(COSTS, (0, 0), goal)
    points = compact(path)
    walker, platform = Walker(VIEW, expand(points)), Lifecycle()
    platform.send("visible")
    platform.send("focused")
    frames, sounds = [], []
    for tick in range(1, 7):
        if tick == 2:
            platform.send("focused", False)
        if tick == 3:
            platform.send("focused")
            platform.send("focused")
        frame = walker.advance(tick, platform.running)
        grid.move("hero", frame.actor)
        frames.append((frame.actor, VIEW.pick(frame.pixel), grid.nearby(*goal, 0) == {"hero"}))
        if frame.arrived:
            sounds.append(wav_roundtrip(mix(TONE, TONE, 2)[0]))
    icons.release(hud)
    retained = icons.counts[scene.marker]
    icons.release(task)
    scene.exit()
    platform.send("exit")
    return dict(stale=stale, cancelled=cancelled, goal=goal, cost=cost, points=points,
                frames=frames, sounds=sounds, retained=retained, unloaded=icons.unloaded,
                actions=platform.actions)


if __name__ == "__main__":
    for name, result in replay().items():
        print(name, result)
    print("thresholds", [evaluate({"a"}, SAMPLES, t) for t in (.5, .4)])
    print("red", [over((.5, 0, 0), .5, BLACK, premultiplied=p)[0] for p in (False, True)])
    print("mix", [mix(TONE, TONE, d) for d in (1, 2)])
