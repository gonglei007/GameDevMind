import unittest
from media import mix, wav_roundtrip
from demo import TONE


class MixTests(unittest.TestCase):
    def test_saturation(self):
        self.assertEqual(mix(TONE, TONE), ([32767, -32768, 0], 2))

    def test_wav(self):
        samples, clipped = mix(TONE, TONE, 2)
        self.assertEqual(clipped, 0)
        self.assertEqual(wav_roundtrip(samples), (8000, TONE))

    def test_exact_limits(self):
        self.assertEqual(mix([32767, -32768], [0, 0]), ([32767, -32768], 0))

    def test_invalid(self):
        for args in (([], []), ([1], [0, 1]), ([0], [40000]), ([1], [1], 0)):
            with self.assertRaises(ValueError):
                mix(*args)
