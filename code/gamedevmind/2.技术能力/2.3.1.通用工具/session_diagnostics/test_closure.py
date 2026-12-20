import unittest
import gc
import weakref
from systems import Actor, skill


class ClosureTests(unittest.TestCase):
    def test_once(self):
        actor = Actor()
        done = skill(actor)
        self.assertTrue(done())
        self.assertFalse(done())
        self.assertEqual(actor.hits, 1)

    def test_cancel(self):
        actor = Actor()
        done = skill(actor)
        done(cancel=True)
        self.assertFalse(done())
        self.assertEqual(actor.hits, 0)

    def test_collected(self):
        actor = Actor()
        ref, done = weakref.ref(actor), skill(actor)
        del actor
        gc.collect()
        self.assertIsNone(ref())
        self.assertFalse(done())

    def test_independent(self):
        actor = Actor()
        a, b = skill(actor), skill(actor)
        a(cancel=True)
        self.assertTrue(b())
        self.assertEqual(actor.hits, 1)
