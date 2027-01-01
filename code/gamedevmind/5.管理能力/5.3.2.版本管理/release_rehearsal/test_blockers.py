import unittest
from demo import BLOCKED
from planning import waiting


class BlockerTests(unittest.TestCase):
    def test_shared_dependency(self):
        self.assertEqual(waiting(10, BLOCKED), {"build": (3, 8)})

    def test_another_cause(self):
        self.assertEqual(waiting(10, BLOCKED + [("five", "account", 9, False)]),
                         {"build": (3, 8), "account": (1, 1)})

    def test_resolved(self):
        self.assertEqual(waiting(10, [(t, c, s, True) for t, c, s, _ in BLOCKED]), {})

    def test_duplicate_and_future(self):
        for row in (BLOCKED[0], ("five", "build", 11, False)):
            with self.assertRaises(ValueError):
                waiting(10, BLOCKED + [row])
