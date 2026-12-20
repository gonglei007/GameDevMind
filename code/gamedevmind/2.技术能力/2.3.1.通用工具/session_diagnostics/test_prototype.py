import unittest
from diagnostics import exits

FLOW = {"wait": ["done", "failed"], "failed": ["retry"], "retry": ["failed"], "done": []}


class PrototypeTests(unittest.TestCase):
    def test_trapped(self):
        self.assertEqual(exits(FLOW, "wait", "done"), ([], ["failed", "retry"]))

    def test_repaired(self):
        fixed = dict(FLOW, failed=["retry", "done"])
        self.assertEqual(exits(fixed, "wait", "done"), ([], []))

    def test_orphan(self):
        self.assertEqual(exits(dict(FLOW, obsolete=[]), "wait", "done")[0], ["obsolete"])

    def test_invalid(self):
        for graph in (dict(FLOW, failed=["missing"]), dict(FLOW, done=["wait"])):
            with self.assertRaises(ValueError):
                exits(graph, "wait", "done")
