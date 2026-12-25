"""Offline regression including counterexamples for observations and source checks."""
from copy import deepcopy
from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import check_quality as quality
import version_evidence as versions
import version_sources as sources

ROOT = Path(__file__).resolve().parents[2]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class VersionReview(unittest.TestCase):
    def test_inventory_and_boundaries(self):
        specs = read(quality.REVIEWS)
        versions.inventory(specs)
        with self.assertRaises(ValueError):
            versions.inventory({i: s for i, s in specs.items() if i != "2.1.5"})
        for ident in versions.SECOND:
            body = next((ROOT / "mds").rglob(ident + ".*.md")).read_text(encoding="utf-8")
            spec = specs[ident]
            proof = [{"scope": spec.get("exercise"), "source": versions.GUIDE, "kind": "ci"}]
            quality.check_version_review(body, spec, proof)
            for token in [spec["reviewed"], spec["next_review"], spec["legacy"],
                          spec["source"], *spec.get("references", [])]:
                with self.subTest(ident=ident, token=token), self.assertRaises(ValueError):
                    quality.check_version_review(body.replace(token, ""), spec, proof)
            with self.assertRaises(ValueError):
                quality.check_version_review(body + "\n\n" + spec["reject"][0], spec, proof)
            if spec.get("exercise"):
                with self.assertRaises(ValueError):
                    quality.check_version_review(body, spec, [dict(proof[0], source=quality.REVIEW_RECORD)])

    def test_bad_dates(self):
        spec = read(quality.REVIEWS)["1.1.4"]
        for end in [spec["reviewed"], "2060-01-01"]:
            with self.assertRaisesRegex(ValueError, "复核间隔"):
                versions.metadata("", dict(spec, next_review=end))

    def test_observation_requires_real_results(self):
        measurement = next(r["measurement"] for r in read(quality.REGISTRY)
                           if r["source"] == versions.GUIDE and r["kind"] == "ci")
        data = read("docs/工程实践/验证记录/Versions-CI.json")
        versions.observation(data, measurement, "Linux", "3.11")
        for key, bad in [("js", dict(data["js"], events=["deadline"])), ("trace", ["bundle.cjs:1"] * 2),
                         ("tcp", dict(data["tcp"], short="ok")), ("ai", ["chase"] * 5),
                         ("os", "Windows"), ("revision", "0" * 40), ("utc", "2020-01-01T00:00:00+00:00")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                versions.observation(dict(data, **{key: bad}), measurement, "Linux", "3.11")

    def test_snapshots_survive_renewal_but_not_drift(self):
        runs = [r for r in read(quality.REGISTRY) if r["source"] == versions.GUIDE]
        ci = next(r for r in runs if r["kind"] == "ci")
        ci.update(record="自动复测记录", revision="f" * 40, run_id=1)
        versions.check(ROOT, runs)
        for key, value in [("level", "component"), ("step", "unrelated")]:
            changed = deepcopy(runs)
            next(r for r in changed if r["kind"] == "ci")["topics"]["3.3.4"][key] = value
            with self.assertRaises(ValueError):
                versions.check(ROOT, changed)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in [versions.GUIDE, "docs/工程实践/验证记录/Versions-Windows.json"]:
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_bytes((ROOT / path).read_bytes())
            (root / "docs/工程实践/验证记录/Versions-Windows.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "摘要"):
                versions.check(root, runs)


class Sources(unittest.TestCase):
    def test_due_and_deduplication(self):
        specs = read(quality.REVIEWS)
        urls, _ = sources.plan(specs, date(2026, 12, 25))
        self.assertTrue(all(map(sources.allowed, urls)))
        spec = dict(source="https://github.com/path", next_review="2027-01-24")
        sample = {"a": spec, "b": dict(source=spec["source"] + "#anchor")}
        for day, count in [(9, 0), (10, 1), (24, 1), (25, 1)]:
            urls, alerts = sources.plan(sample, date(2027, 1, day))
            self.assertEqual(urls[spec["source"]], {"a", "b"})
            self.assertEqual(len(alerts), count)

    @patch("version_sources.build_opener")
    def test_restricted_sources_and_outages(self, opener):
        with self.assertRaises(ValueError):
            sources.SourceRedirect().redirect_request(None, None, 302, "", {}, "http://localhost/")
        self.assertIn("待确认", sources.fetch("https://github.com.example.org/"))
        opener.assert_not_called()
        url = "https://github.com/project"
        request = opener.return_value.open
        request.side_effect = [HTTPError(url, 429, "", {}, None), TimeoutError(), TimeoutError()]
        self.assertEqual(sources.fetch(url), "HTTP 429")
        self.assertEqual(sources.fetch(url), "TimeoutError")
        self.assertEqual(request.call_count, 3)
