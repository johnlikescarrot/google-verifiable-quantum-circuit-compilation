"""Independent check of the documented dfthcsos loader contract: ANGLE_k |a>|z> -> |a>|z XOR delta[k,a]> for ARBITRARY z.
usage: python -I xor_contract.py DFTHCSOS_DIR [trials] [seed]
Uses the official scoreinfra (read-only import) only to load circuits / recover the reference words."""
import sys, json, numpy as np
sys.path.insert(0, '/workspaces/Quantum1/data/verifiers/dfthcsos')
import kickmix as km
from scoreinfra.circuits import load_circuits, register_layout, recover_words_from_circuits
d = sys.argv[1]; T = int(sys.argv[2]) if len(sys.argv) > 2 else 8; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 12345
circs = load_circuits(d); lay = register_layout(circs); brot, J = lay.brot, lay.batch_size
nv = 76 + 1144; na = 75
words, _, tof = recover_words_from_circuits(circs, num_vectors=nv, num_angles=na, seed=seed)
K = len(circs); pad = np.zeros((nv, K * J), np.int64); pad[:, :na] = words
batches = [pad[:, k*J:(k+1)*J] for k in range(K)]
rng = np.random.default_rng(seed)
addr = np.tile(np.arange(nv), T)
abits = ((addr[None, :] >> np.arange(len(lay.selection))[:, None]) & 1).astype(bool)
res = {}
for k, c in enumerate(circs):
    delta = batches[k] ^ (batches[k-1] if k else 0)
    z = rng.integers(0, 1 << brot, size=(nv * T, J)); z[:nv] = 0           # trial 0: zero payload; others random
    if T > 1: z[nv:2*nv] = batches[k-1] if k else 0                          # trial 1: verifier's own payload
    sim = km.Simulator(batch_size=nv * T, debug_print=False, seed=seed + k, counting_operations=False)
    sim.use_same_registers_as(c)
    sim.write_across_shots(lay.selection, abits)
    for j, w in enumerate(lay.words):
        sim.write_across_shots(w, ((z[:, j][None, :] >> np.arange(brot)[:, None]) & 1).astype(bool))
    sim.do(c)
    pv = np.int64(1) << np.arange(brot)
    out = np.stack([pv @ sim.read_across_shots(w).astype(np.int64) for w in lay.words], axis=1)
    want = z ^ np.tile(delta, (T, 1))
    bad_word = np.any(out != want, axis=1)
    bad_phase = np.asarray(sim.read_phase_flipped_across_shots(), bool)
    bad_sel = np.any(sim.read_across_shots(lay.selection) != abits, axis=0)
    work = [km.q(i) for i in range(c.num_qubits) if i not in lay.public_qubits]
    bad_work = np.any(sim.read_across_shots(km.array(work)), axis=0) if work else np.zeros(nv*T, bool)
    bad = bad_word | bad_phase | bad_sel | bad_work
    res[k] = dict(shots=int(nv*T), bad=int(bad.sum()), bad_word=int(bad_word.sum()), bad_phase=int(bad_phase.sum()),
                  bad_sel=int(bad_sel.sum()), bad_work=int(bad_work.sum()),
                  bad_addresses=int(len(set((addr[bad]).tolist()))), zero_payload_bad=int(bad[:nv].sum()),
                  verifier_payload_bad=int(bad[nv:2*nv].sum()) if T > 1 else None)
    print(k, res[k], flush=True)
print(json.dumps(dict(dir=d, trials=T, seed=seed, toffoli=tof, all_ok=all(v['bad'] == 0 for v in res.values()), per_circuit=res)))
