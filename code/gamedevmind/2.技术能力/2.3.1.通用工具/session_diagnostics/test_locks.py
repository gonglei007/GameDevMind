import unittest
from queue import Queue
from threading import Barrier, Thread
from systems import Wallets


class LocksTests(unittest.TestCase):
    def test_opposite(self):
        bank = Wallets()
        start, finished = Barrier(2), Queue()
        def run(a, b):
            start.wait(timeout=3)
            finished.put(sum(bank.transfer(a, b, 1) for _ in range(100)))
        threads = [Thread(target=run, args=pair, daemon=True) for pair in [(1, 2), (2, 1)]]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=5)
            self.assertFalse(t.is_alive())
        self.assertEqual([finished.get_nowait() for _ in threads], [100, 100])
        self.assertEqual(bank.balances, {1: 100, 2: 100})

    def test_insufficient(self):
        bank = Wallets()
        self.assertFalse(bank.transfer(1, 2, 101))
        self.assertEqual(bank.balances, {1: 100, 2: 100})

    def test_exact(self):
        bank = Wallets()
        self.assertTrue(bank.transfer(2, 1, 100))
        self.assertEqual(bank.balances, {1: 200, 2: 0})

    def test_invalid(self):
        for args in [(1, 1, 1), (2, 1, 0), (1, 2, -1)]:
            with self.assertRaises(ValueError):
                Wallets().transfer(*args)
