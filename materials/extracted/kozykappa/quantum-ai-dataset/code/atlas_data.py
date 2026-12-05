"""Derived exact targets and labelled public-distribution DQI diagnostics.
SPDX-License-Identifier: Apache-2.0
Official verifier modules must be on sys.path; no verifier data is bundled here.
"""
import numpy as np
import compact_horner as H

def fusion_features(xs):
    x = np.asarray(xs, dtype=np.int64)
    if not ((x >= 1) & (x <= 3133452)).all(): raise ValueError('x outside benchmark domain')
    shift = 22-np.frexp(x)[1].astype(np.int64)
    normalized = x << shift
    return dict(x=x.astype(np.uint32), normalization_shift=shift.astype(np.uint8),
                table_index=(((normalized >> 14)&127)+128*(shift&1)).astype(np.uint8),
                residual=(normalized&16383).astype(np.uint16))

def fusion_oracle(xs, coefficients, config=(8,19,27,1), drop=(5,)):
    from invsqrt import verify_submission_invsqrt as IV
    features = fusion_features(xs)
    cfg = H.Cfg(*config, drop)
    d = features['residual'].astype(np.int64)
    K2, K1, K0 = np.asarray(coefficients, dtype=np.int64)[features['table_index']].T
    R = K1.copy()
    for i in cfg.rrow_list(): R -= (2*((d >> i)&1)-1)*H.rd(K2, cfg.sh2[i])
    Q = np.zeros_like(R)
    for i in reversed(range(14)): Q += (2*((d >> i)&1)-1)*H.rd(R, cfg.sh1[i])
    Y = (K0-Q) >> cfg.gy
    shift = features['normalization_shift'].astype(np.int64)
    phase = Y.astype(np.uint64) << (64+shift//2-10-cfg.fyr).astype(np.uint64)
    target, tolerance = IV.reference_values(IV.ProblemSpecInvSqrt.for_n_p(10),
                                           features['x'].astype(np.uint64))
    return dict(**features, reference_phase_units=target, tolerance_units=tolerance,
                selected_phase_units=phase)

def dqi_examples(rng, count, *, tables=None, spec=None):
    """Official distribution plus sparse error labels, with identical RNG order."""
    import kickmix as km
    from dqi import verify_submission_dqi as D
    if spec is None: spec = D.ProblemSpecDQI.benchmark_instance(num_shots=count)
    if tables is None: tables = D.FieldTables(km.GF2Field(spec.degree))
    probabilities = D.optimal_dqi_weights(spec.m,spec.max_errors,spec.degree,spec.r)**2
    weights = rng.choice(len(probabilities),size=count,p=probabilities)
    record = rng.integers(0,(1 << spec.degree)-1,size=(count,spec.m),
                          endpoint=True,dtype=np.int64)
    syndromes = np.zeros((count,spec.n),dtype=np.int64)
    phases = np.zeros(count,dtype=bool)
    ptr = [0]; positions=[]; values=[]
    rows = np.arange(1,spec.n+1,dtype=np.int64)[:,None]
    for shot in range(count):
        k = int(weights[shot])
        if k:
            pos = rng.choice(spec.m,size=k,replace=False)
            val = rng.integers(1,(1 << spec.degree)-1,size=k,endpoint=True,dtype=np.int64)
            exps = (tables.log[val][None,:]+rows*pos[None,:])%tables.order
            syndromes[shot] = np.bitwise_xor.reduce(tables.antilog[exps],axis=1)
            phases[shot] = sum(int(x).bit_count() for x in val&record[shot,pos])&1 == 1
            positions.extend(pos.tolist()); values.extend(val.tolist())
        ptr.append(len(positions))
    return dict(syndromes=syndromes.astype(np.uint16), record=record.astype(np.uint16),
                expected_phase=phases, error_weight=weights.astype(np.uint8),
                error_indptr=np.array(ptr,dtype=np.uint32),
                error_positions=np.array(positions,dtype=np.uint16),
                error_values=np.array(values,dtype=np.uint16))

def check_dqi_labels(cases, tables):
    """Rebuild every syndrome and sign directly from sparse error labels."""
    rows=np.arange(1,71,dtype=np.int64)[:,None]
    for i in range(len(cases['syndromes'])):
        a,b=cases['error_indptr'][i:i+2]
        p=cases['error_positions'][a:b].astype(np.int64)
        v=cases['error_values'][a:b].astype(np.int64)
        exps=(tables.log[v][None,:]+rows*p[None,:])%tables.order
        expected=(np.bitwise_xor.reduce(tables.antilog[exps],axis=1)
                  if len(p) else np.zeros(70,dtype=np.int64))
        assert np.array_equal(expected,cases['syndromes'][i])
        sign=sum(int(x).bit_count() for x in v&cases['record'][i,p])&1 == 1
        assert sign == cases['expected_phase'][i]
        assert len(set(p)) == len(p) == cases['error_weight'][i]
    return dict(status='PASS',cases=len(cases['syndromes']),sparse_labels_reconstruct=True)

def dqi_circuit_outputs(circuit, syndromes, record, *, seed):
    import kickmix as km
    from dqi import verify_submission_dqi as D
    spec=D.ProblemSpecDQI.benchmark_instance(num_shots=len(syndromes))
    sr,er,anc=D.validate_registers(circuit,spec)
    sim=km.Simulator(batch_size=len(syndromes),seed=int(seed))
    sim.use_same_registers_as(circuit)
    bits=D.to_bits(syndromes,12)
    sim.write_across_shots(km.array(sr),bits)
    sim.write_across_shots(km.array(er),D.to_bits(record,12))
    sim.do(circuit)
    dirty=(sim.read_across_shots(km.array(sr))^bits).any(axis=0)
    dirty |= sim.read_across_shots(anc).any(axis=0)
    return dirty,sim.read_phase_flipped_across_shots()
