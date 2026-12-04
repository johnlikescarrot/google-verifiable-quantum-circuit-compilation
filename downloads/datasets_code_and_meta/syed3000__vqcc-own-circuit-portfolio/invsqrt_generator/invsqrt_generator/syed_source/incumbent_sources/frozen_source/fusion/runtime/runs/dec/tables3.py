# F8 (the function of the removed q8 segment) computed just before the R un-frame: table at op POS over the live wires.
import json, sys
import numpy as np
sys.path.insert(0, 'tools')
import kmsim, resynth_seg as rs
text = open('runs/t13/final/final_text.kmx').read()
ops, regs = kmsim.parse(text); xreg = next(iter(regs.values()))
P = json.load(open('runs/dec/plan2.json'))
POS = next(i for i in range(P['e13'], P['hi']) if ops[i][0] == 'CX' and list(ops[i][1]) == ['q18', 'q28'])   # first op after the three swaps
assert ops[POS - 1][0] == 'SWAP'
cls = rs.address_classes()
sim = kmsim.Sim(ops, xreg); allq = kmsim.quantum_wires(ops)
sim.run(stop=P['s8']); q8a = sim.get('q8').copy()
sim.run(start=P['s8'], stop=P['e8']); F8 = (sim.get('q8') ^ q8a) & sim.ones
sim.run(start=P['e8'], stop=POS)
S = {w: sim.get(w).copy() for w in allq if sim.get(w).any()}
holder = [w for w in allq if np.array_equal(S.get(w, sim.zero) & sim.ones, F8)]
print('POS op', POS, 'line', ops[POS][4], 'holder of F8 there:', holder, 'clean wires:', [w for w in allq if w not in S])
first = np.full(128, -1, dtype=np.int64); np.maximum.at(first, cls, np.arange(sim.n)); reps = first[first >= 0]
def bits(v): return np.unpackbits(v.view(np.uint8), bitorder='little')[:sim.n]
def classconst(v):
    b = bits(v); lo = np.full(128, 2); hi_ = np.full(128, -1)
    np.minimum.at(lo, cls, b); np.maximum.at(hi_, cls, b)
    return bool(np.all((lo == hi_) | (hi_ < 0)))
inputs = [w for w in sorted(S, key=lambda q: int(q[1:])) if w not in holder and classconst(S[w])]
rows = [[int(bits(S[w])[r]) for w in inputs] + [int(bits(F8)[r])] for r in reps]
json.dump(dict(inputs=inputs, outputs=['F8'], rows=rows), open('runs/dec/tt_F8_before_unframe.json', 'w'))
P['pos'] = POS; P['pos_line'] = ops[POS][4]; P['holder_pos'] = holder; P['free_pos'] = [w for w in allq if w not in S]
json.dump(P, open('runs/dec/plan3.json', 'w'))
print(len(inputs), 'inputs')
