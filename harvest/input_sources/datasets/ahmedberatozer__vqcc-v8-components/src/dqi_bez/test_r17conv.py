"""Check the round17-based drop-in conversion against agent14's own conversion test cases.

Run from initial_experiments/6/agent14 with env14.sh.
Usage: python test_r17conv.py <s> <prefix> [shots] [mode]
mode 'jday': agent14's generic split + forced one-gap charts (rejects other gap charts)
mode 'all' : same generators but keep every chart (multi-gap included), report mismatches
"""
import sys, json
import numpy as np
import kickmix as km
from extension_inverse import setup
from derivative_inverse_model import invmod, divide
from quadratic_schur_model import F

s = int(sys.argv[1]); prefix = sys.argv[2]
shots = int(sys.argv[3]) if len(sys.argv) > 3 else 256
mode = sys.argv[4] if len(sys.argv) > 4 else 'jday'
m, _, fw, bk, tr = setup()
rng = np.random.default_rng(142122 + s)
cases = []; kinds = []
while len(cases) < shots:
    roots = rng.choice(np.arange(1, 4096), s, replace=False).tolist(); B = [1]
    for a in roots: B = F.product(B, [int(a), 1])
    f = [F.pow(x, 2048) for x in B[::2]]; g = [F.pow(x, 2048) for x in B[1::2]]
    forced = len(cases) % 2 and s >= 7
    if forced:
        f = rng.integers(0, 4096, s // 2 + 1).tolist(); g = rng.integers(0, 4096, s // 2).tolist() + [1]; f[-2] = F.mul(f[-1], g[-2]); B = [0] * (s + 1)
        for i, v in enumerate(f): B[2 * i] = F.mul(v, v)
        for i, v in enumerate(g): B[2 * i + 1] = F.mul(v, v)
    _, r = divide(f, g); f, g = g, r; good = True; used = False; expected = s // 2
    while expected:
        if len(g) != expected:
            if not used and len(g) == expected - 1 and f[0]: g = [0] + g; used = True
            else: good = False; break
        if expected == 1: break
        _, r = divide(f, g); f, g = g, r; expected -= 1
    if mode == 'jday' and (not good or not g or not g[0]): continue
    try:
        I = invmod(F.derivative(B), B)
    except AssertionError:
        continue
    A = rng.integers(0, 4096, s).tolist(); want = divide(F.product(A, I), B)[1]; want += [0] * (s - len(want))
    cases.append((A, B[:-1], want)); kinds.append('forced' if forced else 'split')
bits = lambda v: ((np.array(v)[None, :] >> np.arange(12)[:, None]) & 1).astype(bool)
cf = km.Circuit.from_file(f'{prefix}_fwd.kmx', format='kmx'); ci = km.Circuit.from_file(f'{prefix}_inv.kmx', format='kmx')
sim = km.Simulator(batch_size=shots, seed=142122, counting_operations=True); sim.use_same_registers_as(cf)
for k, bank in [('A', 0), ('B', 1)]:
    for i in range(s): sim.write_across_shots(cf.register_data[f'{k}{i}'], bits([tr(v[bank][i], fw) for v in cases]))
sim.do(cf)
t_fwd = sim.operation_statistics().num_toffoli_like / shots
bad = np.zeros(shots, dtype=bool)
for k, bank in [('A', 2), ('B', 1)]:
    for i in range(s):
        got = sim.read_across_shots(cf.register_data[f'{k}{i}']); exp = bits([tr(v[bank][i], fw) for v in cases])
        bad |= (got != exp).any(axis=0)
public = {q for name, reg in cf.register_data.items() for q in reg}
junk = km.array([km.q(q) for q in range(max(cf.num_qubits, ci.num_qubits)) if km.q(q) not in public])
junk_fwd = sim.read_across_shots(junk).any(axis=0) if len(junk) else np.zeros(shots, bool)
ph_fwd = sim.read_phase_flipped_across_shots()
sim.do(ci)
t_tot = sim.operation_statistics().num_toffoli_like / shots
bad2 = np.zeros(shots, dtype=bool)
for k, bank in [('A', 0), ('B', 1)]:
    for i in range(s):
        bad2 |= (sim.read_across_shots(cf.register_data[f'{k}{i}']) != bits([tr(v[bank][i], fw) for v in cases])).any(axis=0)
junk2 = sim.read_across_shots(junk).any(axis=0) if len(junk) else np.zeros(shots, bool)
ph2 = sim.read_phase_flipped_across_shots()
kinds = np.array(kinds)
out = dict(s=s, shots=shots, mode=mode, static_fwd=cf.operation_statistics().num_toffoli_like, static_inv=ci.operation_statistics().num_toffoli_like,
           Q=[cf.num_qubits, ci.num_qubits], mean_T_fwd=t_fwd, mean_T_inv=t_tot - t_fwd,
           forward_value_mismatch=int(bad.sum()), forward_junk=int(junk_fwd.sum()), forward_phase=int(ph_fwd.sum()),
           roundtrip_value_mismatch=int(bad2.sum()), roundtrip_junk=int(junk2.sum()), roundtrip_phase=int(ph2.sum()),
           mismatch_by_kind={k: int(bad[kinds == k].sum()) for k in set(kinds.tolist())}, kinds={k: int((kinds == k).sum()) for k in set(kinds.tolist())})
print(json.dumps(out), flush=True)
