# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Stack several stage-(a)-valid window rewrites (disjoint kmx line ranges) into row25 and prove the stacked circuit
exactly against the qualified incumbent (coupled XMSim: k-th new HMR of each window = k-th old HMR).
usage: stack.py circuit.kmx tasks.json valid1.json [valid2.json ...] --out DIR --name NAME"""
import argparse, hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kickmix as km  # noqa: E402
from kmscan import parse_kmx  # noqa: E402
import wcheck  # noqa: E402
from splice import exact_equivalent_coupled  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument('circuit'); ap.add_argument('tasks'); ap.add_argument('valid', nargs='+')
ap.add_argument('--out', required=True); ap.add_argument('--name', required=True)
a = ap.parse_args()
T = {t['id']: t for t in json.load(open(a.tasks))['tasks']}
ops = parse_kmx(a.circuit)
edits = []
for vf in a.valid:
    v = json.load(open(vf)); t = T[v['task']]
    r = wcheck.Task(t).check(v['window']); assert r['status'] == 'valid', (vf, r)
    s, e = t['line_first'] - 1, t['line_last'] - 1
    assert '\n'.join(o.line for o in ops[s:e + 1]) == t['window'].rstrip('\n')
    edits.append((s, e, wcheck.parse_ops(v['window']), v['task'], r['saving_expected_toffoli']))
edits.sort()
for (s1, e1, *_), (s2, e2, *_) in zip(edits, edits[1:]):
    assert e1 < s2, 'overlapping windows'
new, couple, pos = [], [], 0
for s, e, nw, tid, sav in edits:
    new += ops[pos:s]
    oh = [o for o in ops[s:e + 1] if o.name == 'HMR']; nh = [o for o in nw if o.name == 'HMR']
    assert len(oh) == len(nh); couple += list(zip(oh, nh))
    new += nw; pos = e + 1
new += ops[pos:]
os.makedirs(a.out, exist_ok=True)
kmx = f'{a.out}/{a.name}.kmx'
open(kmx, 'w').write(''.join(o.line + '\n' for o in new))
c = km.Circuit.from_file(kmx); kmb = f'{a.out}/{a.name}.kmb'; c.to_file(kmb, format='kmb')
nb = 1 + max([b for op in ops + new for b in op.bs] + [op.cond for op in ops + new if op.cond is not None])
ok, rep = exact_equivalent_coupled(ops, new, couple, nb)
rep.update(windows=[x[3] for x in edits], saving_expected_toffoli=sum(x[4] for x in edits),
           expected_toffoli=1465.25 - sum(x[4] for x in edits), kmb_sha256=hashlib.sha256(open(kmb, 'rb').read()).hexdigest(),
           num_qubits=int(c.num_qubits), static_toffoli_like=int(c.operation_statistics().num_toffoli_like), exact_equivalent=ok)
json.dump(rep, open(f'{a.out}/{a.name}.exact_proof.json', 'w'), indent=1); print(json.dumps(rep))
sys.exit(0 if ok else 1)
