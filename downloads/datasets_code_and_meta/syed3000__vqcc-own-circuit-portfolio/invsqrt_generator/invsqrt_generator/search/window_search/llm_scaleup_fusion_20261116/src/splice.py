# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Stage (b), part 1: splice a stage-(a)-valid window into the full Q43 circuit and prove the whole
circuit exactly equivalent to the qualified incumbent with our XMSim (all 3,133,452 x, all HMR
outcomes; the k-th HMR of the new window is the same outcome variable as the k-th HMR of the old one):
final qubits, sign polynomial and the ordered Z_POW (angle, control) list must be identical (bits are
reported; dead bits may differ). Identical phase function + identical final state means the
incumbent's full-domain phase proof (prove64, worst error 0.9912046) carries over unchanged; prove64
itself is re-run on the VM workspace as an independent check. Writes kmx, kmb, diff, proof JSON.

usage: splice.py circuit.kmx tasks.json TASK_ID proposal.txt OUT_DIR [--name NAME]"""
import argparse
import difflib
import hashlib
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kickmix as km  # noqa: E402
from kmscan import parse_kmx, parse_line, TOFFOLI_LIKE  # noqa: E402
from xmsim import XMSim, polys_equal  # noqa: E402
import wcheck  # noqa: E402

NQ, WIDTH, MAXX = 43, 22, 3133452


def exact_equivalent_coupled(ops_a, ops_b, couple, nb):
    xs = np.arange(1, MAXX + 1, dtype=np.uint64)
    mid, ctr = {}, [0]
    for oa, ob in couple:
        mid[id(oa)] = mid[id(ob)] = ctr[0]
        ctr[0] += 1
    sims = []
    for ops in (ops_a, ops_b):
        s = XMSim(len(xs), NQ, nb, max_terms=4096)
        s.track_phase = True
        s.mid, s.mid_counter = mid, ctr
        s.write_int_register(list(range(WIDTH)), xs)
        for op in ops:
            s.step(op)
        sims.append(s)
    a, b = sims
    v = a.valid
    rep = dict(inputs=int(len(xs)), measurement_vars=[a.nm, b.nm])
    rep['qubits_equal'] = all(polys_equal(a.q[i], b.q[i], v) for i in range(NQ))
    rep['bits_equal_all'] = all(polys_equal(a.b[i], b.b[i], v) for i in range(nb))
    rep['sign_equal'] = polys_equal(a.sign, b.sign, v)
    rep['zpow_equal'] = len(a.zpow) == len(b.zpow) and all(
        ea == eb and polys_equal(pa, pb, v) for (ea, pa), (eb, pb) in zip(a.zpow, b.zpow))
    rep['scratch_zero_b'] = all(not b.norm(b.q[i]) for i in range(WIDTH, NQ))
    rep['x_restored_b'] = rep['qubits_equal']
    ok = rep['qubits_equal'] and rep['sign_equal'] and rep['zpow_equal']
    return ok, rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('circuit'); ap.add_argument('tasks'); ap.add_argument('task_id'); ap.add_argument('proposal')
    ap.add_argument('out'); ap.add_argument('--name', default='')
    ap.add_argument('--selftest', action='store_true', help='skip the stage-(a) VALID assertion (pipeline test only)')
    a = ap.parse_args()
    t0 = time.time()
    D = json.load(open(a.tasks))
    task = {t['id']: t for t in D['tasks']}[a.task_id]
    text = open(a.proposal).read()
    res_a = wcheck.Task(task).check(text)
    assert res_a['status'] == 'valid' or a.selftest, res_a
    res_a.setdefault('saving_expected_toffoli', 0.0)
    ops = parse_kmx(a.circuit)
    s, e = task['line_first'] - 1, task['line_last'] - 1
    assert '\n'.join(o.line for o in ops[s:e + 1]) == task['window'].rstrip('\n'), 'window text mismatch'
    new_w = wcheck.parse_ops(text)
    old_h = [o for o in ops[s:e + 1] if o.name == 'HMR']
    new_h = [o for o in new_w if o.name == 'HMR']
    assert len(old_h) == len(new_h)
    patched = ops[:s] + new_w + ops[e + 1:]
    name = a.name or ('q43_%s' % a.task_id)
    os.makedirs(a.out, exist_ok=True)
    kmx = f'{a.out}/{name}.kmx'
    with open(kmx, 'w') as f:
        for o in patched:
            f.write(o.line + '\n')
    c = km.Circuit.from_file(kmx)
    kmb = f'{a.out}/{name}.kmb'
    c.to_file(kmb, format='kmb')
    sha = hashlib.sha256(open(kmb, 'rb').read()).hexdigest()
    open(f'{a.out}/{name}.diff', 'w').writelines(difflib.unified_diff(
        [o.line + '\n' for o in ops], [o.line + '\n' for o in patched], fromfile='row25.kmx', tofile=name + '.kmx', n=2))
    nb = 1 + max([b for op in patched + ops for b in op.bs] +
                 [op.cond for op in patched + ops if op.cond is not None])
    ok, rep = exact_equivalent_coupled(ops, patched, list(zip(old_h, new_h)), nb)
    st0 = km.Circuit.from_file(a.circuit).operation_statistics()
    st1 = c.operation_statistics()
    rep.update(task=a.task_id, stage_a=res_a, patched_kmb_sha256=sha, num_qubits=int(c.num_qubits), num_ops=len(c),
               static_toffoli_like_original=int(st0.num_toffoli_like), static_toffoli_like_patched=int(st1.num_toffoli_like),
               expected_toffoli_original='5861/4 = 1465.25 (qualified proof)',
               expected_toffoli_patched_from_stage_a=1465.25 - res_a['saving_expected_toffoli'],
               exact_equivalent=ok, seconds=round(time.time() - t0, 1))
    json.dump(rep, open(f'{a.out}/{name}.exact_proof.json', 'w'), indent=1)
    print(json.dumps(rep, indent=1))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
