import json, sys
import numpy as np
sys.path.insert(0, 'tools')
import kmsim, resynth_seg as rs
text = open('runs/t13/final/final_text.kmx').read()
ops, regs = kmsim.parse(text); xreg = next(iter(regs.values()))
P = json.load(open('runs/dec/plan2.json'))
sim = kmsim.Sim(ops, xreg); allq = kmsim.quantum_wires(ops)
sim.run(stop=P['e8']); S1 = {w: sim.get(w).copy() for w in allq if sim.get(w).any()}
sim.run(start=P['e8'], stop=P['e13']); S3 = {w: sim.get(w).copy() for w in allq if sim.get(w).any()}
need = (S1.get('q18', sim.zero) ^ S3.get('q18', sim.zero)) & sim.ones
sampler = kmsim.Sampler(sim, count=3000, seed=3)
wires = [w for w in sorted(S1, key=lambda q: int(q[1:])) if w not in ('q8', 'q13', 'q18')]
vecs = [sim.ones] + [S1[w] for w in wires]
combo = kmsim.solve_span([sampler.take(v) for v in vecs], sampler.take(need))
print('q18 net change over [e8, e13) affine in the other live wires (sample):', combo is not None)
if combo is not None:
    acc = sim.zero.copy()
    sel = [i for i in range(len(vecs)) if combo >> i & 1]
    for i in sel: acc = acc ^ vecs[i]
    print('exact on all inputs:', kmsim.first_set((acc ^ need) & sim.ones) is None, 'terms:', ['1' if i == 0 else wires[i - 1] for i in sel])
# with a4 allowed as a term
vecs2 = vecs + [S1['q8']]
combo = kmsim.solve_span([sampler.take(v) for v in vecs2], sampler.take(need))
if combo is not None:
    sel = [i for i in range(len(vecs2)) if combo >> i & 1]
    print('with a4 allowed: terms', ['1' if i == 0 else (wires[i - 1] if i <= len(wires) else 'a4(q8)') for i in sel])
