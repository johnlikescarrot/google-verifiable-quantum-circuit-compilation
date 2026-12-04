#!/usr/bin/env python3
"""Collect the first N accessible Kaggle code results sorted by score.

Requires Kaggle API credentials and access to all referenced data. The API's
list endpoint does not expose the website's excludeNonAccessedDatasources
filter; compare the resulting manifest with the website before using it as
an exact representation of that view. Failed downloads are recorded and cause
a nonzero exit; accessible partial results are retained for inspection.
"""
import argparse
import json
import sys
from pathlib import Path


def safe_slug(ref):
    return ref.replace('/', '__')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--competition', default='google-verifiable-quantum-circuit-compilation')
    parser.add_argument('--top-n', type=int, default=10)
    parser.add_argument('--out-dir', default='downloaded')
    args = parser.parse_args()
    if not 1 <= args.top_n <= 100:
        parser.error('--top-n must be between 1 and 100')
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    kernels = api.kernels_list(competition=args.competition, sort_by='scoreDescending', page_size=args.top_n, page=1) or []
    manifest = {'competition': args.competition, 'sort_by': 'scoreDescending',
                'website_filter_reproduced': False, 'requested': args.top_n,
                'kernels': [], 'datasets': {}, 'dependencies': {}, 'errors': []}
    def save():
        (out / 'kernels_list.json').write_text(json.dumps(manifest, indent=2, default=str) + '\n')
    def failure(label, exc):
        message = f'{label}: {type(exc).__name__}: {exc}'
        print(message, file=sys.stderr)
        manifest['errors'].append(message)
        save()
    if len(kernels) != args.top_n:
        failure('listing', ValueError(f'expected {args.top_n} kernels, got {len(kernels)}'))
    datasets = {'sohier/verifiable-circuit-compilation-starter-kit'}
    pending = []
    seen = set()
    for rank, k in enumerate(kernels, 1):
        ref = getattr(k, 'ref', None)
        if not ref or ref in seen:
            failure('listing', ValueError(f'missing or duplicate kernel ref at rank {rank}'))
            continue
        seen.add(ref)
        entry = {'rank': rank, 'ref': ref, 'title': getattr(k, 'title', ''), 'source': False, 'output': False}
        manifest['kernels'].append(entry)
        pending.append((ref, entry, 'kernels'))
    # Pull referenced kernel sources/outputs too; these can contain the actual inputs.
    index = 0
    while index < len(pending):
        ref, entry, category = pending[index]
        index += 1
        code_dir = out / category / safe_slug(ref)
        try:
            api.kernels_pull(ref, path=str(code_dir), metadata=True, quiet=False)
            meta = json.loads((code_dir / 'kernel-metadata.json').read_text())
            entry['source'] = True
            entry['metadata'] = meta
            datasets.update(d for d in meta.get('dataset_sources', []) if d)
            for parent in meta.get('kernel_sources', []):
                if parent and parent not in seen:
                    seen.add(parent)
                    dep = {'ref': parent, 'source': False, 'output': False}
                    manifest['dependencies'][parent] = dep
                    pending.append((parent, dep, 'dependencies'))
        except Exception as exc:
            failure(f'{ref} source', exc)
        try:
            paths, token = api.kernels_output(ref, path=str(out / 'outputs' / safe_slug(ref)), force=True, quiet=False)
            if token:
                raise RuntimeError('output pagination incomplete')
            entry['output'] = True
            entry['output_files'] = [str(p) for p in paths]
        except Exception as exc:
            failure(f'{ref} output', exc)
        try:
            listing, token, visited = [], None, set()
            while True:
                page = api.kernels_list_files(ref, page_token=token, page_size=100)
                for f in page.files or []:
                    listing.append({'name': getattr(f, 'name', None), 'size': getattr(f, 'size', None)})
                token = getattr(page, 'next_page_token', None) or getattr(page, 'nextPageToken', None)
                if not token:
                    break
                if token in visited:
                    raise RuntimeError('repeated kernel file page token')
                visited.add(token)
            entry['file_listing'] = listing
        except Exception as exc:
            failure(f'{ref} file listing', exc)
        save()
    try:
        (out / 'competition_data').mkdir(exist_ok=True)
        api.competition_download_files(args.competition, path=str(out / 'competition_data'), force=True, quiet=False)
        manifest['competition_data'] = 'downloaded'
    except Exception as exc:
        failure('competition data', exc)
    for ds in sorted(datasets):
        try:
            api.dataset_download_files(ds, path=str(out / 'datasets' / safe_slug(ds)), force=True, quiet=False, unzip=False)
            manifest['datasets'][ds] = 'downloaded'
        except Exception as exc:
            manifest['datasets'][ds] = 'failed'
            failure(f'dataset {ds}', exc)
        save()
    save()
    if manifest['errors']:
        print(f"Collection incomplete: {len(manifest['errors'])} error(s); see {out / 'kernels_list.json'}", file=sys.stderr)
        return 1
    print('Collection completed. Compare the manifest against the website filter before asserting an exact top ten.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
