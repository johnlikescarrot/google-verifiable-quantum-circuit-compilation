"""Per-shot DQI replay (lead tool): same simulation as the official verifier's run_batch (kickmix Simulator, same register
handling), but on CUSTOM error words, returning per-shot value/phase error flags. Does not modify the verifier.
usage: shot_harness.py KMB WORDS.json OUT.json [workers]   (WORDS.json: {"words":[{"positions":[..],"values":[..],...}]})"""
import sys, json, numpy as np
sys.path.insert(0, __import__('os').environ['DQI_VERIFIERS'])
import kickmix as km
import dqi.verify_submission_dqi as V
from concurrent.futures import ProcessPoolExecutor
CIRC = None
def load(path):
    global CIRC
    CIRC = km.Circuit.from_file(path)
def run(args):
    syn, mbuc, phases, sim_seed = args
    s_names = [f'S{i}' for i in range(V.DEFAULT_N)]
    regs = CIRC.register_data
    sq = [q for n in s_names for q in regs[n]]; eb = [b for j in range(V.DEFAULT_M) for b in regs[f'E{j}']]
    sset = set(sq); anc = km.array([km.q(k) for k in range(CIRC.num_qubits) if km.q(k) not in sset])
    B = syn.shape[0]
    sim = km.Simulator(batch_size=B, debug_print=False, counting_operations=True, seed=sim_seed)
    sim.use_same_registers_as(CIRC)
    inp = V.to_bits(syn, V.DEFAULT_DEGREE)
    sim.write_across_shots(km.array(sq), inp); sim.write_across_shots(km.array(eb), V.to_bits(mbuc, V.DEFAULT_DEGREE))
    sim.do(CIRC)
    ph = sim.read_phase_flipped_across_shots(); diff = sim.read_across_shots(km.array(sq)) ^ inp
    junk = sim.read_across_shots(anc)
    val = diff.any(axis=0) | junk.any(axis=0); pe = (ph ^ phases) & ~val
    return val.tolist(), pe.tolist()
if __name__ == '__main__':
    kmb, wpath, out = sys.argv[1:4]; nw = int(sys.argv[4]) if len(sys.argv) > 4 else 8
    W = json.load(open(wpath))['words']
    T = V.FieldTables(km.GF2Field(V.DEFAULT_DEGREE)); rng = np.random.default_rng(12345)
    n = len(W); B = 32
    syn = np.zeros((n, V.DEFAULT_N), np.int64); mb = rng.integers(0, 4095, size=(n, V.DEFAULT_M), endpoint=True, dtype=np.int64)
    ph = np.zeros(n, bool); rows = np.arange(1, V.DEFAULT_N + 1, dtype=np.int64)[:, None]
    for i, w in enumerate(W):
        pos = np.array(w['positions'], np.int64); vals = np.array(w['values'], np.int64)
        if len(pos):
            exps = (T.log[vals][None, :] + rows * pos[None, :]) % T.order
            syn[i] = np.bitwise_xor.reduce(T.antilog[exps], axis=1)
            ph[i] = sum(int(x).bit_count() for x in vals & mb[i, pos]) & 1 == 1
    tasks = []
    for s in range(0, n, B):
        e = min(n, s + B); tasks.append((syn[s:e], mb[s:e], ph[s:e], 777 + s))
    with ProcessPoolExecutor(nw, initializer=load, initargs=(kmb,)) as ex:
        res = list(ex.map(run, tasks))
    val = [v for r in res for v in r[0]]; pe = [v for r in res for v in r[1]]
    for w, v, p in zip(W, val, pe): w['value_bad'] = bool(v); w['phase_bad'] = bool(p)
    json.dump(dict(kmb=kmb, words=W), open(out, 'w'))
    print('n', n, 'value_bad', sum(val), 'phase_bad', sum(pe))
