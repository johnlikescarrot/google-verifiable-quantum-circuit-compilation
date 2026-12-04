# Both a0 and a4 computed just before "CX q13 q11" (op POS0), after the q10/q28 erasures: tables over the wires live there.
import json, sys
import numpy as np
sys.path.insert(0, 'tools')
import kmsim, resynth_seg as rs
text = open('runs/t13/final/final_text.kmx').read()
ops, regs = kmsim.parse(text); xreg = next(iter(regs.values()))
P = json.load(open('runs/dec/plan3.json'))
POS0 = next(i for i in range(P['e13'], P['hi']) if ops[i][0] == 'CX' and list(ops[i][1]) == ['q13', 'q11'])
cls = rs.address_classes()
sim = kmsim.Sim(ops, xreg); allq = kmsim.quantum_wires(ops)
sim.run(stop=P['s8']); q8a = sim.get('q8').copy()
sim.run(start=P['s8'], stop=P['e8']); F8 = (sim.get('q8') ^ q8a) & sim.ones
sim.run(start=P['e8'], stop=P['s13']); q13a = sim.get('q13').copy()
sim.run(start=P['s13'], stop=P['e13']); d13 = (sim.get('q13') ^ q13a) & sim.ones; q13final = sim.get('q13').copy()
sim.run(start=P['e13'], stop=POS0)
S = {w: sim.get(w).copy() for w in allq if sim.get(w).any()}
assert np.array_equal(S['q13'], q13final)
free = [w for w in allq if w not in S]
print('POS0 op', POS0, 'line', ops[POS0][4], 'clean wires:', free, ' q8 holds F8:', bool(np.array_equal(S.get('q8', sim.zero) & sim.ones, F8)))
first = np.full(128, -1, dtype=np.int64); np.maximum.at(first, cls, np.arange(sim.n)); reps = first[first >= 0]
def bits(v): return np.unpackbits(v.view(np.uint8), bitorder='little')[:sim.n]
def classconst(v):
    b = bits(v); lo = np.full(128, 2); hi_ = np.full(128, -1)
    np.minimum.at(lo, cls, b); np.maximum.at(hi_, cls, b)
    return bool(np.all((lo == hi_) | (hi_ < 0)))
base = [w for w in sorted(S, key=lambda q: int(q[1:])) if w not in ('q8', 'q13') and classconst(S[w])]
def tab(inputs, extra, outs):
    cols = [bits(S[w])[reps] for w in inputs] + [bits(v)[reps] for v in extra.values()]
    ocols = [bits(v)[reps] for v in outs.values()]
    return dict(inputs=inputs + list(extra), outputs=list(outs), rows=[[int(c[r]) for c in cols] + [int(c[r]) for c in ocols] for r in range(len(reps))])
json.dump(tab(base, {}, {'q13': d13, 'q8': F8}), open('runs/dec/tt_joint_pos0.json', 'w'))
json.dump(tab(base, {}, {'q13': d13}), open('runs/dec/tt_a0_pos0.json', 'w'))
json.dump(tab(base, {'q13': q13final}, {'q8': F8}), open('runs/dec/tt_F8_pos0_after_a0.json', 'w'))
json.dump(tab(base, {}, {'q8': F8}), open('runs/dec/tt_F8_pos0_alone.json', 'w'))
P['pos0'] = POS0; P['pos0_line'] = ops[POS0][4]; P['free_pos0'] = [w for w in free if w != 'q8']
json.dump(P, open('runs/dec/plan4.json', 'w'))
print(len(base), 'inputs; helpers at POS0:', P['free_pos0'])
