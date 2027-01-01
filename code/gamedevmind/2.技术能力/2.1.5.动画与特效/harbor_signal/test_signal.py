import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_signal as signal


class SignalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = signal.report(signal.ROOT/"frames")["groups"]

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.frames = Path(tmp.name)/"frames"
        shutil.copytree(signal.ROOT/"frames",self.frames)

    def substitute(self, source, dest, reason):
        shutil.copyfile(self.frames/(source+".png"), self.frames/(dest+".png"))
        with self.assertRaisesRegex(ValueError, reason):
            signal.report(self.frames)

    def test_occlusion_and_order(self):
        self.assertEqual([self.groups[m]["at64"] for m in ("clear","crowd","front")], [360,0,360])

    def test_equal_quad_area(self):
        self.assertEqual([self.groups[m]["at64"] for m in ("small","few")], [144,101])

    def test_mist(self):
        self.assertEqual([self.groups["mist"][k] for k in ("at64","at96")], [303,0])

    def test_crop_is_not_zero_signal(self):
        g = self.groups["close"]
        self.assertEqual((g["at64"],g["inFrame"],g["probes"].count(None)),(224,224,136))

    def test_right_sample(self):
        self.assertEqual(self.groups["front"]["probes"][0],196)
        self.assertEqual(self.groups["crowd"]["probes"][0],0)

    def test_missing(self):
        (self.frames/"few-off.png").unlink()
        with self.assertRaises(FileNotFoundError):
            signal.report(self.frames)

    def test_corrupt(self):
        (self.frames/"few-off.png").write_bytes(b"invalid")
        with self.assertRaises(OSError):
            signal.report(self.frames)

    def test_same_capture_twice(self):
        self.substitute("clear-on","clear-off","layer order")

    def test_changed_particles(self):
        self.substitute("few-off","front-off","uncontrolled background")

    def test_order_regression(self):
        self.substitute("crowd-on","front-on","RGB drift")

    def test_wrong_lod(self):
        self.substitute("small-on","few-on","RGB drift")

    def test_stale(self):
        with patch.object(signal,"sources",return_value={}):
            with self.assertRaisesRegex(ValueError,"inputs changed"):
                signal.report(self.frames)
