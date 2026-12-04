# Can the three phase-fix blocks after the q11 segment be re-derived without the q11 wire (v9 moved to the end)?
import json, sys, itertools
import numpy as np
sys.path.insert(0, 'tools')
import kmsim, resynth_seg as rs
text = open('runs/t13/final/final_text.kmx').read()
ops, regs = kmsim.parse(text); xreg = next(iter(regs.values()))
cls_all = rs.address_classes()
rng = np.random.default_rng(5); pick = []
for c in range(128):
    idx = np.flatnonzero(cls_all == c); pick.extend(rng.choice(idx, size=min(200, len(idx)), replace=False).tolist())
pick = np.array(sorted(pick)); cls = cls_all[pick]
sim = kmsim.Sim(ops, xreg, xs=(pick + 1).astype(np.uint64)); allq = kmsim.quantum_wires(ops)
sampler = kmsim.Sampler(sim, count=4000, seed=2)
def classconst(v):
    b = np.unpackbits(v.view(np.uint8), bitorder='little')[:sim.n]
    lo = np.full(128, 2); hi = np.full(128, -1); np.minimum.at(lo, cls, b); np.maximum.at(hi, cls, b)
    return bool(np.all((lo == hi) | (hi < 0)))
pos = 0
for hop, wire in ((25343, 'q13'), (26089, 'q10'), (26143, 'q28')):
    assert ops[hop][0] == 'HMR' and ops[hop][1][0] == wire
    sim.run(start=pos, stop=hop); pos = hop
    f = sim.get(wire).copy()
    live = [w for w in allq if w != wire and sim.get(w).any() and classconst(sim.get(w))]
    def solvable(wires, extra=None):
        vals = [sim.get(w) for w in wires] + ([extra] if extra is not None else [])
        mons = [sim.ones] + vals + [a & b for a, b in itertools.combinations(vals, 2)]
        return kmsim.solve_span([sampler.take(m) for m in mons], sampler.take(f)) is not None
    w_all = live
    w1 = [w for w in live if w not in ('q11', 'q18')]
    print('HMR %s at op %d: with all live wires %s | without q11 %s | without q11,q18 %s | without q11, q18 replaced by q18^q11 %s' % (
        wire, hop, solvable(w_all), solvable([w for w in live if w != 'q11']), solvable(w1), solvable(w1, sim.get('q18') ^ sim.get('q11'))))
