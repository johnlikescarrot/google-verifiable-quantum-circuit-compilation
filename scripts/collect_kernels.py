#!/usr/bin/env python3
"""Collect score-sorted public Kaggle kernels, their metadata, output and logs."""
import json
import re
import sys
from pathlib import Path

COMPETITION = 'google-verifiable-quantum-circuit-compilation'
REF = re.compile(r'^[A-Za-z0-9_-]+/[A-Za-z0-9_-]+$')


def collect(api, root):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    kernels = api.kernels_list(competition=COMPETITION, sort_by='scoreDescending', page=1, page_size=10) or []
    manifest = {'competition': COMPETITION, 'sort': 'scoreDescending',
                'limitations': ['API does not expose the UI excludeNonAccessedDatasources filter; ranking may differ.',
                                'Metadata may name input datasets, which are not downloaded by this collector.',
                                'Ranks refer to public kernels, not necessarily top leaderboard submissions.',
                                'Sources and outputs are current versions, not necessarily the versions associated with the ranked score.'],
                'kernels': []}
    failures = []
    if len(kernels) != 10:
        failures.append(f'Expected 10 kernels, received {len(kernels)}')
    for rank, kernel in enumerate(kernels, 1):
        ref = kernel.ref or ''
        entry = {'rank': rank, 'ref': ref, 'source': 'pending', 'output': 'pending'}
        manifest['kernels'].append(entry)
        if not REF.fullmatch(ref):
            entry['source'] = entry['output'] = 'invalid ref'
            failures.append(f'Invalid kernel ref at rank {rank}')
            continue
        dest = root / f'{rank:02d}' / ref.replace('/', '__')
        for label, action in [('source', lambda: api.kernels_pull(ref, str(dest / 'source'), metadata=True)),
                              ('output', lambda: api.kernels_output(ref, str(dest / 'output'), force=True))]:
            try:
                action()
                entry[label] = 'ok'
            except Exception as exc:
                # Do not include exception text: it may contain signed URLs or secrets.
                entry[label] = f'failed ({type(exc).__name__})'
                failures.append(f'{rank}: {label} failed ({type(exc).__name__})')
    manifest['failures'] = failures
    (root / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return failures


def main():
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    failures = collect(api, sys.argv[1] if len(sys.argv) > 1 else 'collected')
    for failure in failures:
        print(failure, file=sys.stderr)
    return bool(failures)


if __name__ == '__main__':
    sys.exit(main())
