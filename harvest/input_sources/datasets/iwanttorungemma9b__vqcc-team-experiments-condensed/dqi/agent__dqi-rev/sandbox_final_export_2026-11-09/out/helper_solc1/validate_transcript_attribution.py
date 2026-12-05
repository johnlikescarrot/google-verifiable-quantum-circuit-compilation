#!/usr/bin/env python3
"""Independent replay checks for transcript_attribution_cd71.json."""
import collections
import hashlib
import json
import lzma
from pathlib import Path

ROOT = Path('/home/user/work')
BASE = ROOT / 'bundle/solc_helper1/out/work/reverse_arch'
OUT = ROOT / 'out/helper_solc1'
data = json.loads((OUT / 'transcript_attribution_cd71.json').read_text())
manifest = json.loads((BASE / 'sections/MANIFEST.json').read_text())
sec = next(s for s in manifest['sections'] if s['name'] == 'unextract')
stream_path = BASE / 'sections/unextract.kmx.xz'

assert data['candidate_sha256'] == manifest['candidate_sha256']
assert hashlib.sha256(stream_path.read_bytes()).hexdigest() == data['section_integrity']['compressed_sha256']

needed_local = set()
for node in data['nodes']:
    word = node['reverse_1_over_Df_hmr_word']
    needed_local.update(word['section_local_lines_half_open'][0] + i for i in range(12))
    for group_key in ('inverse_norm_deferred_measurement_phase_consumers', 'gauge_hmr_transcript_phase_consumers'):
        needed_local.update(e['section_local_line'] for e in node[group_key]['events'])

line_map = {}
byte_map = {}
sha = hashlib.sha256()
uncompressed_offset = 0
with lzma.open(stream_path, 'rb') as f:
    i = 0
    for raw in f:
        i += 1
        sha.update(raw)
        if i in needed_local:
            line_map[i] = raw.decode().rstrip('\r\n')
            byte_map[i] = sec['offset'] + uncompressed_offset
        uncompressed_offset += len(raw)
assert i == sec['end'] - sec['start']
assert sha.hexdigest() == sec['uncompressed_sha256']
assert set(line_map) == needed_local

all_norm_lines = []
all_gauge_lines = []
for node in data['nodes']:
    g = node['node_group']
    w = node['reverse_1_over_Df_hmr_word']
    assert w['q'] == list(range(48 * g + 12, 48 * g + 24))
    assert w['b_in_stream_order'] == list(reversed(node['forward_inverse_norm_hmr']['b']))
    start = w['section_local_lines_half_open'][0]
    assert w['section_local_lines_half_open'][1] - start == 12
    for i, expected in enumerate(w['raw_ops']):
        assert line_map[start + i] == expected
        assert expected == f"HMR q{w['q'][i]} b{w['b_in_stream_order'][i]}"
    assert byte_map[start] == w['byte_offsets_half_open'][0]
    last = start + 11
    assert byte_map[last] + len((line_map[last] + '\n').encode()) == w['byte_offsets_half_open'][1]

    phase = node['inverse_norm_deferred_measurement_phase_consumers']
    assert phase['count'] == 456
    assert collections.Counter(e['op'] for e in phase['events']) == {'Z': 93, 'CZ': 363}
    for e in phase['events']:
        assert line_map[e['section_local_line']] == e['raw_stream_op']
        assert e['line'] == sec['start'] + e['section_local_line'] - 1
        assert e['byte_offset'] == byte_map[e['section_local_line']]
        assert e['condition_bit'] in e['direct_bit_operands']
        assert e['op'] in ('Z', 'CZ')
        assert e['scope_depth'] == 0
        all_norm_lines.append(e['line'])

    gauge = node['gauge_hmr_transcript_phase_consumers']
    assert gauge['count'] == 24
    for e in gauge['events']:
        assert line_map[e['section_local_line']] == e['raw_stream_op']
        assert e['line'] == sec['start'] + e['section_local_line'] - 1
        assert e['byte_offset'] == byte_map[e['section_local_line']]
        assert e['condition_bit'] in e['direct_bit_operands']
        assert e['op'] == 'Z' and e['scope_depth'] == 0
        all_gauge_lines.append(e['line'])

assert len(all_norm_lines) == len(set(all_norm_lines)) == 6384
assert len(all_gauge_lines) == len(set(all_gauge_lines)) == 336
assert not set(all_norm_lines).intersection(all_gauge_lines)
assert data['component_accounting']['unresolved_current_net_other_excess'] == 12724
assert data['component_accounting']['named_deferred_transcript_direct_phase_gates_T'] == 0

result = {
    'result': 'PASS',
    'candidate_sha256': data['candidate_sha256'],
    'reverse_inverse_norm_words': len(data['nodes']),
    'exact_norm_phase_contacts': len(all_norm_lines),
    'exact_gauge_phase_contacts': len(all_gauge_lines),
    'unresolved_current_other_net_T': data['component_accounting']['unresolved_current_net_other_excess'],
    'old_other_net_T_reference': data['component_accounting']['old_stream_net_other_excess'],
    'stream_sha256_replay': 'PASS',
}
(OUT / 'transcript_attribution_validation.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
