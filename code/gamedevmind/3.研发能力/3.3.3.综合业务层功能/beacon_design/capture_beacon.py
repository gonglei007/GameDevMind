"""Compare two fresh Editor runs before writing the local reference files."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
VERSION = '2022.3.62f3'


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def capture(editor):
    project = Path(tempfile.mkdtemp(prefix="beacon-probe-"))
    for folder in ('Assets/Editor', 'ProjectSettings', 'Packages'):
        (project / folder).mkdir(parents=True)
    (project / 'ProjectSettings/ProjectVersion.txt').write_text(
        f'm_EditorVersion: {VERSION}\n', encoding='utf-8')
    (project / 'Packages/manifest.json').write_text('{"dependencies":{}}', encoding='utf-8')
    shutil.copyfile(ROOT / 'BeaconProbe.cs', project / 'Assets/Editor/BeaconProbe.cs')
    log = project / 'unity.log'
    print(log, flush=True)
    subprocess.run([str(editor), '-batchmode', '-nographics', '-projectPath', str(project),
                    '-job-worker-count', '2', '-logFile', str(log), '-executeMethod', 'BeaconProbe.Run'],
                   check=True, timeout=600)
    marker, = [s for s in log.read_text(encoding='utf-8', errors='replace').splitlines()
               if s.startswith('BEACON PlayMode ')]
    data = (project / 'beacon.csv').read_text(encoding='utf-8-sig')
    if not marker.startswith(f'BEACON PlayMode {VERSION} ') or not marker.endswith(f'rows={len(data.splitlines())-1}'):
        raise ValueError(marker)
    print(marker, flush=True)
    return data, marker


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('editor', type=Path)
    parser.add_argument('--write', action='store_true', help='replace the reviewed baseline')
    args = parser.parse_args()
    first = capture(args.editor)
    if first != capture(args.editor):
        raise ValueError('independent captures differ')
    data, marker = first
    csv_file = ROOT / 'beacon.csv'
    manifest = ROOT / 'beacon-capture.json'
    report = dict(matching_runs=2, log=marker, sha256={
        name: digest(ROOT / name) for name in ('BeaconProbe.cs', 'capture_beacon.py')})
    report['sha256']['beacon.csv'] = hashlib.sha256(data.encode()).hexdigest()
    if args.write:
        csv_file.write_text(data, encoding='utf-8', newline='\n')
        manifest.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8', newline='\n')
    elif data != csv_file.read_text(encoding='utf-8') or report != json.loads(manifest.read_text(encoding='utf-8')):
        raise ValueError('capture or source differs from baseline')


if __name__ == '__main__':
    main()
