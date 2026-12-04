"""Replicate the official DQI verifier's shot sampling for (circuit sha256, salt) and flag words predicted to fail:
weight <= 17 (low-weight class) and confluent-CF poles ('final' geometry). Lead tool. usage: predict.py SHA256HEX SALT [nshots]"""
import sys, json, numpy as np, hashlib
sys.path.insert(0, '/workspaces/dfthc_work/lead2/dqi_fail/tools')
sys.path.insert(0, '/workspaces/Quantum1/data/verifiers')
import dqi.verify_submission_dqi as V
import polegen as pg

def words_for(sha_hex, salt, num_shots=V.DEFAULT_NUM_SHOTS, batch=V.DEFAULT_BATCH_SIZE):
    spec_m, spec_n, deg = V.DEFAULT_M, V.DEFAULT_N, V.DEFAULT_DEGREE
    wp = V.optimal_dqi_weights(spec_m, spec_n // 2, deg, V.DEFAULT_R) ** 2
    base_seed = V._initial_seed(sha_hex, salt)
    starts = range(0, num_shots, batch)
    seeds = np.random.SeedSequence(base_seed, pool_size=8).generate_state(8 * len(starts), dtype=np.uint64).reshape(-1, 2, 4)
    max_value = (1 << deg) - 1
    for bi, s in enumerate(starts):
        rng = np.random.default_rng(int.from_bytes(seeds[bi, 0], 'little'))
        weights = rng.choice(len(wp), size=batch, p=wp)
        rng.integers(0, max_value, size=(batch, spec_m), endpoint=True, dtype=np.int64)
        for shot in np.flatnonzero(weights):
            k = int(weights[shot])
            pos = rng.choice(spec_m, size=k, replace=False)
            vals = rng.integers(1, max_value, size=k, endpoint=True, dtype=np.int64)
            yield s + int(shot), k, pos, vals
        # weight-0 shots consume no rng

def predict(sha_hex, salt, num_shots=V.DEFAULT_NUM_SHOTS):
    out = []; o = np.zeros(1, np.int64); P = np.zeros(40, np.int64); Vv = np.zeros(40, np.int64); n0 = 0
    for shot, k, pos, vals in words_for(sha_hex, salt, num_shots):
        if k <= 17: out.append(dict(shot=shot, weight=k, cls='lowweight')); continue
        P[:k] = pos; Vv[:k] = vals
        if pg.trial(P, Vv, k, o): out.append(dict(shot=shot, weight=k, cls='pole', node=int(o[0])))
    return out

if __name__ == '__main__':
    sha, salt = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else V.DEFAULT_NUM_SHOTS
    r = predict(sha, salt, n); print(json.dumps(dict(sha=sha[:12], salt=salt, shots=n, predicted=r)))
