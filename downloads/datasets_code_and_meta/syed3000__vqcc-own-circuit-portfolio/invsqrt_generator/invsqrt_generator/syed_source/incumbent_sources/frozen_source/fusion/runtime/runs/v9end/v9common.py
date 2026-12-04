# Shared helpers for the "v9 last" decoder layout (sampled simulation; the exact proof decides at the end).
import json, sys, itertools
import numpy as np
sys.path.insert(0, 'tools')
import kmsim, resynth_seg as rs
FG = '/Users/asad.ali/codex quantum/fusion3_reduced_anchor/reference_build/incumbent_sources/frozen_source/fusion/runtime/'
_cls_all = None
def sample():
    global _cls_all
    if _cls_all is None:
        _cls_all = rs.address_classes()
    rng = np.random.default_rng(21); pick = []
    for c in range(128):
        idx = np.flatnonzero(_cls_all == c); pick.extend(rng.choice(idx, size=min(250, len(idx)), replace=False).tolist())
    pick = np.array(sorted(pick))
    return pick, _cls_all[pick]
class Run:
    def __init__(self, text, pick, cls):
        self.ops, regs = kmsim.parse(text); self.xreg = next(iter(regs.values()))
        self.sim = kmsim.Sim(self.ops, self.xreg, xs=(pick + 1).astype(np.uint64)); self.cls = cls
        self.pos = 0; self.allq = kmsim.quantum_wires(self.ops)
        first = np.full(128, -1, dtype=np.int64); np.maximum.at(first, cls, np.arange(self.sim.n)); self.reps = first[first >= 0]
    def to(self, op):
        self.sim.run(start=self.pos, stop=op); self.pos = op
    def state(self):
        return {w: self.sim.get(w).copy() for w in self.allq if self.sim.get(w).any()}
    def bits(self, v):
        return np.unpackbits(v.view(np.uint8), bitorder='little')[:self.sim.n]
    def classconst(self, v):
        b = self.bits(v); lo = np.full(128, 2); hi = np.full(128, -1)
        np.minimum.at(lo, self.cls, b); np.maximum.at(hi, self.cls, b)
        return bool(np.all((lo == hi) | (hi < 0)))
    def find(self, kind, args, start=0):
        for i in range(start, len(self.ops)):
            if self.ops[i][0] == kind and list(self.ops[i][1]) == list(args) and self.ops[i][2] is None:
                return i
        raise SystemExit('not found: %s %s' % (kind, args))
    def table(self, state, exclude, outs):
        inputs = [w for w in sorted(state, key=lambda q: int(q[1:])) if w not in exclude and self.classconst(state[w])]
        cols = [self.bits(state[w])[self.reps] for w in inputs]; ocols = [self.bits(v)[self.reps] for v in outs.values()]
        return dict(inputs=inputs, outputs=list(outs), rows=[[int(c[r]) for c in cols] + [int(c[r]) for c in ocols] for r in range(len(self.reps))])
