#!/usr/bin/env python3
"""Build a line/byte-addressable CD71 HMR and deferred-phase attribution.

This tool never opens the full KMB. It consumes Sol-C's refreshed section
stream, line manifests, and exact syntactic influence traces.
"""
from __future__ import annotations

import collections
import hashlib
import json
import lzma
from pathlib import Path

ROOT = Path('/home/user/work')
BASE = ROOT / 'bundle/solc_helper1/out/work/reverse_arch'
OUT = ROOT / 'out/helper_solc1'
OUT.mkdir(parents=True, exist_ok=True)


def load_json(name):
    return json.loads((BASE / name).read_text())


manifest = load_json('sections/MANIFEST.json')
section = next(x for x in manifest['sections'] if x['name'] == 'unextract')
path = BASE / 'sections/unextract.kmx.xz'
norm_groups = [x for x in load_json('norm_groups.json')
               if x['kind'] == 'inverse_norm_deferred']
gauge_groups = load_json('gauge_groups.json')
norm_rows = [json.loads(s) for s in (BASE / 'norm_trace.jsonl').read_text().splitlines()]
gauge_rows = [json.loads(s) for s in (BASE / 'gauge_trace.jsonl').read_text().splitlines()]

# Trace line coordinates are full-circuit, 1-based. Keep the exact raw KMX line
# and original byte offset for every contact we classify.
contact_lines = set()
for row in norm_rows + gauge_rows:
    if row['section'] == 'unextract':
        contact_lines.add(row['line'])

hmr_ops = []
contact_ops = {}
t_counts = collections.Counter()
toffoli_lines = 0
compressed_hash = hashlib.sha256(path.read_bytes()).hexdigest()
decompressed_hash = hashlib.sha256()
uncompressed_bytes = 0
condition_stack = []

with lzma.open(path, 'rb') as f:
    local_line = 0
    while True:
        raw = f.readline()
        if not raw:
            break
        local_line += 1
        offset = uncompressed_bytes
        uncompressed_bytes += len(raw)
        decompressed_hash.update(raw)
        text = raw.decode('utf-8').rstrip('\r\n')
        full_line = section['start'] + local_line - 1
        fields = text.split()
        if not fields:
            continue
        op = fields[0]
        if op == 'PUSH_CONDITION':
            condition_stack.append(fields[1:] or ['<implicit>'])
        if op in ('CCX', 'CCZ', 'CSWAP'):
            t_counts[op] += 1
            toffoli_lines += 1
        if op == 'HMR':
            q = [int(x[1:]) for x in fields[1:] if x.startswith('q')]
            b = [int(x[1:]) for x in fields[1:] if x.startswith('b')]
            hmr_ops.append({
                'section_local_line': local_line,
                'full_line': full_line,
                'byte_offset': section['offset'] + offset,
                'q': q,
                'b': b,
                'raw': text,
            })
        if full_line in contact_lines:
            contact_ops[full_line] = {
                'section_local_line': local_line,
                'full_line': full_line,
                'byte_offset': section['offset'] + offset,
                'op': op,
                'raw': text,
            }
        if op == 'POP_CONDITION' and condition_stack:
            condition_stack.pop()

assert local_line == section['end'] - section['start']
assert uncompressed_bytes == section['end_offset'] - section['offset']
assert decompressed_hash.hexdigest() == section['uncompressed_sha256']
assert compressed_hash == section['compressed_sha256']
assert not condition_stack
assert sum(t_counts.values()) == section['ops']['CCX'] + section['ops']['CCZ'] + section['ops']['CSWAP']

hmr_by_full = {x['full_line']: x for x in hmr_ops}
hmr_starts = {x['full_line']: i for i, x in enumerate(hmr_ops)}

def full_to_local(full):
    return full - section['start'] + 1

def enrich_contact(row):
    op = contact_ops[row['line']]
    assert op['op'] == row['op'], (row, op)
    # Explicit 'if bN' lines have a condition bit in the KMX itself. Some
    # callers use a BIT_INVERT-created mask, in which case the trace records
    # the already-resolved bit lineage and mask id.
    direct_bits = [int(x[1:]) for x in op['raw'].split() if x.startswith('b')]
    assert row['condition_bit'] in direct_bits, (row, op)
    assert 'if' in op['raw'].split(), (row, op)
    return {
        **row,
        'section_local_line': op['section_local_line'],
        'byte_offset': op['byte_offset'],
        'raw_stream_op': op['raw'],
        'direct_bit_operands': direct_bits,
    }

nodes = []
for group in sorted(norm_groups, key=lambda x: x['group']):
    g = group['group']
    expected_b = list(reversed(group['b']))
    expected_q = list(range(48 * g + 12, 48 * g + 24))
    candidates = []
    for idx, h in enumerate(hmr_ops):
        if h['q'] != [expected_q[0]] or h['b'] != [expected_b[0]]:
            continue
        seq = hmr_ops[idx:idx + 12]
        if len(seq) == 12 and all(
                seq[j]['section_local_line'] == h['section_local_line'] + j
                and seq[j]['q'] == [expected_q[j]]
                and seq[j]['b'] == [expected_b[j]]
                for j in range(12)):
            candidates.append(seq)
    assert len(candidates) == 1, (g, len(candidates))
    word = candidates[0]

    # The mask ids assigned to this measurement word are a disjoint 12-ID
    # range in the trace. Every reverse contact must join exactly one node.
    mask_ids = set(range(group['mask_first'], group['mask_first'] + 12))
    phase_rows = [r for r in norm_rows
                  if r['section'] == 'unextract' and mask_ids.intersection(r['mask_ids'])]
    assert len(phase_rows) == 456, (g, len(phase_rows))
    phase_ops = [enrich_contact(r) for r in phase_rows]
    phase_ops.sort(key=lambda r: r['line'])
    assert collections.Counter(r['op'] for r in phase_ops) == {'Z': 93, 'CZ': 363}
    assert len({r['T_prefix'] for r in phase_ops}) == 1
    assert all(r['scope_depth'] == 0 for r in phase_ops)

    gauge = next(x for x in gauge_groups if x['group'] == g)
    gauge_b = set(gauge['b'])
    gauge_phase = [r for r in gauge_rows
                   if r['section'] == 'unextract' and r['condition_bit'] in gauge_b]
    assert len(gauge_phase) == 24, (g, len(gauge_phase))
    gauge_phase_ops = [enrich_contact(r) for r in gauge_phase]
    gauge_phase_ops.sort(key=lambda r: r['line'])
    assert all(r['op'] == 'Z' and r['scope_depth'] == 0 for r in gauge_phase_ops)

    nodes.append({
        'node_group': g,
        'evidence_label': 'stream-exact word; inverse-norm / 1/Df meaning is source-inferred',
        'forward_inverse_norm_hmr': {
            'section': group['section'],
            'full_lines_half_open': [group['start'], group['end']],
            'q': group['q'],
            'b': group['b'],
            'mask_id_range_half_open': [group['mask_first'], group['mask_first'] + 12],
        },
        'reverse_1_over_Df_hmr_word': {
            'full_lines_half_open': [word[0]['full_line'], word[-1]['full_line'] + 1],
            'section_local_lines_half_open': [word[0]['section_local_line'], word[-1]['section_local_line'] + 1],
            'byte_offsets_half_open': [word[0]['byte_offset'], word[-1]['byte_offset'] + len(word[-1]['raw']) + 1],
            'q': expected_q,
            'b_in_stream_order': expected_b,
            'raw_ops': [x['raw'] for x in word],
            'static_T': 0,
            'source_inference': 'normal_form computes inverse_initialized(D), then HMRs that 12-bit word; the stream match is the q=48*g+12 word and its 12 exact outcome bits',
        },
        'inverse_norm_deferred_measurement_phase_consumers': {
            'count': len(phase_ops),
            'op_counts': dict(collections.Counter(r['op'] for r in phase_ops)),
            'T_prefix_values': sorted({r['T_prefix'] for r in phase_ops}),
            'scope_depths': sorted({r['scope_depth'] for r in phase_ops}),
            'full_line_span': [phase_ops[0]['line'], phase_ops[-1]['line'] + 1],
            'events': phase_ops,
            'direct_phase_contacts_static_T': 0,
        },
        'gauge_hmr_transcript_phase_consumers': {
            'forward_gauge_hmr_full_lines_half_open': [gauge['start'], gauge['end']],
            'q': gauge['q'],
            'b': gauge['b'],
            'count': len(gauge_phase_ops),
            'op_counts': dict(collections.Counter(r['op'] for r in gauge_phase_ops)),
            'full_line_span': [gauge_phase_ops[0]['line'], gauge_phase_ops[-1]['line'] + 1],
            'events': gauge_phase_ops,
            'direct_phase_contacts_static_T': 0,
        },
    })

# Disjointness and full transcript coverage checks.
norm_unextract = [r for r in norm_rows if r['section'] == 'unextract']
assert len(norm_unextract) == 6384
assert sum(n['inverse_norm_deferred_measurement_phase_consumers']['count'] for n in nodes) == len(norm_unextract)
assert len({r['line'] for n in nodes for r in n['inverse_norm_deferred_measurement_phase_consumers']['events']}) == len(norm_unextract)
assert sum(n['gauge_hmr_transcript_phase_consumers']['count'] for n in nodes) == 336
assert len({r['line'] for n in nodes for r in n['gauge_hmr_transcript_phase_consumers']['events']}) == 336

# This component accounting is exact in aggregate. The 12,828T old-stream
# delta is not a set of identifiable current stream gates; the matching
# CD71 delta is 12,724T. We retain that entire bucket unresolved rather than
# assign by line proximity or claim phase-only behavior.
extract_total = 58742
unextract_total = section['T']
known = {'chain_joint': 36155, 'main_chain_step84': 2772,
         'n_only_99': 29106, 'main_scalar42': 1344}
rev_other = unextract_total - sum(known.values())
fwd_other = extract_total - known['chain_joint'] - known['main_chain_step84'] - 5544
net_other = rev_other - fwd_other
assert (rev_other, fwd_other, net_other) == (26995, 14271, 12724)
assert sum(known.values()) + rev_other == unextract_total
assert known['chain_joint'] + known['main_chain_step84'] + 5544 + fwd_other == extract_total

summary = {
    'candidate_sha256': manifest['candidate_sha256'],
    'evidence_level': 'exact stream/transcript join; no official verifier regrade',
    'coordinate_convention': manifest['line_coordinates'],
    'section_integrity': {
        'compressed_sha256': compressed_hash,
        'uncompressed_sha256': decompressed_hash.hexdigest(),
        'uncompressed_bytes': uncompressed_bytes,
        'section_lines': local_line,
        'static_T': unextract_total,
        'T_op_counts': dict(t_counts),
    },
    'component_accounting': {
        'forward_extract_static_T': extract_total,
        'reverse_unextract_static_T': unextract_total,
        'known_matching_components': known,
        'forward_other': fwd_other,
        'reverse_other': rev_other,
        'current_net_other_excess': net_other,
        'old_stream_net_other_excess': 12828,
        'unresolved_current_net_other_excess': net_other,
        'named_deferred_transcript_direct_phase_gates_T': 0,
        'unresolved_reason': 'The delivered line streams and per-gate transcript have no surviving T-level classifier for the residual `other` category, and a cross-stream cost delta is an aggregate, not a one-to-one set of gates. Keep all 12,724 current net T unresolved; do not infer phase-only status from absent CCX controls.',
        'scope_note': 'Aggregate current reconstruction from the exact CD71 manifest and named component totals; historical 12,828T is retained only as old-stream reference.',
    },
    'transcript_checks': {
        'inverse_norm_nodes': len(nodes),
        'inverse_norm_reverse_phase_contacts': 6384,
        'inverse_norm_contact_ops': {'Z': 1302, 'CZ': 5082},
        'gauge_nodes': len(nodes),
        'gauge_reverse_phase_contacts': 336,
        'gauge_contact_ops': {'Z': 336},
        'unsupported_or_value_influences': 0,
        'semantic_boundary': 'Syntactic trace proves the selected classical outcomes feed only the listed Z/CZ phase contacts in the traced stream. It does not prove the derived q word is semantically 1/Df by itself; that name comes from the source normal_form pattern. The boundary_analysis.json 512-lane field match is sampled and is not used as proof.',
        'provenance_parser_fixture': load_json('provenance_controls/certificate.json'),
        'source_inference_reference': {
            'lineage': 'archived lean-v3; not the public-best builder',
            'file': 'bundle/dqi_lean_v3/lean_v3_source/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source/playbook/kit/decoder/final_decoder/decode.py',
            'sha256': hashlib.sha256((ROOT / 'bundle/dqi_lean_v3/lean_v3_source/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source/playbook/kit/decoder/final_decoder/decode.py').read_bytes()).hexdigest(),
            'function': 'normal_form: inverse_initialized(D), then HMR of di; this is only a semantic label source, not proof that the patched CD71 stream uses identical arithmetic.',
        },
    },
    'nodes': nodes,
}
(OUT / 'transcript_attribution_cd71.json').write_text(json.dumps(summary, separators=(',', ':')) + '\n')

tsv_lines = [
    'group\textract_norm_hmr\treverse_inverse_norm_hmr_full_half_open\tq_word\tb_word\tphase_contacts_full_half_open\tZ\tCZ\tT_prefix\tgauge_contacts_full_half_open'
]
for node in nodes:
    phase = node['inverse_norm_deferred_measurement_phase_consumers']
    gauge_phase = node['gauge_hmr_transcript_phase_consumers']
    hmr = node['reverse_1_over_Df_hmr_word']
    tsv_lines.append('\t'.join([
        str(node['node_group']),
        str(node['forward_inverse_norm_hmr']['full_lines_half_open'][0]),
        f"{hmr['full_lines_half_open'][0]}:{hmr['full_lines_half_open'][1]}",
        ','.join(map(str, hmr['q'])),
        ','.join(map(str, hmr['b_in_stream_order'])),
        f"{phase['full_line_span'][0]}:{phase['full_line_span'][1]}",
        str(phase['op_counts']['Z']),
        str(phase['op_counts']['CZ']),
        str(phase['T_prefix_values'][0]),
        f"{gauge_phase['full_line_span'][0]}:{gauge_phase['full_line_span'][1]}",
    ]))
(OUT / 'node_summary.tsv').write_text('\n'.join(tsv_lines) + '\n')

readme = '''# Sol-C helper 1: CD71 measurement transcript attribution

`transcript_attribution_cd71.json` is generated by `build_transcript_attribution.py` from the refreshed CD71 unextract KMX stream, its manifest, and the supplied exact `norm_trace` / `gauge_trace` joins. `node_summary.tsv` gives the 14 line ranges at a glance. It never opens the full KMB.

## Results

- For each of 14 nodes (groups 3–16), the reverse stream contains a contiguous 12-line HMR word at `q = 48*g+12 .. 48*g+23`. Its output bits are exactly the reversed 12-bit `inverse_norm_deferred` outcome IDs from the corresponding extract group. The q-word positions are full-circuit, 1-based, half-open in JSON.
- Each node's 12 mask IDs have 456 unextract phase consumers: 93 Z and 363 CZ. Across nodes, all 6,384 contacts are joined, with no duplicate line; the contact stream op, full line, byte offset, condition bit, operand list, mask IDs, and T-prefix are preserved. The outcomes have zero traced value/unsupported influences.
- Each of the 14 24-bit gauge transcripts has 24 unextract Z contacts (336 total), also preserved as exact line-addressable records.
- The direct transcript contacts themselves cost 0 static T (only Z/CZ). This does not imply the surrounding arithmetic that produces/restores their masks can be removed.
- CD71's aggregate `other` difference is 12,724T (reverse 26,995 minus forward 14,271), versus the historical 12,828T. All 12,724 remains explicitly unresolved at the T-component level: the provided source-side decomposition is aggregate-only and does not retain a gate-to-component classifier for `other`. No gates are assigned to a transcript merely because they lack a CCX control. Thus this is a partial attribution, not a full accepted cost partition.

## Evidence boundary

The HMR/mask mapping, phase op, line, byte-offset, condition, and gate counts are exact for `cd71c482`. Calling the 12-bit word `1/Df` is source-inferred from the released `normal_form` implementation (`inverse_initialized(D)` followed by `HMR(di,m)`); it is not a standalone algebra proof for the patched circuit. `boundary_analysis.json` contains a 512-lane diagnostic and is not used as an all-input proof. Sol-C owns the separate arithmetic relation and cross-section co-liveness proofs.

The remaining blocker for DONE is the exact per-gate classifier/source mapping for the residual `other` Toffolis, so every one of the 12,724 current net excess T can be put into value restoration, inverse/zero-chart handling, or an identified transcript without guessing.
'''
(OUT / 'README.md').write_text(readme)
print(json.dumps({
    'result': 'PARTIAL',
    'out': str(OUT / 'transcript_attribution_cd71.json'),
    'nodes': len(nodes),
    'inverse_norm_phase_contacts': 6384,
    'gauge_phase_contacts': 336,
    'current_other_net_T_unresolved': net_other,
    'stream_hash_validated': True,
}, indent=2))
