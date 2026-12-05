"""Compare agent14's conversion and the round17-based conversion on Euclid charts with 0..3 degree gaps.

B = E^2 + x O^2 built from a chosen Euclid quotient-degree sequence of (E, O) (half-degree t=17).
Run from initial_experiments/6/agent14 with env14.sh.
Usage: python test_gaps.py <prefix_r17> <shots_per_class>
"""
import sys, json
import numpy as np
import kickmix as km
from extension_inverse import setup
from derivative_inverse_model import invmod, divide, trim
from quadratic_schur_model import F
import derivative_inverse_deferred_compact as D

prefix = sys.argv[1]; shots = int(sys.argv[2]) if len(sys.argv) > 2 else 64
s = 35; t = 17
m, _, fw, bk, tr = setup()
rng = np.random.default_rng(99)


def rpoly(deg, monic=False):
    p = rng.integers(0, 4096, deg + 1).tolist()
    while p[-1] == 0:
        p[-1] = int(rng.integers(1, 4096))
    if monic:
        p[-1] = 1
    return p


def chart(degs):
    # remainders R_k (const) ... R_0 = O (deg 17); R_{i-1} = q_i R_i + R_{i+1}
    assert sum(degs) == t
    R_next, R = [], [int(rng.integers(1, 4096))]
    for d in reversed(degs):
        q = rpoly(d)
        new = F.add(F.product(q, R), R_next)
        R_next, R = R, trim(new)
    O = R; lead = F.inv(O[-1]); O = [F.mul(c, lead) for c in O]; R1 = [F.mul(c, lead) for c in R_next]
    c0 = int(rng.integers(0, 4096))
    E = F.add([F.mul(c0, c) for c in O], R1)
    E = E + [0] * (t + 1 - len(E))
    B = [0] * (s + 1)
    for i, v in enumerate(E): B[2 * i] = F.mul(v, v)
    for i, v in enumerate(O): B[2 * i + 1] = F.mul(v, v)
    return B


classes = {'gap0': [1] * 17, 'gap1': None, 'gap2': None, 'gap3': None, 'deg3': None}
cases = {k: [] for k in classes}
for k in classes:
    while len(cases[k]) < shots:
        if k == 'gap0': degs = [1] * 17
        elif k == 'deg3':
            degs = [1] * 14; degs.insert(int(rng.integers(0, 15)), 3)
        else:
            g = int(k[-1]); degs = [1] * (17 - 2 * g)
            for _ in range(g): degs.insert(int(rng.integers(0, len(degs) + 1)), 2)
        B = chart(degs)
        try:
            I = invmod(F.derivative(B), B)
        except AssertionError:
            continue
        A = rng.integers(0, 4096, s).tolist(); want = divide(F.product(A, I), B)[1]; want += [0] * (s - len(want))
        cases[k].append((A, B[:-1], want))
bits = lambda v: ((np.array(v)[None, :] >> np.arange(12)[:, None]) & 1).astype(bool)
circuits = {'r17': (km.Circuit.from_file(f'{prefix}_fwd.kmx', format='kmx'), km.Circuit.from_file(f'{prefix}_inv.kmx', format='kmx')),
            'jday': (D.build(t * 2 + 1), D.build(t * 2 + 1, True))}
out = {}
for name, (cf, ci) in circuits.items():
    for k, cs in cases.items():
        sim = km.Simulator(batch_size=len(cs), seed=7); sim.use_same_registers_as(cf)
        for kk, bank in [('A', 0), ('B', 1)]:
            for i in range(s): sim.write_across_shots(cf.register_data[f'{kk}{i}'], bits([tr(v[bank][i], fw) for v in cs]))
        sim.do(cf)
        bad = np.zeros(len(cs), bool)
        for kk, bank in [('A', 2), ('B', 1)]:
            for i in range(s): bad |= (sim.read_across_shots(cf.register_data[f'{kk}{i}']) != bits([tr(v[bank][i], fw) for v in cs])).any(axis=0)
        public = {q for nm, reg in cf.register_data.items() if nm != 'companion_ghost' for q in reg}
        junk = km.array([km.q(q) for q in range(max(cf.num_qubits, ci.num_qubits)) if km.q(q) not in public])
        sim.do(ci)
        bad2 = np.zeros(len(cs), bool)
        for kk, bank in [('A', 0), ('B', 1)]:
            for i in range(s): bad2 |= (sim.read_across_shots(cf.register_data[f'{kk}{i}']) != bits([tr(v[bank][i], fw) for v in cs])).any(axis=0)
        j2 = sim.read_across_shots(junk).any(axis=0); ph = sim.read_phase_flipped_across_shots()
        out[f'{name}/{k}'] = dict(wrong_C=int(bad.sum()), roundtrip_value=int(bad2.sum()), junk=int(j2.sum()), phase=int(ph.sum()), n=len(cs))
        print(name, k, out[f'{name}/{k}'], flush=True)
print(json.dumps(out))
