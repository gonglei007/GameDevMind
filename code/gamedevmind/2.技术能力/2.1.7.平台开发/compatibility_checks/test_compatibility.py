import json
import unittest

import run


class Boundaries(unittest.TestCase):
    def test_split_and_coalesced(self):
        wire = run.pack("区") + run.pack("ok")
        for index in range(len(wire) + 1):
            self.assertEqual(list(run.decode([wire[:index], wire[index:]])), ["区", "ok"])

    def test_invalid_lengths(self):
        for value in (0, 1025):
            with self.assertRaises(ValueError):
                list(run.decode([value.to_bytes(2, "big")]))
        for wire in [b"\x00", run.pack("区")[:-1]]:
            with self.assertRaises(EOFError):
                list(run.decode([wire]))

    def test_intent_types(self):
        valid = {"action": "chase", "target": 1, "tick": 1}
        for item in [dict(valid, target=True), dict(valid, tick=True), dict(valid, amount=100), []]:
            self.assertEqual(run.decide(item, 1, {1}), "patrol")

    def test_observations(self):
        data = {"js": json.loads(run.node("runtime.mjs").stdout), "tcp": run.transport(),
                "trace": run.trace(), "ai": run.decisions()}
        run.validate(data)
        for field in data:
            with self.assertRaises((ValueError, KeyError)):
                run.validate({**data, field: {}})


if __name__ == "__main__":
    unittest.main()
