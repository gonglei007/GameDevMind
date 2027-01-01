from contextlib import redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import deliver as d


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = Path(temp.name)
        self.root = self.store / "candidate"
        self.record = d.build(self.root, "rev1")
        self.blobs = d.verify(self.root, "rev1")[1]
        self.pack_id = self.record["resource_sha256"]
        self.b = d.target("rev1", "B", "r42")

    def test_clean_rebuild_and_channel_split(self):
        second = self.store / "other"
        self.assertEqual(d.build(second, "rev1"), self.record)
        self.assertEqual(d.verify(second, "rev1")[1], self.blobs)
        self.assertNotEqual(self.blobs["A"], self.blobs["B"])
        for channel, app, route in [("A", "demo.game.alpha", "alpha"),
                                    ("B", "demo.game.beta", "beta")]:
            with ZipFile(BytesIO(self.blobs[channel])) as archive:
                config = d.parse(archive.read("channel.json"))
                self.assertEqual((config["app"], config["route"]), (app, route))
                self.assertEqual(archive.read("skill.json"), d.shared_pack())

    def test_never_overwrite_existing_batch(self):
        with self.assertRaises(FileExistsError):
            d.build(self.root, "rev2")
        self.assertEqual(d.verify(self.root, "rev1")[0], self.record)

    def test_failed_second_channel_has_no_manifest(self):
        out = self.store / "partial"
        with patch.object(d, "bundle", side_effect=[self.blobs["A"], self.blobs["A"]]):
            with self.assertRaisesRegex(ValueError, "wrong target"):
                d.build(out, "rev1")
        self.assertFalse((out / "manifest.json").exists())

    def test_channel_swap_even_with_matching_digest(self):
        (self.root / "B.zip").write_bytes(self.blobs["A"])
        self.record["packages"]["B"] = d.digest(self.blobs["A"])
        (self.root / "manifest.json").write_bytes(d.encode(self.record))
        with self.assertRaisesRegex(ValueError, "wrong target"):
            d.verify(self.root, "rev1")

    def test_same_version_wrong_route(self):
        wrong = d.bundle(dict(self.b, route="alpha"), d.shared_pack())
        with self.assertRaisesRegex(ValueError, "wrong target"):
            d.inspect(wrong, self.b, self.pack_id)

    def test_wrong_resource_or_stale_record(self):
        changed = d.shared_pack().replace(b"blue-v1", b"blue-v2")
        with self.assertRaisesRegex(ValueError, "wrong resource"):
            d.inspect(d.bundle(self.b, changed), self.b, self.pack_id)
        with self.assertRaisesRegex(ValueError, "wrong skill"):
            d.inspect(d.bundle(self.b, changed), self.b, d.digest(changed))
        with self.assertRaisesRegex(ValueError, "wrong revision"):
            d.verify(self.root, "rev2")

    def test_missing_channel(self):
        del self.record["packages"]["B"]
        (self.root / "manifest.json").write_bytes(d.encode(self.record))
        with self.assertRaisesRegex(ValueError, "incomplete matrix"):
            d.verify(self.root, "rev1")

    def test_added_entry(self):
        data = BytesIO(self.blobs["B"])
        with ZipFile(data, "a") as archive:
            archive.writestr("leftover.txt", "old")
        with self.assertRaisesRegex(ValueError, "wrong entries"):
            d.inspect(data.getvalue(), self.b, self.pack_id)

    def test_repacked_after_review(self):
        # 内容相同，ZIP 注释改变了最终字节。
        with ZipFile(self.root / "B.zip", "a") as archive:
            archive.comment = b"rebuilt"
        with self.assertRaisesRegex(ValueError, "artifact changed"):
            d.verify(self.root, "rev1")

    def promote(self, generation):
        return d.switch(self.store, self.b, self.blobs["B"], self.record["packages"]["B"],
                        self.pack_id, generation)

    def test_stale_switch_preserves_pointer(self):
        first = self.promote(0)
        with self.assertRaisesRegex(ValueError, "stale promotion"):
            self.promote(0)
        self.assertEqual(d.parse((self.store / "B.json").read_bytes()), first)

    def test_approval_is_bound_to_package(self):
        with self.assertRaisesRegex(ValueError, "unapproved artifact"):
            d.switch(self.store, self.b, self.blobs["B"], self.record["packages"]["A"],
                     self.pack_id, 0)
        self.assertFalse((self.store / "B.json").exists())

    def test_wrong_stored_object_keeps_previous_release(self):
        previous = d.target("rev1", "B", "r41")
        old = d.bundle(previous, d.shared_pack())
        first = d.switch(self.store, previous, old, d.digest(old), self.pack_id, 0)
        (self.store / (d.digest(self.blobs["B"]) + ".zip")).write_bytes(b"partial")
        with self.assertRaisesRegex(ValueError, "stored artifact differs"):
            self.promote(1)
        self.assertEqual(d.parse((self.store / "B.json").read_bytes()), first)

    def test_rollback_is_channel_local(self):
        out = StringIO()
        with redirect_stdout(out):
            d.rehearse(self.root, "rev1")
        self.assertEqual(out.getvalue().splitlines(), ["A r42 generation 1", "B r41 generation 3"])


if __name__ == "__main__":
    unittest.main()
