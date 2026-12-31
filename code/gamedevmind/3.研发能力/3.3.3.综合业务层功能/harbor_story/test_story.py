import csv
import json
import unittest

from check_story import ROOT, inspect, report


class NarrativeTest(unittest.TestCase):
    def setUp(self):
        self.story = json.loads((ROOT / 'story.json').read_text(encoding='utf-8'))
        self.nodes = self.story['nodes']
        with (ROOT / 'results.csv').open(encoding='utf-8-sig', newline='') as f:
            self.rows = list(csv.DictReader(f))

    def reject(self, message):
        with self.assertRaisesRegex(ValueError, message):
            inspect(self.story, self.rows)

    def test_endings(self):
        run = report(ROOT / 'results.csv')
        self.assertEqual(run['runs'], 18)
        self.assertEqual(run['endings'], {
            'LL': dict(status='sunk', fuel=0, score=0),
            'LDL': dict(status='home', fuel=0, score=5),
            'LDD': dict(status='home', fuel=1, score=2)})

    def test_missing_branch(self):
        self.nodes.pop()
        self.reject('missing branch')

    def test_duplicate_route(self):
        self.nodes.append(self.nodes[0])
        self.reject('duplicate route')

    def test_unreachable(self):
        self.nodes.append(dict(self.nodes[-1], path='LLD'))
        self.reject('unreachable')

    def test_action_after_ending(self):
        self.nodes[-1]['choices'] = self.nodes[0]['choices']
        self.reject('after ending')

    def test_same_choice_twice(self):
        self.nodes[0]['choices'][0]['key'] = 'D'
        self.reject('repeated action')

    def test_disclosure(self):
        self.nodes[0]['line'] = self.nodes[0]['known']
        self.reject('early disclosure')

    def test_missing_line(self):
        self.nodes[0]['known'] = ' '
        self.reject('missing text')

    def test_mixed_read_state(self):
        self.rows[0]['line'] = self.rows[3]['line']
        self.reject('incorrect')

    def test_stale_cue(self):
        self.rows[2]['cues'] = '1'
        self.reject('incorrect')

    def test_missing_replay(self):
        self.rows.pop()
        self.reject('incomplete')

    def test_duplicate_result(self):
        self.rows[-1] = self.rows[0]
        self.reject('duplicate or unknown')


if __name__ == '__main__':
    unittest.main()
