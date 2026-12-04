# Tables for the reordered decoder tail: (i) the a0 segment without a4, (ii) a4 computed at the decoder end.
import json, sys
import numpy as np
sys.path.insert(0, 'tools')
import kmsim, resynth_seg as rs
text = open('runs/t13/final/final_text.kmx').read()
ops, regs = kmsim.parse(text)
xreg = next(iter(regs.values()))
seg8 = json.load(open('runs/dec/seg_q8.json')); seg13 = json.load(open('runs/dec/seg_q13.json'))
s8, e8, s13, e13 = seg8['start_op'], seg8['stop_op'], seg13['start_op'], seg13['stop_op']
hi = next(i for i in range(e13, len(ops)) if ops[i][0] == 'CCX' and list(ops[i][1]) == ['q7', 'q20', 'q18'])
cls = rs.address_classes()
sim = kmsim.Sim(ops, xreg)
allq = kmsim.quantum_wires(ops)
def snap():
    return {w: sim.get(w).copy() for w in allq if sim.get(w).any()}
sim.run(stop=s8); S0 = snap()
sim.run(start=s8, stop=e8); S1 = snap()
sim.run(start=e8, stop=s13); S2 = snap()
sim.run(start=s13, stop=e13); S3 = snap()
sim.run(start=e13, stop=hi + 1); S4 = snap()
def eq(a, b, w): return np.array_equal(a.get(w, sim.zero), b.get(w, sim.zero))
print('ops s8 %d e8 %d s13 %d e13 %d hi %d' % (s8, e8, s13, e13, hi))
print('changed s8->e8:', [w for w in allq if not eq(S0, S1, w)])
print('changed e8->s13:', [w for w in allq if not eq(S1, S2, w)])
print('changed s13->e13:', [w for w in allq if not eq(S2, S3, w)])
print('changed e13->end:', [w for w in allq if not eq(S3, S4, w)])
F8 = (S1.get('q8', sim.zero) ^ S0.get('q8', sim.zero)) & sim.ones
first = np.full(128, -1, dtype=np.int64); np.maximum.at(first, cls, np.arange(sim.n)); reps = first[first >= 0]
def bits(v): return np.unpackbits(v.view(np.uint8), bitorder='little')[:sim.n]
def classconst(v):
    b = bits(v); lo = np.full(128, 2); hi_ = np.full(128, -1)
    np.minimum.at(lo, cls, b); np.maximum.at(hi_, cls, b)
    return bool(np.all((lo == hi_) | (hi_ < 0)))
def table(state, exclude, outs):
    inputs = [w for w in sorted(state, key=lambda q: int(q[1:])) if w not in exclude and classconst(state[w])]
    cols = [bits(state[w])[reps] for w in inputs]
    ocols = [bits(v)[reps] for v in outs.values()]
    assert all(classconst(v) for v in outs.values())
    rows = [[int(c[r]) for c in cols] + [int(c[r]) for c in ocols] for r in range(len(reps))]
    return dict(inputs=inputs, outputs=list(outs), rows=rows)
# (i) a0 segment: deltas of q13 and q18 over [s13, e13), from the wires at s13 WITHOUT q8 (a4 not yet computed)
d13 = (S3.get('q13', sim.zero) ^ S2.get('q13', sim.zero)) & sim.ones
d18 = (S3.get('q18', sim.zero) ^ S2.get('q18', sim.zero)) & sim.ones
t1 = table(S2, {'q8', 'q13', 'q18'}, {'q13': d13, 'q18': d18})
json.dump(t1, open('runs/dec/tt_a0_no_a4.json', 'w'))
t1b = table(S2, {'q8', 'q13', 'q18'}, {'q13': d13})
json.dump(t1b, open('runs/dec/tt_a0only_no_a4.json', 'w'))
print('a0 without a4: %d inputs; q18 delta is', len(t1['inputs']), 'zero' if not d18.any() else 'nonzero')
# does q18's delta depend only linearly on things? report whether d18 equals q8's value (a4)
print('q18 delta == a4 function:', bool(np.array_equal(d18, F8)), ' q18 delta == 0:', not d18.any())
# (ii) a4 at the end: which wire holds a4 at the end, and the table over the other live wires there
holder = [w for w in allq if np.array_equal(S4.get(w, sim.zero) & sim.ones, F8)]
print('wires equal to the a4 function at the decoder end:', holder)
t2 = table(S4, set(holder), {'a4': F8})
json.dump(t2, open('runs/dec/tt_a4_at_end.json', 'w'))
free_end = [w for w in allq if w not in S4]
print('a4 at end: %d inputs; clean wires at the end: %s' % (len(t2['inputs']), free_end))
json.dump(dict(s8=s8, e8=e8, s13=s13, e13=e13, hi=hi, holder=holder, free_end=free_end,
               lines=dict(s8=ops[s8][4], e8=ops[e8][4], s13=ops[s13][4], e13=ops[e13][4], hi=ops[hi][4])), open('runs/dec/plan2.json', 'w'))
