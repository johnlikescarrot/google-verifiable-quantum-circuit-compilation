"""Read existing guard flags and outputs on generated model fixtures.

The target KMB is read-only. This probe splits its ordinary KMX text at the
32 identified measurement points, reads the already-computed flags between
chunks, and then executes the full unmodified circuit.
"""
import collections, hashlib, json, os, random, sys, time
from collections import deque
from pathlib import Path

import numpy as np
import kickmix as km

sys.path.insert(0, os.environ['VQCC_VERIFIERS'])
import dqi.verify_submission_dqi as V

ROOT = Path(__file__).resolve().parent
OUT = Path('out')
OUT.mkdir(exist_ok=True)
BASE = Path('/vol/inputs/team/dqi_solc_jointall_v2_cd71c482.kmb')
KMX = Path('/tmp/dqi_cd71c482_guard_probe.kmx')
EXPECTED = 'cd71c4822aa090ad859a826acd0d289e699f631d4c55f6337036cccce90fa671'
t0 = time.time()
digest = hashlib.file_digest(BASE.open('rb'), 'sha256').hexdigest()
assert digest == EXPECTED, digest
c = km.Circuit.from_file(BASE)
c.to_file(KMX, format='kmx')
del c

all_guards = json.loads((ROOT/'guard_all_use_records.json').read_text())
guards = [r for r in all_guards if r['section'] in ('extract','convert','synthesis','unconvert','unsynthesis','unextract') and (r['complement_prefix'] or r['section'] in ('unconvert','unextract'))]
events = {r['uses']['stop']: r for r in guards}
assert len(events) == 167 and len(events) == len(guards)
boundaries = sorted(events)

# Capture exact operation context for the q887 pole flag. This complements the
# syntactic zero-ladder scanner, which does not recognize its encoding.
q887_ops = collections.Counter()
q887_section = 'outside'
q887_first = []
q887_last = deque(maxlen=80)
q887_hmr = []
with KMX.open() as src:
    for ln, line in enumerate(src, 1):
        if line.startswith('INFO_TAG '):
            tag = line.split('"')[1] if '"' in line else ''
            if len(q887_first) < 40:
                q887_first.append({'line': ln, 'tag': tag})
            if tag.startswith('@enter:'):
                q887_section = tag[7:]
            elif tag.startswith('@exit:'):
                q887_section = 'outside'
        elif 'q887' in line:
            op = line.split(maxsplit=1)[0]
            q887_ops[(q887_section, op)] += 1
            if op in ('CCX','CX','SWAP','HMR','R','X','CZ','CCZ'):
                entry = {'line': ln, 'section': q887_section, 'op': line.strip()}
                q887_last.append(entry)
                if op == 'HMR':
                    q887_hmr.append(entry)

# Replay generated future-pole fixtures plus the known failing future-pole word.
future_obj = json.loads(Path(sys.argv[1]).read_text())
words = [dict(w, source='future_pole') for w in future_obj['words']]
if len(sys.argv) > 2:
    known = json.loads(Path(sys.argv[2]).read_text())
    words.extend(dict(w, source='known_future_failure') for w in known['words'])
N = len(words)
rng = np.random.default_rng(0xCD71A11)
for w in words:
    w['weight'] = len(w['positions'])

work = Path('/tmp/dqi_cd71_guard_probe')
work.mkdir(exist_ok=True)
chunks = []
current = work/'chunk0.kmx'
dest = current.open('wb')
chunks.append(current)
with KMX.open('rb') as src:
    for line_no, data in enumerate(src, 1):
        if line_no in events:
            dest.close()
            current = work/f'chunk{len(chunks)}.kmx'
            dest = current.open('wb')
            chunks.append(current)
        dest.write(data)
dest.close()
assert len(chunks) == len(events) + 1

spec = V.ProblemSpecDQI.benchmark_instance(num_shots=N)
full = km.Circuit.from_file(KMX)
syndrome_qs, error_bits, ancillas = V.validate_registers(full, spec)
sim = km.Simulator(batch_size=N, debug_print=False, counting_operations=False, seed=777)
sim.use_same_registers_as(full)
del full

tables = V.FieldTables(km.GF2Field(12))
syndrome = np.zeros((N, 70), np.int64)
mask = rng.integers(0, 4096, size=(N,4095), dtype=np.int64)
phase = np.zeros(N, bool)
rows = np.arange(1,71,dtype=np.int64)[:,None]
for i,w in enumerate(words):
    pos = np.asarray(w['positions'], dtype=np.int64)
    vals = np.asarray(w['values'], dtype=np.int64)
    if len(pos):
        exps = (tables.log[vals][None,:] + rows*pos[None,:]) % tables.order
        syndrome[i] = np.bitwise_xor.reduce(tables.antilog[exps], axis=1)
        phase[i] = (sum(int(x).bit_count() for x in (vals & mask[i,pos])) & 1) == 1

sim.write_across_shots(km.array(syndrome_qs), V.to_bits(syndrome,12))
sim.write_across_shots(km.array(error_bits), V.to_bits(mask,12))
records = []
for j,path in enumerate(chunks):
    piece = km.Circuit.from_file(path)
    sim.do(piece)
    del piece
    if j < len(boundaries):
        line_no = boundaries[j]
        g = events[line_no]
        flag = sim.read_across_shots(km.array([km.q(g['flag_qubit'])]))[0]
        records.append({'guard_index': j, 'section': g['section'], 'start': g['start'],
                        'end': g['end'], 'measurement_line': line_no,
                        'flag_qubit': g['flag_qubit'], 'n': g['n'],
                        'ones': np.flatnonzero(flag).tolist()})

value_bad = (sim.read_across_shots(km.array(syndrome_qs)) ^ V.to_bits(syndrome,12)).any(axis=0)
value_bad |= sim.read_across_shots(ancillas).any(axis=0)
phase_bad = (sim.read_phase_flipped_across_shots() ^ phase) & ~value_bad
for i,w in enumerate(words):
    w['value_bad'] = bool(value_bad[i])
    w['phase_bad'] = bool(phase_bad[i])
    w['triggered_guards'] = [r['guard_index'] for r in records if i in r['ones']]

per_guard = []
for r in records:
    idxs = r['ones']
    by_source = collections.Counter(words[i]['source'] for i in idxs)
    by_node = collections.Counter(str(words[i].get('pole_node')) for i in idxs
                                  if words[i]['source'] == 'same_node_pole')
    failures = [i for i in idxs if words[i]['value_bad'] or words[i]['phase_bad']]
    per_guard.append({k:v for k,v in r.items() if k != 'ones'} | {
        'trigger_count': len(idxs), 'trigger_indices': idxs,
        'trigger_sources': dict(by_source), 'trigger_pole_nodes': dict(by_node),
        'trigger_failures': failures,
        'trigger_failure_count': len(failures)})

result = {
  'target_sha256': digest, 'shots': N, 'probe_seconds': time.time()-t0,
  'method': 'unmodified target KMB, exported to KMX; sampled flags immediately before their original HMRs; full simulator replay',
  'q887': {'counts_by_section_opcode': {f'{s}:{op}':n for (s,op),n in q887_ops.items()},
           'first_context': q887_first, 'last_context': list(q887_last), 'measurements': q887_hmr},
  'failure_totals': {'value': int(value_bad.sum()), 'phase': int(phase_bad.sum())},
  'source_totals': {s:{'count':sum(w['source']==s for w in words),
                       'value_bad':sum(w['source']==s and w['value_bad'] for w in words),
                       'phase_bad':sum(w['source']==s and w['phase_bad'] for w in words)}
                    for s in sorted({w['source'] for w in words})},
  'guards': per_guard,
  'words': [{'source':w['source'], 'weight':w['weight'],
             'pole_node':w.get('pole_node'), 'future_pole_i':w.get('future_pole_i'),
             'future_pole_j':w.get('future_pole_j'), 'shot':w.get('shot'),
             'value_bad':w['value_bad'], 'phase_bad':w['phase_bad'],
             'triggered_guards':w['triggered_guards']} for w in words]
}
Path('out/future_guard_probe.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('words','q887')}, indent=2), flush=True)
KMX.unlink()
for p in chunks:
    p.unlink()
work.rmdir()
