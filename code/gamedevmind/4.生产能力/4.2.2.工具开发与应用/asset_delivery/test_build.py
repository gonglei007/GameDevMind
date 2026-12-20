import unittest
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from build import publish
from demo import SAMPLE, sample


class BuildTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "input.json"
        self.source.write_bytes(SAMPLE.read_bytes())
        self.output = self.root / "result.json"

    def cli(self, *options):
        return subprocess.run([sys.executable, str(SAMPLE.with_name("build.py")), str(self.source),
                               *options], capture_output=True, cwd=self.root)

    def test_preview_then_rebuild(self):
        self.assertEqual(self.cli().returncode, 0)
        self.assertEqual(list(self.root.iterdir()), [self.source])
        self.assertEqual(self.cli("--out", str(self.output)).returncode, 0)
        good = self.output.read_bytes()
        doc = sample()
        doc["assets"].reverse()
        self.source.write_text(json.dumps(doc), encoding="utf-8")
        publish(self.source, self.output)
        self.assertEqual(good, self.output.read_bytes())

    def test_bad_input_preserves_output(self):
        publish(self.source, self.output)
        good = self.output.read_bytes()
        self.source.write_text('{"version":1,"version":2}', encoding="utf-8")
        result = self.cli("--out", str(self.output))
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"duplicate field", result.stderr)
        self.assertEqual(good, self.output.read_bytes())

    def test_replace_failure_cleans_temp(self):
        self.output.write_bytes(b"good")
        with patch("build.os.replace", side_effect=OSError("blocked")):
            with self.assertRaises(OSError):
                publish(self.source, self.output)
        self.assertEqual(self.output.read_bytes(), b"good")
        self.assertCountEqual(self.root.iterdir(), [self.source, self.output])

    def test_source_protected(self):
        with self.assertRaises(ValueError):
            publish(self.source, self.source)
        self.assertEqual(self.source.read_bytes(), SAMPLE.read_bytes())
