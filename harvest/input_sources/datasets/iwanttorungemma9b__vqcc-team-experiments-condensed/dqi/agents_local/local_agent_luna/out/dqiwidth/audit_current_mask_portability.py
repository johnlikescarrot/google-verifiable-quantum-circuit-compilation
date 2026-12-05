#!/usr/bin/env python3
"""Check whether Sol-C's exact masked-pair proofs port to the current base."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_KMB = Path('/workspaces/dfthc_work/submission_build/stage_L_compliant/dqi.kmb')
BASE_KMX = Path('/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/cd71c482.kmx')
CURRENT_PAIRS = Path('/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/base_mask_pairs.json')
SOLC = ROOT / 'bundle/dqi_width/solc_maskwidth'
OUT = Path(__file__).with_name('current_mask_portability.json')


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def line_count(path):
    count = 0
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            count += block.count(b'\n')
    return count


base_pairs = json.loads(CURRENT_PAIRS.read_text())
solc_pairs = json.loads((SOLC / 'mask_pairs.json').read_text())
proof = json.loads((SOLC / 'mask_pair_proofs.json').read_text())['groups']

keys = ('F', 'a', 'b', 'u', 'v')
base_tuples = [tuple(p[k] for k in keys) for p in base_pairs]
solc_tuples = [tuple(p[k] for k in keys) for p in solc_pairs]

groups = []
for p in base_pairs:
    if not groups or p['line'] != groups[-1][-1]['line'] + 7 or p['F'] != groups[-1][-1]['F']:
        groups.append([])
    groups[-1].append(p)

current_region_hashes = []
with BASE_KMX.open('rb') as src:
    phase_target_counts = []
    for group in groups:
        src.seek(group[-1]['offset'])
        for _ in range(7):
            src.readline()
        start = src.tell()
        end = min(p['uses'][0][1] for p in group)
        data = src.read(end - start)
        current_region_hashes.append(hashlib.sha256(data).hexdigest())

    for p in base_pairs:
        src.seek(p['uses'][2][1])
        hmr = src.readline().decode().rstrip('\n')
        match = re.fullmatch(r'HMR q' + str(p['v']) + r' (b[0-9]+)', hmr)
        if not match:
            phase_target_counts.append(0)
            continue
        bit = match.group(1)
        target = f'CZ q{p["F"]} q{p["b"]} if {bit}'
        count = 0
        for _ in range(84):
            line = src.readline().decode().rstrip('\n')
            count += line == target
            if line in (f'BIT_STORE0 {bit}', f'BIT_STORE1 {bit}', f'BIT_INVERT {bit}'):
                break
            if line.startswith('HMR ') and line.split()[-1] == bit:
                break
        phase_target_counts.append(count)

section_ranges = {
    'extract': (2698119, 7849961),
    'synthesis': (7849962, 13265357),
    'convert': (13265358, 18957084),
    'scan': (18957085, 42511024),
    'unconvert': (42511025, 47756103),
    'unsynthesis': (47756104, 53454939),
    'unextract': (53454940, 60858577),
}
by_section = {
    name: sum(lo <= p['line'] <= hi for p in base_pairs)
    for name, (lo, hi) in section_ranges.items()
}

proofs_all_pass = all(p['proven'] for p in proof)
region_hashes_match = len(proof) == len(groups) and all(
    p['main_sha256'] == h for p, h in zip(proof, current_region_hashes)
)
tuple_sequence_matches = base_tuples == solc_tuples
phase_uses_pass = len(phase_target_counts) == len(base_pairs) and all(n == 1 for n in phase_target_counts)

result = {
    'base_kmb': str(BASE_KMB),
    'base_kmb_sha256': sha256(BASE_KMB),
    'base_kmx': str(BASE_KMX),
    'base_kmx_sha256': sha256(BASE_KMX),
    'base_kmx_lines': line_count(BASE_KMX),
    'solc_rewrite_kmb_sha256': sha256(SOLC / 'mask_width_rewrite.kmb'),
    'solc_rewrite_kmx_lines': line_count(Path('/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth/solc_rewrite.kmx')),
    'pair_count': len(base_pairs),
    'pair_sequence_matches_solc': tuple_sequence_matches,
    'groups': len(groups),
    'group_sizes': dict(sorted(Counter(map(len, groups)).items())),
    'solc_local_groups_proven': proofs_all_pass,
    'identical_proved_middle_regions': sum(
        p['main_sha256'] == h for p, h in zip(proof, current_region_hashes)
    ),
    'all_middle_region_hashes_match': region_hashes_match,
    'exactly_one_phase_target_before_overwrite_per_pair': phase_uses_pass,
    'phase_target_failures': sum(n != 1 for n in phase_target_counts),
    'pair_locations_by_section': by_section,
    'global_width_effect': 'not established; Sol-C liveness remains Q=892',
    'status': 'LOCAL_PROOF_PORTS_TO_CURRENT_BASE' if (
        tuple_sequence_matches and proofs_all_pass and region_hashes_match and phase_uses_pass
    ) else 'PORTABILITY_CHECK_FAILED',
}
OUT.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
