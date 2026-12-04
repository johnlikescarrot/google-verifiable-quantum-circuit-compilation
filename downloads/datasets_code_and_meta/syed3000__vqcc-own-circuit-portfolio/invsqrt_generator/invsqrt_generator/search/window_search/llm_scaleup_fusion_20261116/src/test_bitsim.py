# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Cross-check BitSim against km.Simulator on a real circuit: final qubits and final phase
(BitSim phase = sign + Z_POW angles accumulated here in exact Fractions per shot group)."""
import sys
from fractions import Fraction
import numpy as np
import kickmix as km
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import parse_kmx
from bitsim import BitSim

path, nq, width, nshots = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
ops = parse_kmx(path)
nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
rng = np.random.default_rng(5)
xs = rng.integers(1, 3133452 + 1, size=nshots, dtype=np.uint64)
# kickmix
circ = km.Circuit.from_file(path)
sim = km.Simulator(batch_size=nshots, seed=123)
sim.clear_for_shot()
xr = km.array([km.q(i) for i in range(width)])
sim.write_across_shots(xr, ((xs[None, :] >> np.arange(width, dtype=np.uint64)[:, None]) & 1) == 1)
sim.do(circ)
allq = km.array([km.q(i) for i in range(nq)])
kq = sim.read_across_shots(allq)
kph = [Fraction(sim.read_shot_phase(i)) for i in range(nshots)]
# own
bs = BitSim(nshots, nq, nb, seed=7)
bs.write_int_register(list(range(width)), xs)
zp = [Fraction(0)] * nshots
for op in ops:
    if op.name == 'Z_POW':
        c = bs.cond(op) & bs.q[op.qs[0]]
        on = bs.read_bits(c)
        for i in np.flatnonzero(on):
            zp[i] += op.exp
    bs.step(op)
oq = np.stack([bs.read_bits(bs.q[i]) for i in range(nq)])
osign = bs.read_bits(bs.sign)
print('qubits equal:', np.array_equal(oq, kq))
maxdiff = 0
for i in range(nshots):
    d = (zp[i] + int(osign[i]) - kph[i]) % 2
    d = min(d, 2 - d)
    maxdiff = max(maxdiff, d)
print('max phase difference (half turns):', float(maxdiff))
