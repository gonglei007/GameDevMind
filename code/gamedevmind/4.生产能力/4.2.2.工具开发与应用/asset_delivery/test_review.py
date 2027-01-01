import unittest
from assets import index
from build import compile_pack
from demo import sample


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.doc = sample()
        self.row = index(self.doc["assets"])["icon"]

    def reject(self):
        with self.assertRaisesRegex(ValueError, "review required: icon"):
            compile_pack(self.doc)

    def test_changed_content(self):
        self.row["data"] = "red-v2"
        self.reject()
        self.row["review"]["data"] = "red-v2"
        self.assertIn(b"red-v2", compile_pack(self.doc))

    def test_changed_source(self):
        self.row["source"] = "brief-18"
        self.reject()

    def test_incomplete_review(self):
        for key, value in (("by", " "), ("decision", "pending")):
            original = self.row["review"][key]
            self.row["review"][key] = value
            self.reject()
            self.row["review"][key] = original

    def test_metadata_not_in_runtime_pack(self):
        data = compile_pack(self.doc)
        self.assertNotIn(b"art-lead", data)
        self.assertNotIn(b"brief-17", data)
