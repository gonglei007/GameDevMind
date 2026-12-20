import unittest
from systems import Decoder, loopback

WIRE = b"\x00\x02ok\x00\x018"


class StreamTests(unittest.TestCase):
    def test_loopback(self):
        self.assertEqual(loopback(WIRE), [b"ok", b"8"])

    def test_splits(self):
        for split in range(len(WIRE)+1):
            d = Decoder()
            self.assertEqual(d.feed(WIRE[:split])+d.feed(WIRE[split:]), [b"ok", b"8"])
            d.finish()

    def test_early_eof(self):
        for data in (WIRE[:1], WIRE[:-1]):
            with self.assertRaises(EOFError):
                loopback(data)

    def test_bad_size(self):
        for n in (0, 65):
            with self.assertRaises(ValueError):
                Decoder().feed(n.to_bytes(2, 'big'))
