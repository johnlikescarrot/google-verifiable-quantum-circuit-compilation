#!/usr/bin/env python3
"""Inventory collected files and select a complete candidate archive.

Selection is not optimization or evidence of a leaderboard score. If multiple
valid archives differ, an explicit --select path is required. No sample fallback
or automatic submission is performed.
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path


def digest_stream(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b''):
        h.update(chunk)
    return h.hexdigest()


def digest_file(path):
    with path.open('rb') as f:
        return digest_stream(f)


def inspect_archive(path):
    with zipfile.ZipFile(path) as z:
        files = [i for i in z.infolist() if not i.is_dir()]
        names = [i.filename for i in files]
        if len(names) != len(set(names)):
            raise ValueError('duplicate archive members')
        if any(n.startswith('/') or '..' in Path(n).parts or '\\' in n for n in names):
            raise ValueError('unsafe member path')
        for task in ('invsqrt', 'dqi'):
            if sum(f'{task}.{ext}' in names for ext in ('kmb', 'kmx')) != 1:
                raise ValueError(f'expected exactly one {task} circuit')
        if 'dfthcsos/submission.npz' not in names:
            raise ValueError('missing chemistry table')
        angles = [n for n in names if re.fullmatch(r'dfthcsos/angle_k_\d+\.(kmb|kmx)', n)]
        indexes = [int(re.search(r'angle_k_(\d+)', n).group(1)) for n in angles]
        if not indexes or sorted(indexes) != list(range(len(indexes))):
            raise ValueError('missing or duplicate angle indices')
        allowed = set(angles) | {'dfthcsos/submission.npz', 'invsqrt.kmb', 'invsqrt.kmx', 'dqi.kmb', 'dqi.kmx'}
        if set(names) - allowed:
            raise ValueError('unexpected archive members')
        members = {}
        for info in files:
            with z.open(info) as f:
                members[info.filename] = {'size': info.file_size, 'sha256': digest_stream(f)}
        return members


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--downloaded', default='downloaded')
    ap.add_argument('--out', default='submission.zip')
    ap.add_argument('--report', default='analysis_report.json')
    ap.add_argument('--select', help='Explicit candidate archive path, after review')
    args = ap.parse_args()
    root = Path(args.downloaded)
    if not root.is_dir():
        ap.error('download directory does not exist')
    report = {'files': [], 'candidates': [], 'selected': None,
              'limitations': ['No circuit optimization or score verification is performed.',
                              'Nested archives and loose circuits are not assembled automatically.']}
    for path in sorted(p for p in root.rglob('*') if p.is_file()):
        item = {'path': str(path), 'size': path.stat().st_size, 'sha256': digest_file(path)}
        report['files'].append(item)
        # Competition and dataset archives may be enormous and are not necessarily submissions.
        if path.suffix.lower() == '.zip' and ('outputs' in path.parts or path.name.startswith('submission')):
            try:
                item['members'] = inspect_archive(path)
                report['candidates'].append(item)
            except (ValueError, OSError, zipfile.BadZipFile) as e:
                item['not_candidate'] = str(e)
    selected = None
    if args.select:
        selected = next((x for x in report['candidates'] if Path(x['path']).resolve() == Path(args.select).resolve()), None)
        if not selected:
            report['error'] = 'Explicit selection is not a complete candidate archive.'
    elif report['candidates']:
        # Only automatically choose when all candidates have identical member hashes.
        signatures = {tuple(sorted((n, m['sha256']) for n, m in c['members'].items())) for c in report['candidates']}
        if len(signatures) == 1:
            selected = report['candidates'][0]
        else:
            report['error'] = 'Multiple different candidates: evaluate them and select explicitly.'
    else:
        report['error'] = 'No complete candidate archive found; no submission created.'
    if selected:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.resolve() == Path(selected['path']).resolve():
            raise ValueError('output cannot overwrite source')
        shutil.copyfile(selected['path'], out)
        report['selected'] = {'source': selected['path'], 'sha256': digest_file(out), 'status': 'unverified'}
    Path(args.report).write_text(json.dumps(report, indent=2) + '\n')
    if not selected:
        print(report['error'], file=sys.stderr)
        return 1
    print(f"Selected {selected['path']} (unverified); wrote {args.out}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
