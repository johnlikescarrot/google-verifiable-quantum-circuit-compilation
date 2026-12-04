# Copyright 2026 prvsiyan (Kaggle). Licensed under the Apache License, Version 2.0.
# Written for the notebook prvsiyan/verifier-guided-quantum-circuit-optimization.
"""Paired check of two DQI circuits on the same verifier-sampled shots: per-shot value and phase errors must agree,
and the mean Toffoli counts are compared. usage: dqi_pair.py A.kmb B.kmb [batches=16]"""
import sys; sys.path[:0]=['/comp/kickmix','/comp/verifiers']
import numpy as np, kickmix as km
from dqi import verify_submission_dqi as V
spec = V.ProblemSpecDQI.benchmark_instance(); nb = int(sys.argv[3]) if len(sys.argv) > 3 else 16
wp = V.optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r) ** 2
tables = V.FieldTables(km.GF2Field(spec.degree))
out = {}
for tag, path in (('A', sys.argv[1]), ('B', sys.argv[2])):
    c = km.Circuit.from_file(path, format='kmb'); print(tag, c.num_qubits, c.operation_statistics(), flush=True)
    syn_q, mb, anc = V.validate_registers(c, spec); sa, ma = km.array(syn_q), km.array(mb)
    ve, pe, tof = [], [], 0
    for b in range(nb):
        rng = np.random.default_rng(5000 + b)
        syn, mbuc, ph = V.sample_shots(spec, tables, rng, 256, wp)
        sim = km.Simulator(batch_size=256, debug_print=False, counting_operations=True, seed=900 + b)
        sim.use_same_registers_as(c); ins = V.to_bits(syn, spec.degree)
        sim.write_across_shots(sa, ins); sim.write_across_shots(ma, V.to_bits(mbuc, spec.degree)); sim.do(c)
        v = (sim.read_across_shots(sa) ^ ins).any(axis=0) | sim.read_across_shots(anc).any(axis=0)
        p = (sim.read_phase_flipped_across_shots() ^ ph) & ~v
        ve.append(v); pe.append(p); tof += int(sim.operation_statistics().num_toffoli_like)
    out[tag] = (np.concatenate(ve), np.concatenate(pe), tof / (nb * 256)); del c
    print(tag, 'shots', nb * 256, 'value errors', int(out[tag][0].sum()), 'phase errors', int(out[tag][1].sum()), 'mean toffoli', out[tag][2], flush=True)
print('value-error shots equal', bool((out['A'][0] == out['B'][0]).all()), '| phase-error shots equal', bool((out['A'][1] == out['B'][1]).all()), '| toffoli diff', out['B'][2] - out['A'][2])
