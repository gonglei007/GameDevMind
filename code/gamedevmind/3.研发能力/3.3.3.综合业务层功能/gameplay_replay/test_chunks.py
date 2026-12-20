import unittest
from itertools import permutations
from world import Chunks


class ChunkTests(unittest.TestCase):
    def test_same_chunk_coalesces(self):
        c = Chunks(self.fail)
        request = c.move(0, 0)
        self.assertIsNone(c.move(3, 3))
        self.assertTrue(c.complete(*request, "A"))
        self.assertIsNone(c.move(0, 0))
        self.assertEqual(c.live, {(0, 0): "A"})

    def test_negative_edge(self):
        c = Chunks(self.fail)
        self.assertEqual(c.move(-1, -4)[0], (-1, -1))
        self.assertEqual(c.move(-5, 0)[0], (-2, 0))
        with self.assertRaises(ValueError):
            c.move(0, 0, 0)

    def test_every_return_order(self):
        for order in permutations(range(3)):
            released = []
            c = Chunks(released.append)
            req = [c.move(q, 0) for q in (0, -1, 0)]
            for i in order:
                c.complete(*req[i], i)
            self.assertEqual(c.live, {(0, 0): 2})
            self.assertCountEqual(released, [0, 1])
            c.close()
            c.close()
            self.assertCountEqual(released, [0, 1, 2])

    def test_evict_and_late_after_close(self):
        released = []
        c = Chunks(released.append)
        c.complete(*c.move(0, 0), "A")
        late = c.move(4, 0)
        self.assertEqual(released, ["A"])
        c.close()
        self.assertFalse(c.complete(*late, "B"))
        self.assertEqual(released, ["A", "B"])
        self.assertEqual(c.live, {})
