"""Verify the archived Editor replay against the independent Python prototype."""
import csv
import json
import unittest

from beacon import MAPS, tuned, voyage
from capture_beacon import ROOT, VERSION, digest


def expected():
    for name, route, reef in [('dock', MAPS['dock'], 0),
                              *(('bay', tuned(n), n) for n in (4, 5, 6)),
                              ('cape', MAPS['cape'], 4)]:
        def walk(keys):
            before = voyage(route, keys)
            for action in 'DL':
                attempt = keys + action
                price = 1 if action == 'D' else route.stops[len(keys)][1]
                if price > before['fuel']:
                    with_error = False
                    try:
                        voyage(route, attempt)
                    except ValueError as error:
                        with_error = str(error) == 'not enough fuel'
                    if not with_error:
                        raise AssertionError(attempt)
                    result, status = before, 'refused'
                else:
                    result = voyage(route, attempt)
                    status = result['status']
                yield [str(v) for v in (name, route.fuel, reef, route.goal, attempt, status,
                                        len(result['steps']), result['fuel'], result['bank'],
                                        result['score'], int(result['score'] >= route.goal))]
                if status == 'sailing':
                    yield from walk(attempt)
        yield from walk('')


class CaptureTest(unittest.TestCase):
    def test_inputs_and_capture(self):
        evidence = json.loads((ROOT / 'beacon-capture.json').read_text(encoding='utf-8'))
        self.assertEqual(evidence['matching_runs'], 2)
        self.assertEqual(evidence['log'], f'BEACON PlayMode {VERSION} WindowsEditor rows=54')
        self.assertEqual(evidence['sha256'], {name: digest(ROOT / name) for name in
                                              ('capture_beacon.py', 'BeaconProbe.cs', 'beacon.csv')})

    def test_all_attempts(self):
        rows = list(csv.reader((ROOT / 'beacon.csv').read_text(encoding='utf-8').splitlines()))
        self.assertEqual(rows[0], 'map,fuel,reef,goal,keys,status,leg,oil,bank,score,pass'.split(','))
        self.assertEqual(len(rows[1:]), 54)
        self.assertEqual(rows[1:], list(expected()))
