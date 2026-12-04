#!/usr/bin/env python3
"""Run official local verifiers. Full mode uses verifier-default shot counts.

The default empty salt is not Kaggle's hidden salt; a local pass is not a
leaderboard score or a guarantee of a pass under another salt.
"""
import argparse
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from analyze import inspect_archive


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--submission', default='submission.zip')
    parser.add_argument('--competition-data', default='competition_data/unzipped')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--fast', action='store_true', help='chemistry only; not complete verification')
    modes.add_argument('--full', action='store_true', help='all three verifiers using their default shot counts')
    parser.add_argument('--salt', default='', help='local salt (default empty; not the Kaggle hidden salt)')
    parser.add_argument('--report', default='verification_report.json')
    args = parser.parse_args()
    submission = Path(args.submission).resolve()
    inspect_archive(submission)
    ver = (Path(args.competition_data) / 'verifiers').resolve()
    if not (ver / 'dfthcsos' / 'verify.py').is_file():
        raise FileNotFoundError(f'Official verifiers not found at {ver}')
    report = {'mode': 'full' if args.full else 'fast', 'salt': args.salt,
              'note': 'Local verification only; no leaderboard score inferred.', 'results': {}}
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with zipfile.ZipFile(submission) as z:
            z.extractall(root)  # inspect_archive validated member paths above
        commands = [('dfthcsos', ver / 'dfthcsos' / 'verify.py', root / 'dfthcsos')]
        if args.full:
            for name in ('invsqrt', 'dqi'):
                circuit = next(p for p in (root / f'{name}.kmb', root / f'{name}.kmx') if p.exists())
                commands.append((name, ver / name / f'verify_submission_{name}.py', circuit))
        for name, script, circuit in commands:
            print(f'Running {name} verifier...', flush=True)
            run = subprocess.run([sys.executable, str(script), str(circuit), '--salt', args.salt],
                                 cwd=ver, capture_output=True, text=True, timeout=7200)
            try:
                result = json.loads(run.stdout)
            except json.JSONDecodeError:
                result = {'status': 'ERROR', 'stdout': run.stdout[-5000:], 'stderr': run.stderr[-5000:]}
            report['results'][name] = result
            Path(args.report).write_text(json.dumps(report, indent=2) + '\n')
            print(json.dumps(result, indent=2), flush=True)
            if run.returncode != 0 or result.get('status') != 'PASS':
                print(f'{name} verifier did not PASS', file=sys.stderr)
                return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
