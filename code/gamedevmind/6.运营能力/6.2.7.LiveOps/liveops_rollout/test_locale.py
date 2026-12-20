import unittest
from checks import messages
from demo import SOURCE, TEXT


class LocaleTests(unittest.TestCase):
    def test_render_all(self):
        self.assertEqual(messages(SOURCE, TEXT), ["R1: 0 premios", "R1: 1 premio", "R1: 2 premios"])

    def test_reorder_and_escaped_braces(self):
        self.assertEqual(messages(SOURCE, dict(TEXT, one="{{OK}} {count}: {player}"))[1], "{OK} 1: R1")

    def test_missing_branch(self):
        with self.assertRaises(ValueError):
            messages(SOURCE, {"one": TEXT["one"]})

    def test_missing_repeated_or_bad_placeholder(self):
        for template in ("{player}", "{player} {count} {count}", "{player} {count.x}", "{player} {count"):
            with self.assertRaises(ValueError):
                messages(SOURCE, dict(TEXT, other=template))
