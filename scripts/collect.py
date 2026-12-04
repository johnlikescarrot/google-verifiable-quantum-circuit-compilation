#!/usr/bin/env python3
"""Collect accessible score-sorted Kaggle notebooks without executing them."""
import json
import os
from pathlib import Path
import re
import sys

COMPETITION = 'google-verifiable-quantum-circuit-compilation'
SAFE_REF = re.compile(r'^[A-Za-z0-9_-]+/[A-Za-z0-9_-]+(?:/[0-9]+)?$')


def collect(api, root):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    report = {'competition': COMPETITION, 'sort': 'scoreDescending', 'notebooks': [], 'errors': [],
              'limitations': ['The Kaggle API does not expose the web UI excludeNonAccessedDatasources filter or notebook scores.',
                              'Kernel and model input dependencies are recorded but not recursively downloaded.',
                              'Listing order and current versions may differ from the browser at another time.']}
    def attempt(label, func):
        try:
            func()
        except Exception as exc:
            # Do not record exception text, which can contain signed URLs or other sensitive values.
            report['errors'].append({'item': label, 'type': type(exc).__name__})

    try:
        kernels = api.kernels_list(competition=COMPETITION, sort_by='scoreDescending', page_size=10) or []
        if len(kernels) != 10:
            report['errors'].append({'item': 'listing', 'type': f'Expected10Got{len(kernels)}'})
        datasets = set()
        for rank, kernel in enumerate(kernels[:10], 1):
            ref = kernel.ref
            if not SAFE_REF.fullmatch(ref):
                report['errors'].append({'item': f'rank-{rank}', 'type': 'InvalidRef'})
                continue
            version = kernel.current_version_number
            versioned_ref = f'{ref}/{version}' if version and len(ref.split('/')) == 2 else ref
            entry = {'rank': rank, 'ref': ref, 'version': version, 'title': kernel.title,
                     'dataset_sources': list(kernel.dataset_data_sources),
                     'kernel_sources': list(kernel.kernel_data_sources),
                     'competition_sources': list(kernel.competition_data_sources),
                     'model_sources': list(kernel.model_data_sources)}
            report['notebooks'].append(entry)
            datasets.update(entry['dataset_sources'])
            folder = root / 'notebooks' / f'{rank:02d}'
            attempt(f'{ref}:source', lambda: api.kernels_pull(versioned_ref, str(folder / 'source'), metadata=True))
            attempt(f'{ref}:output', lambda: api.kernels_output(versioned_ref, str(folder / 'output'), force=True))
        for index, dataset in enumerate(sorted(datasets), 1):
            if not SAFE_REF.fullmatch(dataset):
                report['errors'].append({'item': f'dataset-{index}', 'type': 'InvalidRef'})
                continue
            attempt(f'{dataset}:dataset', lambda: api.dataset_download_files(dataset, path=str(root / 'datasets' / f'{index:03d}'), force=True, unzip=False))
        report['dataset_directories'] = {f'{i:03d}': name for i, name in enumerate(sorted(datasets), 1)}
        attempt('competition:input', lambda: api.competition_download_files(COMPETITION, path=str(root / 'competition'), force=True, quiet=True))
    except Exception as exc:
        report['errors'].append({'item': 'listing', 'type': type(exc).__name__})
    (root / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


def main():
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    report = collect(api, os.environ.get('COLLECTION_DIR', 'collection'))
    print(f"Collected {len(report['notebooks'])} notebook records; {len(report['errors'])} errors. See manifest.json.")
    return bool(report['errors'])


if __name__ == '__main__':
    sys.exit(main())
