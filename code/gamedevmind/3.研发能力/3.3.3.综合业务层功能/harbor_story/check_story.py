"""Cross-check the small narrative tree with the original voyage and the Unity run."""
import argparse
import csv
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'beacon_design'))
from beacon import BAY, voyage


def fingerprint(name):
    return sha256((ROOT / name).read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def inspect(story, rows):
    nodes = {n['path']: n for n in story['nodes']}
    if len(nodes) != len(story['nodes']) or story['version'] != 1:
        raise ValueError('duplicate route or unsupported version')
    seen, endings = set(), {}
    todo = ['L']
    while todo:
        path = todo.pop()
        if path not in nodes:
            raise ValueError('missing branch')
        seen.add(path)
        node = nodes[path]
        if any(not node[k].strip() for k in ('place', 'task', 'speaker', 'line', 'known', 'beat')):
            raise ValueError('missing text')
        if '白鹭号' in node['line'] or '我姐' in node['line']:
            raise ValueError('early disclosure')
        result = voyage(BAY, path)
        keys = [c['key'] for c in node['choices']]
        if any(not c['text'].strip() or not c['note'].strip() for c in node['choices']):
            raise ValueError('missing choice')
        if result['status'] == 'sailing':
            if sorted(keys) != ['D', 'L']:
                raise ValueError('missing or repeated action')
            todo.extend(path + k for k in keys)
        elif keys:
            raise ValueError('action after ending')
        else:
            endings[path] = {k: result[k] for k in ('status', 'fuel', 'score')}
    if seen != set(nodes):
        raise ValueError('unreachable route')
    remaining = set(product(endings, ('0', '1'), ('play', 'skip', 'reload')))
    for row in rows:
        path, read, mode = key = row['path'], row['read'], row['mode']
        if key not in remaining:
            raise ValueError('duplicate or unknown run')
        remaining.remove(key)
        node = nodes[path]
        cues = len(path) - 1 if mode == 'play' else 0
        if (row['line'] != node['known' if read == '1' else 'line']
                or row['task'] != node['task'] or int(row['cues']) != cues):
            raise ValueError(f'incorrect task, line or cues for {key}')
    if remaining:
        raise ValueError('incomplete evidence')
    return endings


def report(path):
    evidence = json.loads((ROOT / 'capture.json').read_text(encoding='utf-8'))
    names = ('story.json', 'HarborStory.cs', 'capture.py', 'results.csv')
    if evidence['sha256'] != {name: fingerprint(name) for name in names}:
        raise ValueError('inputs or baseline changed, repeat Unity capture')
    story = json.loads((ROOT / 'story.json').read_text(encoding='utf-8'))
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    return dict(endings=inspect(story, rows), runs=len(rows), sha256=evidence['sha256'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--results', type=Path, default=ROOT / 'results.csv')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    result = json.dumps(report(args.results), indent=2)
    if args.out:
        with args.out.open('x', encoding='utf-8') as f:
            f.write(result + '\n')
    print(result)
