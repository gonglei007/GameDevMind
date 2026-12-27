"""Mutations of the archived GGAudio Player run, including failures a final count misses."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree

import audio_evidence as audio
import evidence
import pursuit_evidence as pursuit

ROOT = Path(__file__).resolve().parents[2]


class AudioArchive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_info, = [r for r in json.loads((ROOT / evidence.REGISTRY).read_bytes())
                         if r.get("kind") == "ci" and r["repository"] == evidence.DEMO]
        cls.before = json.loads((ROOT / evidence.ANDROID_REPORT).read_bytes())["finishedUtc"]
        cls.after = json.loads((ROOT / pursuit.RAW).read_bytes())["finishedUtc"]
        cls.data = json.loads((ROOT / audio.RAW).read_bytes())

    def test_archived_player(self):
        trials = audio.verify(ROOT, self.run_info, self.after, self.before)
        self.assertEqual([t["firstGate"] for t in trials], ["pause", "focus"])
        ElementTree.fromstring(audio.chart(trials))

    def test_failed_observations(self):
        for field, value in [
            ("firstGate", "pause"), ("active", 1), ("replaced", "AC"), ("aStart", 0), ("bAfter", 1),
            ("held", 0), ("partialPlaying", True), ("blockedPartial", False), ("pausedEffects", 1),
            ("resumedEffects", 1), ("unpaused", 1), ("holdSeconds", float("nan")),
            ("oldSources", 1), ("staleRejected", False), ("duringSwitch", 1), ("sharedAfter", 3),
            ("temporaryAfter", True), ("temporaryBefore", False), ("newPlaying", False), ("afterUnload", 1),
            ("newSources", 1), ("nextUnloaded", False), ("remaining", False)
        ]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                data = deepcopy(self.data)
                data["trials"][1][field] = value
                audio.replay(data)

    def test_hold_even_one_sample(self):
        data = deepcopy(self.data)
        data["trials"][0]["partial"] += 1
        with self.assertRaisesRegex(ValueError, "暂停漂移"):
            audio.replay(data)

    def test_wrong_step_or_time(self):
        for field, value in (("jobs", [1]), ("step", "skip"), ("stage", "optional-audio-playmode")):
            info = deepcopy(self.run_info)
            info["topics"]["2.1.4"][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "作业"):
                audio.verify(ROOT, info, self.after, self.before)
        with self.assertRaisesRegex(ValueError, "时间"):
            audio.verify(ROOT, self.run_info, self.before, self.before)

    def test_stale_table_chart_or_raw(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for path in (audio.RAW, audio.GUIDE, audio.CHART):
                (root/path).parent.mkdir(parents=True, exist_ok=True)
                (root/path).write_bytes((ROOT/path).read_bytes())
            for path in (audio.RAW, audio.GUIDE, audio.CHART):
                original = (root/path).read_bytes()
                (root/path).write_bytes(b"stale")
                with self.subTest(path=path), self.assertRaises(ValueError):
                    audio.verify(root, self.run_info, self.after, self.before)
                (root/path).write_bytes(original)
