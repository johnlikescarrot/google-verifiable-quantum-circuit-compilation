"""Reproduce the official DQI verifier's shots for a circuit and dump the failing ones.

Usage: python find_failures.py circuit.kmb out.npz [--salt S]
Saves syndromes, masks, error positions and values of failing shots, then
re-runs them through the circuits given in --compare.
"""
import argparse
import concurrent.futures
import multiprocessing as mp

import numpy as np

import kickmix as km
import verify_submission_dqi as V


def sample_with_errors(spec, tables, rng, num_shots, weight_probs):
    """sample_shots, also returning the error positions and values (same RNG stream)."""
    max_value = (1 << tables.degree) - 1
    weights = rng.choice(len(weight_probs), size=num_shots, p=weight_probs)
    mbuc = rng.integers(0, max_value, size=(num_shots, spec.m), endpoint=True, dtype=np.int64)
    syndromes = np.zeros((num_shots, spec.n), dtype=np.int64)
    phases = np.zeros(num_shots, dtype=bool)
    rows = np.arange(1, spec.n + 1, dtype=np.int64)[:, None]
    errors = [None] * num_shots
    for shot in np.flatnonzero(weights):
        k = int(weights[shot])
        pos = rng.choice(spec.m, size=k, replace=False)
        vals = rng.integers(1, max_value, size=k, endpoint=True, dtype=np.int64)
        exps = (tables.log[vals][None, :] + rows * pos[None, :]) % tables.order
        syndromes[shot] = np.bitwise_xor.reduce(tables.antilog[exps], axis=1)
        phases[shot] = sum(int(x).bit_count() for x in vals & mbuc[shot, pos]) & 1 == 1
        errors[shot] = (pos, vals)
    return syndromes, mbuc, phases, errors


CIRCUIT = None
SPEC = None


def run_batch(task):
    start, rng_seed, sim_seed = task
    spec, circuit = SPEC, CIRCUIT
    tables = V.FieldTables(km.GF2Field(spec.degree))
    weight_probs = V.optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r) ** 2
    rng = np.random.default_rng(rng_seed)
    syndromes, mbuc, phases, errors = sample_with_errors(spec, tables, rng, 256, weight_probs)
    syn_q, mbuc_b, anc = V.validate_registers(circuit, spec)
    sim = km.Simulator(batch_size=256, debug_print=False, counting_operations=False, seed=sim_seed)
    sim.use_same_registers_as(circuit)
    inp = V.to_bits(syndromes, spec.degree)
    sim.write_across_shots(km.array(syn_q), inp)
    sim.write_across_shots(km.array(mbuc_b), V.to_bits(mbuc, spec.degree))
    sim.do(circuit)
    flipped = sim.read_phase_flipped_across_shots()
    diff = sim.read_across_shots(km.array(syn_q)) ^ inp
    junk = sim.read_across_shots(anc) if len(anc) else np.zeros((0, 256), bool)
    val_err = diff.any(axis=0) | junk.any(axis=0)
    phase_err = (flipped ^ phases) & ~val_err
    bad = np.flatnonzero(val_err | phase_err)
    return [(start + int(i), syndromes[i], mbuc[i], errors[i], bool(val_err[i]), sim_seed) for i in bad]


def main():
    global CIRCUIT, SPEC
    ap = argparse.ArgumentParser()
    ap.add_argument('circuit')
    ap.add_argument('out')
    ap.add_argument('--salt', default='')
    ap.add_argument('--seed', type=int, default=None)
    ap.add_argument('--workers', type=int, default=16)
    args = ap.parse_args()
    CIRCUIT = km.Circuit.from_file(args.circuit, format='kmb')
    SPEC = V.ProblemSpecDQI.benchmark_instance()
    base_seed = V._initial_seed(V._circuit_sha256(CIRCUIT), args.salt) if args.seed is None else args.seed
    starts = range(0, SPEC.num_shots, 256)
    seeds = np.random.SeedSequence(base_seed, pool_size=8).generate_state(8 * len(starts), dtype=np.uint64).reshape(-1, 2, 4)
    tasks = [(s, int.from_bytes(seeds[i, 0], 'little'), int.from_bytes(seeds[i, 1], 'little')) for i, s in enumerate(starts)]
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers, mp_context=mp.get_context('fork')) as pool:
        found = [f for r in pool.map(run_batch, tasks) for f in r]
    print('failing shots:', len(found))
    for idx, syn, mbuc, err, val, sim_seed in found:
        pos, vals = err if err is not None else ([], [])
        print(f'shot {idx}: value_error={val} weight={len(pos)} positions={sorted(map(int, pos))[:8]}...')
    np.savez(args.out, syndromes=np.array([f[1] for f in found]), mbuc=np.array([f[2] for f in found]),
             positions=np.array([np.pad(np.asarray(f[3][0] if f[3] else [], dtype=np.int64), (0, 35 - len(f[3][0] if f[3] else [])), constant_values=-1) for f in found]),
             values=np.array([np.pad(np.asarray(f[3][1] if f[3] else [], dtype=np.int64), (0, 35 - len(f[3][1] if f[3] else [])), constant_values=0) for f in found]),
             value_error=np.array([f[4] for f in found]), sim_seed=np.array([str(f[5]) for f in found]))


if __name__ == '__main__':
    main()
