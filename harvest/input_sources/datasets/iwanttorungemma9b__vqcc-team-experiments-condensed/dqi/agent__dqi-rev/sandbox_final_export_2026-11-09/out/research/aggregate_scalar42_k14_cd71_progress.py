"""Merge exact k=14 local-tensor range checkpoints."""
import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).parent
TOTAL = math.comb(42, 14)
SPLIT = TOTAL // 2
INPUTS = [('part_a', 0, SPLIT), ('part_b', SPLIT, TOTAL)]


def first_json(path):
    return json.JSONDecoder().raw_decode(path.read_text().lstrip())[0]


def alive(pid_path):
    if not pid_path.exists():
        return False
    try:
        os.kill(int(pid_path.read_text().strip()), 0)
        return True
    except (ProcessLookupError, ValueError, PermissionError):
        return False


rows = []
witnesses = []
for name, start, end in INPUTS:
    prefix_path = ROOT / f'scalar42_k14_{name}_progress.json'
    segment_path = ROOT / f'scalar42_k14_{name}_segment_progress.json'
    pid_path = ROOT / f'scalar42_k14_{name}.pid'
    prefix = first_json(prefix_path) if prefix_path.exists() and prefix_path.stat().st_size else None
    segment = first_json(segment_path) if segment_path.exists() and segment_path.stat().st_size else None

    if prefix is None:
        row = {
            'result': 'NOT_STARTED', 'part': name, 'subset_size': 14,
            'start_ordinal': start, 'end_ordinal': end, 'next_ordinal': start,
            'examined': 0, 'output_dependent': 0, 'rank_one_slice_tests': 0,
            'local_replacements': 0,
            'output_rank_histogram': {str(i): 0 for i in range(1, 15)},
            'checkpoint_chain': [],
        }
        if segment is not None:
            assert segment['part'] == name and segment['subset_size'] == 14
            assert segment['start_ordinal'] == start and segment['end_ordinal'] == end
            assert segment['next_ordinal'] == start + segment['examined']
            assert sum(segment['output_rank_histogram'].values()) == segment['examined']
            row.update({k: segment[k] for k in (
                'result', 'next_ordinal', 'examined', 'output_dependent',
                'rank_one_slice_tests', 'local_replacements', 'output_rank_histogram')})
            row['checkpoint_chain'] = [{
                'file': segment_path.name, 'start_ordinal': start,
                'end_ordinal': segment['next_ordinal'], 'examined': segment['examined'],
            }]
        elif alive(pid_path):
            row['result'] = 'RUNNING'
    else:
        assert prefix['part'] == name and prefix['subset_size'] == 14
        assert prefix['start_ordinal'] == start and prefix['end_ordinal'] == end
        assert prefix['next_ordinal'] == start + prefix['examined']
        assert sum(prefix['output_rank_histogram'].values()) == prefix['examined']
        row = {k: prefix[k] for k in (
            'result', 'part', 'subset_size', 'start_ordinal', 'end_ordinal',
            'next_ordinal', 'examined', 'output_dependent', 'rank_one_slice_tests',
            'local_replacements', 'output_rank_histogram')}
        row['checkpoint_chain'] = [{
            'file': prefix_path.name, 'start_ordinal': start,
            'end_ordinal': prefix['next_ordinal'], 'examined': prefix['examined'],
        }]
        if segment is not None:
            assert segment['part'] == name and segment['subset_size'] == 14
            assert segment['start_ordinal'] == prefix['next_ordinal']
            assert segment['end_ordinal'] == end
            assert segment['next_ordinal'] == segment['start_ordinal'] + segment['examined']
            assert sum(segment['output_rank_histogram'].values()) == segment['examined']
            row['result'] = segment['result']
            for key in ('output_dependent', 'rank_one_slice_tests', 'local_replacements'):
                row[key] += segment[key]
            row['examined'] += segment['examined']
            row['next_ordinal'] = segment['next_ordinal']
            row['output_rank_histogram'] = {
                str(i): prefix['output_rank_histogram'].get(str(i), 0)
                + segment['output_rank_histogram'].get(str(i), 0)
                for i in range(1, 15)
            }
            row['checkpoint_chain'].append({
                'file': segment_path.name, 'start_ordinal': segment['start_ordinal'],
                'end_ordinal': segment['next_ordinal'], 'examined': segment['examined'],
            })
        if row['result'] == 'RUNNING' and not alive(pid_path):
            row['result'] = 'INTERRUPTED'

    if row['result'] == 'WITNESS':
        source = segment_path if segment is not None else prefix_path
        witness_path = Path(str(source) + '.witness.json')
        assert witness_path.exists(), f'missing durable witness: {witness_path}'
        witness = json.loads(witness_path.read_text())
        assert witness['result'] == 'WITNESS' and witness['part'] == name
        witnesses.append(str(witness_path.relative_to(ROOT.parent.parent)))
    if row['result'] == 'RUNNING' and not alive(pid_path):
        row['result'] = 'INTERRUPTED'
    rows.append(row)

assert INPUTS[0][1] == 0 and INPUTS[0][2] == INPUTS[1][1] and INPUTS[1][2] == TOTAL
examined = sum(row['examined'] for row in rows)
statuses = [row['result'] for row in rows]
result = ('WITNESS' if 'WITNESS' in statuses else
          'INTERRUPTED' if 'INTERRUPTED' in statuses else
          'PASS' if all(status == 'PASS' for status in statuses) else 'RUNNING')
progress = {
    'result': result, 'run_state': 'RUNNING_ON_CD71_IDENTICAL_TENSOR',
    'subset_size': 14, 'total_subsets': TOTAL, 'examined': examined,
    'output_dependent': sum(row['output_dependent'] for row in rows),
    'rank_one_slice_tests': sum(row['rank_one_slice_tests'] for row in rows),
    'local_replacements': sum(row['local_replacements'] for row in rows),
    'output_rank_histogram': {
        str(i): sum(row['output_rank_histogram'].get(str(i), 0) for row in rows)
        for i in range(1, 15)
    },
    'partition_ranges': [{key: row[key] for key in (
        'part', 'start_ordinal', 'end_ordinal', 'examined', 'next_ordinal')}
        for row in rows],
    'worker_statuses': statuses, 'worker_progress': rows,
    'witness_artifacts': witnesses,
    'cd71_tensor_block_sha256': '260d40482e2ffd5758c0ada5e4c55db55ecc980960a0a842c03033dc53d05b98',
    'scope': 'Exact local rank-one replacement search across every 14-term subset of the 42-term S68 tensor.',
}
(ROOT / 'scalar42_local_tensor_first_k14_witness_progress.json').write_text(json.dumps(progress, indent=2) + '\n')
print(json.dumps({key: progress[key] for key in (
    'result', 'examined', 'total_subsets', 'output_dependent',
    'rank_one_slice_tests', 'local_replacements', 'worker_statuses')}, indent=2))
