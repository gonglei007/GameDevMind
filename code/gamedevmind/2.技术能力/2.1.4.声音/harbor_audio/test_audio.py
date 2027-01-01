import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from check_audio import Mix, ROOT, inspect, replay, report, switch_frame


class SignalTest(unittest.TestCase):
    def test_measured_ratios(self):
        self.assertEqual(report(ROOT / "levels.csv")["ratios"], dict(far=.5, duck=.25, restore=1))

    def reject(self, stage, value, index=2):
        lines = (ROOT / "levels.csv").read_text(encoding="utf-8").splitlines()
        i = next(i for i, line in enumerate(lines) if line.startswith(stage + ","))
        row = lines[i].split(",")
        row[index] = str(value)
        lines[i] = ",".join(row)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "levels.csv"
            path.write_text("\n".join(lines), encoding="utf-8")
            with self.assertRaises(ValueError):
                inspect(path)

    def test_invalid_sample(self):
        for value in ("nan", "inf", -.1, 1.01):
            self.reject("left", value)

    def test_empty_window(self):
        self.reject("far", 0, 1)

    def test_duplicate(self):
        self.reject("duck", "far", 0)

    def test_leak_and_wrong_side(self):
        self.reject("left", .05, 3)
        self.reject("right", 0, 3)
        self.reject("stop", .01, 4)

    def test_wrong_gain(self):
        self.reject("far", .02, 3)
        self.reject("duck", .02, 4)
        self.reject("restore", .01)


class PolicyTest(unittest.TestCase):
    def test_duck_order(self):
        self.assertEqual(replay()["gains"], [.8, .2, .2, .4, .3, .6])

    def test_duplicate_end(self):
        bus = Mix(1)
        a = bus.begin(.25)
        b = bus.begin(.5)
        bus.end(b)
        bus.end(b)
        self.assertEqual(bus.target(), .25)
        bus.end(a)
        self.assertEqual(bus.target(), 1)

    def test_old_callback(self):
        bus = Mix(1)
        old = bus.begin(.25)
        bus.unload()
        new = bus.begin(.5)
        self.assertEqual(old[1], new[1])
        bus.end(old)
        self.assertEqual(bus.target(), .5)

    def test_mute(self):
        bus = Mix(.7)
        a = bus.begin(.1)
        bus.user = 0
        bus.end(a)
        bus.unload()
        self.assertEqual(bus.target(), 0)

    def test_invalid_gain(self):
        for value in (-1, True, 1.1, float("nan")):
            with self.assertRaises(ValueError):
                Mix(.6).begin(value)

    def test_boundary(self):
        self.assertEqual(switch_frame(0), 0)
        self.assertEqual(switch_frame(144000), 144000)
        self.assertEqual(switch_frame(144001), 288000)

    def test_cancel_before_start(self):
        self.assertIsNone(switch_frame(201600, 240000))
        self.assertIsNone(switch_frame(201600, 288000))
        self.assertEqual(switch_frame(201600, 288001), 288000)

    def test_invalid_time(self):
        for pair in ((-1, None), (1, 0), (.2, 1)):
            with self.assertRaises(ValueError):
                switch_frame(*pair)


if __name__ == "__main__":
    unittest.main()
