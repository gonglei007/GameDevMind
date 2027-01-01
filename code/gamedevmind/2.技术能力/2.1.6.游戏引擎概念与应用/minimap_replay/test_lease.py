import unittest
from runtime import Icons


class LeaseTests(unittest.TestCase):
    def test_last_release(self):
        pool = Icons()
        a, b = pool.acquire("pin"), pool.acquire("pin")
        self.assertTrue(pool.release(a))
        self.assertFalse(pool.unloaded)
        pool.release(b)
        self.assertEqual(pool.unloaded, ["pin"])

    def test_stale_ticket(self):
        pool = Icons()
        a = pool.acquire("pin")
        pool.release(a)
        pool.acquire("pin")
        self.assertFalse(pool.release(a))
        self.assertEqual(pool.counts["pin"], 1)

    def test_foreign_ticket(self):
        pool = Icons()
        pool.acquire("pin")
        self.assertFalse(pool.release(Icons().acquire("pin")))
        self.assertEqual(pool.counts["pin"], 1)

    def test_independent(self):
        pool = Icons()
        a, b = pool.acquire("pin"), pool.acquire("star")
        pool.release(b)
        pool.release(a)
        self.assertEqual(pool.unloaded, ["star", "pin"])
        self.assertFalse(pool.tickets)
        self.assertFalse(pool.counts)
