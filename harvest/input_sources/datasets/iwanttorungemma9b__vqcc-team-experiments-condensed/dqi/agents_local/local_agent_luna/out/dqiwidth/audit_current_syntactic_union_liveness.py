#!/usr/bin/env python3
"""Exact current-value operand liveness for work qubits on the current KMX.

Each target write ends one qubit-value version and starts the next.  A version
is live after line p through its last later operand read, excluding that read
line itself.  Intersecting those intervals with the profile's exact symbolic
nonzero spans yields the work-wire demand profile without treating zero wires
as occupied.  Conditional operands are unioned syntactically; no branch or
Boolean-function pruning is applied here.
"""
from bisect import bisect_right
from collections import Counter
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import resource
import time

import numpy as np

ROOT = Path(__file__).resolve().parent
SCRATCH = Path('/mnt/storage/vqcc_scratch/dqi_width/luna_dqiwidth')
PROFILE = SCRATCH / 'current_symbolic_profile.json'
KMX = SCRATCH / 'cd71c482.kmx'
OUT_JSON = ROOT / 'current_syntactic_union_liveness.json'
OUT_RUNS = ROOT / 'current_peak_syntactic_union_liveness.json'
OUT_VERSIONS = SCRATCH / 'current_work_value_live_intervals.tsv.gz'
FIRST_WORK_Q = 840
LAST_WORK_Q = 891

started = time.monotonic()
profile = json.loads(PROFILE.read_text())
line_count = int(profile['lines'])
digest = hashlib.sha256()
with KMX.open('rb') as stream:
    for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
        digest.update(block)
source_sha = digest.hexdigest()
if source_sha != profile['source_kmx_sha256']:
    raise RuntimeError('KMX/profile SHA mismatch')

width = LAST_WORK_Q - FIRST_WORK_Q + 1
occupancy = [[] for _ in range(width)]
for q, start, end in profile['lifetimes']:
    if FIRST_WORK_Q <= q <= LAST_WORK_Q:
        occupancy[q - FIRST_WORK_Q].append((int(start), int(end)))
for q_ranges in occupancy:
    q_ranges.sort()

runs = []
for section, data in profile['sections'].items():
    for run_index, run in enumerate(data['peak_runs']):
        runs.append({
            'section': section,
            'peak_run': run_index,
            'start': int(run['start']),
            'end': int(run['end']),
            'length': int(run['end']) - int(run['start']) + 1,
            'max_occupancy': int(data['max_live_work_wires']),
            'occupied_lines_by_q': Counter(),
            'live_lines_by_q': Counter(),
            'occupied_at_start': {},
            'occupied_at_end': {},
            'live_at_start': {},
            'live_at_end': {},
        })
runs.sort(key=lambda item: (item['start'], item['end']))
run_starts = [run['start'] for run in runs]

# Occupancy is supplied by the existing exact symbolic profile. Check the full
# peak intervals, not just the profile's stored work_start snapshot.
for qr, q_ranges in enumerate(occupancy):
    q = FIRST_WORK_Q + qr
    cursor = 0
    for run in runs:
        while cursor < len(q_ranges) and q_ranges[cursor][1] <= run['start']:
            cursor += 1
        i = cursor
        while i < len(q_ranges) and q_ranges[i][0] <= run['end']:
            lo, hi = q_ranges[i]
            a, b = max(lo, run['start']), min(hi, run['end'] + 1)
            if a < b:
                run['occupied_lines_by_q'][q] += b - a
                if a <= run['start'] < b:
                    run['occupied_at_start'][q] = True
                if a <= run['end'] < b:
                    run['occupied_at_end'][q] = True
            i += 1

diff = np.zeros(line_count + 2, dtype=np.int32)
boundary_points = {}
for section, data in profile['sections'].items():
    lo, hi = map(int, data['range'])
    for label, point in ((f'{section}:before', lo - 1),
                         (f'{section}:first', lo),
                         (f'{section}:last', hi),
                         (f'{section}:after', hi + 1)):
        boundary_points.setdefault(point, []).append(label)
boundary_live = {label: {} for labels in boundary_points.values() for label in labels}
boundary_lines = sorted(boundary_points)

birth = [0] * width
last_read = [0] * width
last_read_op = [''] * width
last_read_reason = [''] * width
occ_cursor = [0] * width
version_writes = 0
live_nonzero_versions = 0
live_nonzero_intervals = 0
peak_overlap_count = 0
q_work_reads = 0
line_no = 0

phase_ops = {'Z', 'CZ', 'CCZ', 'NEG', 'R'}
ignored = {'APPEND_TO_REGISTER', 'REGISTER', 'INFO_TAG',
           'PUSH_CONDITION', 'POP_CONDITION'}

def occupied_at(qr, point):
    ranges = occupancy[qr]
    i = occ_cursor[qr]
    while i < len(ranges) and ranges[i][1] <= point:
        i += 1
    occ_cursor[qr] = i
    return i < len(ranges) and ranges[i][0] <= point < ranges[i][1]

def record_live_version(qr, start, end, op, reason, versions_out):
    """Record [start,end) active-after-line interval for a nonzero value."""
    global live_nonzero_versions, live_nonzero_intervals, peak_overlap_count
    if end <= start or not occupied_at(qr, start):
        return
    q = FIRST_WORK_Q + qr
    diff[start] += 1
    diff[end] -= 1
    live_nonzero_versions += 1
    versions_out.write(f'{q}\t{start}\t{end}\t{end}\t{op}\t{reason}\n')
    point_index = bisect_right(boundary_lines, start - 1)
    while point_index < len(boundary_lines) and boundary_lines[point_index] < end:
        point = boundary_lines[point_index]
        for label in boundary_points[point]:
            boundary_live[label][q] = {'last_read_line': end,
                                       'last_read_opcode': op,
                                       'reason': reason}
        point_index += 1
    j = max(0, bisect_right(run_starts, start) - 1)
    while j < len(runs) and runs[j]['start'] < end:
        run = runs[j]
        a = max(start, run['start'])
        b = min(end, run['end'] + 1)
        if a < b:
            run['live_lines_by_q'][q] += b - a
            if a <= run['start'] < b:
                run['live_at_start'][q] = {'last_read_line': end,
                                           'last_read_opcode': op,
                                           'reason': reason}
            if a <= run['end'] < b:
                run['live_at_end'][q] = {'last_read_line': end,
                                         'last_read_opcode': op,
                                         'reason': reason}
            peak_overlap_count += 1
        j += 1
    live_nonzero_intervals += 1

with gzip.open(OUT_VERSIONS, 'wt', compresslevel=5) as versions_out:
    versions_out.write('q\tstart_after_line\tend_exclusive\tlast_read_line\tlast_read_opcode\treason\n')
    with KMX.open('r', encoding='utf-8') as source:
        for line in source:
            line_no += 1
            parts = line.split()
            if not parts:
                continue
            op = parts[0]
            if op in ignored:
                continue
            before_condition = parts[1:]
            if 'if' in before_condition:
                before_condition = before_condition[:before_condition.index('if')]
            q_ops = []
            for token in before_condition:
                if token.startswith('q') and token[1:].isdigit():
                    qi = int(token[1:])
                    if FIRST_WORK_Q <= qi <= LAST_WORK_Q:
                        q_ops.append(qi)
            if not q_ops:
                continue
            q_targets = set()
            if op in ('X', 'R', 'HMR'):
                q_targets.add(int(parts[1][1:]))
            elif op == 'CX' and parts[2].startswith('q'):
                q_targets.add(int(parts[2][1:]))
            elif op == 'CCX':
                q_targets.add(int(parts[3][1:]))
            elif op == 'CSWAP':
                q_targets.add(int(parts[2][1:]))
                q_targets.add(int(parts[3][1:]))
            elif op == 'SWAP':
                q_targets.add(int(parts[1][1:]))
                q_targets.add(int(parts[2][1:]))
            work_targets = {qi for qi in q_targets
                            if FIRST_WORK_Q <= qi <= LAST_WORK_Q}
            if not work_targets <= set(q_ops):
                raise RuntimeError(f'write target missing from operands at line {line_no}')

            for qi in set(q_ops):
                qr = qi - FIRST_WORK_Q
                q_work_reads += 1
                if op == 'HMR':
                    reason = 'measurement/reset operand'
                elif op in phase_ops:
                    reason = 'phase/rotation operand'
                elif qi in q_targets:
                    reason = 'computational target operand'
                else:
                    reason = 'computational control operand'
                last_read[qr] = line_no
                last_read_op[qr] = op
                last_read_reason[qr] = reason

            for qi in q_targets:
                if not FIRST_WORK_Q <= qi <= LAST_WORK_Q:
                    continue
                qr = qi - FIRST_WORK_Q
                version_writes += 1
                record_live_version(qr, birth[qr], last_read[qr],
                                    last_read_op[qr], last_read_reason[qr],
                                    versions_out)
                birth[qr] = line_no
                last_read[qr] = 0
                last_read_op[qr] = ''
                last_read_reason[qr] = ''

        if line_no != line_count:
            raise RuntimeError(f'KMX lines {line_no} != profile lines {line_count}')
        for qr in range(width):
            record_live_version(qr, birth[qr], last_read[qr],
                                last_read_op[qr], last_read_reason[qr],
                                versions_out)

if int(diff.min()) < -1:
    raise RuntimeError(f'negative liveness event underflow: {int(diff.min())}')
prefix = np.cumsum(diff, dtype=np.int32)
if int(prefix.min()) < 0 or int(prefix.max()) > width:
    raise RuntimeError(f'liveness count outside [0,{width}]')

section_summaries = {}
for section, data in profile['sections'].items():
    lo, hi = map(int, data['range'])
    counts = np.bincount(prefix[lo:hi + 1], minlength=width + 1)
    section_summaries[section] = {
        'range': [lo, hi],
        'lines': hi - lo + 1,
        'syntactically_live_nonzero_work_wire_histogram': {
            str(i): int(n) for i, n in enumerate(counts) if n},
        'max_syntactically_live_nonzero_work_wires': int(prefix[lo:hi + 1].max()),
        'work_occupancy_max': int(data['max_live_work_wires']),
        'peak_run_count': len(data['peak_runs']),
        'boundary_live_sets': {
            label.rsplit(':', 1)[1]: {
                'line_after': point,
                'work_wires': sorted(boundary_live[label]),
            }
            for point, labels in boundary_points.items() for label in labels
            if label.startswith(section + ':')
        },
    }

run_summaries = []
for run in runs:
    lo, hi = run['start'], run['end']
    counts = prefix[lo:hi + 1]
    occupied_lines = run['occupied_lines_by_q']
    live_lines = run['live_lines_by_q']
    if sum(occupied_lines.values()) != run['length'] * run['max_occupancy']:
        raise RuntimeError(f"{run['section']} run {run['peak_run']}: occupancy line mismatch")
    if sum(live_lines.values()) != int(counts.sum()):
        raise RuntimeError(f"{run['section']} run {run['peak_run']}: liveness line mismatch")
    if not set(live_lines) <= set(occupied_lines):
        raise RuntimeError(f"{run['section']} run {run['peak_run']}: live q not occupied")
    live_whole = sorted(q for q, n in live_lines.items() if n == run['length'])
    live_any = sorted(live_lines)
    run_summaries.append({
        'section': run['section'],
        'peak_run': run['peak_run'],
        'range': [lo, hi],
        'peak_lines': run['length'],
        'occupancy': run['max_occupancy'],
        'live_nonzero_work_wire_min': int(counts.min()),
        'live_nonzero_work_wire_max': int(counts.max()),
        'live_nonzero_work_wire_mean': float(counts.mean()),
        'live_wire_line_sum': int(counts.sum()),
        'live_at_every_peak_line': live_whole,
        'live_at_any_peak_line': live_any,
        'occupied_at_start': sorted(run['occupied_at_start']),
        'live_at_start': sorted(run['live_at_start']),
        'occupied_at_end': sorted(run['occupied_at_end']),
        'live_at_end_with_last_reader': {
            str(q): meta for q, meta in sorted(run['live_at_end'].items())
        },
        'occupied_but_not_live_at_end': sorted(
            set(run['occupied_at_end']) - set(run['live_at_end'])),
        'work_wire_live_lines': {str(q): int(n) for q, n in sorted(live_lines.items())},
    })

summary = {
    'created_utc': datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC'),
    'source_kmx_sha256': source_sha,
    'source_lines': line_count,
    'method': (
        'Exact syntactic current-value liveness for q840..q891: every target write '
        'starts a value version; all q operands before an optional condition marker '
        'read the current version, including phase operands, controls, targets, and '
        'HMR. The version is demanded after its write through its last later operand '
        'read, unioning conditional uses across all outcomes. Intersect demand with '
        'the existing exact opaque-product symbolic nonzero spans. This is exact for '
        'KMX operand/version liveness, but does not semantically minimize Boolean '
        'dependencies or prove an allocation rewrite.'),
    'section_summaries': section_summaries,
    'peak_run_count': len(run_summaries),
    'peak_run_summaries_file': str(OUT_RUNS),
    'value_version_interval_file': str(OUT_VERSIONS),
    'value_versions_closed_by_work_target_writes': version_writes,
    'nonzero_and_demanded_versions': live_nonzero_versions,
    'nonzero_and_demanded_intervals': live_nonzero_intervals,
    'peak_run_interval_overlaps': peak_overlap_count,
    'work_q_operand_occurrences': q_work_reads,
    'resources': {
        'wall_seconds': round(time.monotonic() - started, 3),
        'peak_rss_kib': int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),
        'cpu_user_seconds': round(resource.getrusage(resource.RUSAGE_SELF).ru_utime, 3),
        'cpu_system_seconds': round(resource.getrusage(resource.RUSAGE_SELF).ru_stime, 3),
    },
}
OUT_RUNS.write_text(json.dumps(run_summaries, indent=2) + '\n')
OUT_JSON.write_text(json.dumps(summary, indent=2) + '\n')
print(json.dumps(summary, indent=2))
print(f'wrote {OUT_JSON}, {OUT_RUNS}, and {OUT_VERSIONS}')
