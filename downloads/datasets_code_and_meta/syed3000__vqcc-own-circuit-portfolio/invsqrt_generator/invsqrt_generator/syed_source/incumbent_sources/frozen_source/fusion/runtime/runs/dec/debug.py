import json, sys
import numpy as np
sys.path.insert(0, 'tools')
import kmsim
from lazy_bank import Ones
def load(p):
    ops, regs = kmsim.parse(open(p).read()); return ops, next(iter(regs.values()))
A, xa = load('runs/t13/final/final_text.kmx'); B, xb = load('runs/t14/final/final_text.kmx')
P = json.load(open('runs/dec/plan2.json'))
def run(ops, xreg, stop):
    sim = kmsim.Sim(ops, xreg); sim.rng = Ones(); sim.run(stop=stop); return sim
# position right after the decoder end in A; in B after the inserted a4 program
hiA = P['hi'] + 1
hiB = next(i for i, o in enumerate(B) if o[0] == 'CCX' and list(o[1]) == ['q7', 'q20', 'q18']) + 1
# B's a4 program ends at its POP_CONDITION after the HMR q10
endB = next(i for i in range(hiB, len(B)) if B[i][0] == 'POP_CONDITION') + 1
sa = run(A, xa, hiA); sb = run(B, xb, endB)
allq = kmsim.quantum_wires(A)
diff = [w for w in allq if not np.array_equal(sa.get(w) & sa.ones, sb.get(w) & sb.ones)]
print('after decoder: wires that differ:', diff)
for w in diff:
    d = (sa.get(w) ^ sb.get(w)) & sa.ones
    print('  ', w, 'differs on', int(np.bitwise_count(d).sum()), 'inputs; first x =', kmsim.first_set(d) + 1)
# intermediate: right before the unchanged HMR q10 (after a0 + r terms)
ia = P['e13']; ib = next(i for i, o in enumerate(B) if o[0] == 'HMR' and o[1][0] == 'q10' and i > P['s8'])
sa = run(A, xa, ia); sb = run(B, xb, ib)
diff = [w for w in allq if not np.array_equal(sa.get(w) & sa.ones, sb.get(w) & sb.ones)]
print('before HMR q10: wires that differ:', diff)
