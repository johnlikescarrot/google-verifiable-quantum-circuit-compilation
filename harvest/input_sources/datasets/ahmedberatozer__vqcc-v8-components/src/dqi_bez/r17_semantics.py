"""What does round17's hankel_half.transform compute, in jday's (A, monic B) convention?

Feed numerator=reversed(A) and denominator_tail=reversed(B[:s]) so that omega=A, locator=B.
Compare F(x)=sum result[i] x^i at the roots of B with C(beta)=A(beta)/B'(beta).
"""
import sys, json
import numpy as np
from collections import Counter
sys.path.insert(0, '/mnt/c/Users/omen/Desktop/quantumAI/paradigm/dqi/bez')
import r17_env
M = r17_env.setup()
runtime, H, C = M['runtime'], M['hankel_half'], M['C']
from common import km
gf = km.GF2Field(12)
mul = lambda a, b: int(gf.mul(a, b))
inv = lambda a: int(gf.pow(a, 4094))


def ev(P, x):
    acc = 0
    for c in reversed(P):
        acc = mul(acc, x) ^ c
    return acc


def deriv(P):
    return [P[i] if i % 2 else 0 for i in range(1, len(P))]


s = int(sys.argv[1]) if len(sys.argv) > 1 else 7
shots = int(sys.argv[2]) if len(sys.argv) > 2 else 64
rng = np.random.default_rng(7)
cases = []
for _ in range(shots):
    roots = rng.choice(np.arange(1, 4096), s, replace=False).tolist()
    B = [1]
    for r in roots:
        nb = [0] * (len(B) + 1)
        for i, c in enumerate(B):
            nb[i + 1] ^= c
            nb[i] ^= mul(c, r)
        B = nb
    A = rng.integers(0, 4096, s).tolist()
    cases.append((A, B, roots))

b = runtime.make_builder()
num = [b.create_quantum_register(12, name=f'o{i}') for i in range(s)]
den = [b.create_quantum_register(12, name=f's{i+1}') for i in range(s)]
res = H.transform(b, num, den, counts=Counter(), border=C.central_border)
c = b.finish_circuit()
print('T', c.operation_statistics().num_toffoli_like, 'Q', c.num_qubits, flush=True)
bits = lambda v: ((np.asarray(v)[None, :] >> np.arange(12)[:, None]) & 1).astype(bool)
sim = km.Simulator(batch_size=shots, seed=3)
sim.use_same_registers_as(c)
for i in range(s):
    sim.write_across_shots(c.register_data[f'o{i}'], bits([A[s - 1 - i] for A, B, r in cases]))
    sim.write_across_shots(c.register_data[f's{i+1}'], bits([B[s - 1 - i] for A, B, r in cases]))
sim.do(c)
name_of = {}
for name, reg in c.register_data.items():
    name_of[tuple(q.id for q in reg)] = name
vals = []
for w in res:
    nm = name_of[tuple(q.id for q in w)]
    arr = sim.read_across_shots(c.register_data[nm])
    vals.append([int(sum(int(arr[k, t]) << k for k in range(12))) for t in range(shots)])
ratios = Counter()
for t, (A, B, roots) in enumerate(cases):
    F = [vals[i][t] for i in range(s)]
    for r in roots:
        Cv = mul(ev(A, r), inv(ev(deriv(B), r)))
        Fv = ev(F, r)
        # find k with Fv = r^k * Cv
        found = None
        for k in range(-3, 4):
            if Fv == mul(int(gf.pow(r, k % 4095)), Cv):
                found = k
                break
        ratios[found] += 1
print('F(beta) = beta^k C(beta), histogram of k:', dict(ratios))
print('scratch clean:', not sim.read_across_shots(km.array([km.q(i) for i in range(24 * s, c.num_qubits)])).any() if c.num_qubits > 24 * s else True,
      'phase:', bool(sim.read_phase_flipped_across_shots().any()))
