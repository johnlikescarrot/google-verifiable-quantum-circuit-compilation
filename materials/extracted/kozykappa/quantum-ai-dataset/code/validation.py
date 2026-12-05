"""Independent full-domain integer model and randomized reversible-oracle checks."""
import math
import numpy as np
import kickmix as km
import compact_horner as H
from invsqrt import verify_submission_invsqrt as IV

def model_report(cfg, tabs, circuit):
    spec = IV.ProblemSpecInvSqrt.for_n_p(10)
    margin = (1 << 64)-1; worst = 0.; wx = 0
    table = np.array([tabs[(e,a)] for e in (0,1) for a in range(128)], dtype=np.int64)
    for lo in range(1, spec.max_x+1, 65536):
        x = np.arange(lo, min(lo+65536, spec.max_x+1), dtype=np.int64)
        shifts = 21-np.floor(np.log2(x)).astype(np.int64)
        xn = x << shifts; e = shifts & 1; a = (xn >> 14) & 127; d = xn & 16383
        K2, K1, K0 = table[128*e+a].T; R = K1.copy()
        for i in cfg.rrow_list(): R -= (2*((d >> i)&1)-1)*H.rd(K2, cfg.sh2[i])
        Q = np.zeros_like(R)
        for i in reversed(range(14)): Q += (2*((d >> i)&1)-1)*H.rd(R, cfg.sh1[i])
        Y = (K0-Q) >> cfg.gy
        assert (Y > 0).all() and (Y < (1 << cfg.fyr)).all(), 'Implicit leading-bit proof failed'
        actual = Y.astype(np.uint64) << (64+(shifts//2)-10-cfg.fyr).astype(np.uint64)
        target, tol = IV.reference_values(spec, x.astype(np.uint64))
        used = np.abs((actual-target).view('int64')).view('uint64')
        assert (used < tol).all(), 'Full-domain phase approximation failed'
        margin = min(margin, int((tol-used).min()))
        ratio = used/tol; j = int(ratio.argmax())
        if ratio[j] > worst: worst = float(ratio[j]); wx = int(x[j])
    st = circuit.operation_statistics(); nr = st.num_z_pow(min_clifford_hierarchy_level=4)
    eps = math.pi*margin/2**64/nr
    expected = st.num_toffoli_like-11+(st.num_t_like+nr*IV.rotation_t_count(eps))/4
    return dict(status='PASS', domain_inputs=spec.max_x, minimum_margin_units=margin,
                worst_error_over_tolerance=worst, worst_x=wx, estimated_loss=circuit.num_qubits*expected,
                qubits=circuit.num_qubits, static_toffolis=st.num_toffoli_like,
                rotation_count=nr, rotation_eps=eps,
                note='Integer model; complete quantum/measurement validation is separately required.')

def branch_check(c, shots=32768):
    spec = IV.ProblemSpecInvSqrt.for_n_p(10); xr, anc = IV.validate_registers(c, spec)
    sim = km.Simulator(batch_size=256, seed=38019); rng = np.random.default_rng(38019); worst = 0.
    for batch in range(shots//256):
        xs = rng.integers(1, spec.max_x+1, 256, dtype=np.uint64)
        if batch == 0:
            xs[:14] = [1,2,3,4,5,255,256,1048576,1054079,spec.max_x,2097152,4**10-1,2522755,1019970]
        sim.clear_for_shot(); sim.write_across_shots(xr, IV.to_bits(xs,22)); sim.do(c)
        assert np.array_equal(IV.from_bits(sim.read_across_shots(xr)), xs), 'Input changed'
        assert not sim.read_across_shots(anc).any(), 'Dirty scratch'
        actual = np.array([IV.half_turns_to_units(sim.read_shot_phase(j)) for j in range(256)], dtype=np.uint64)
        target, tol = IV.reference_values(spec,xs)
        error = np.abs((actual-target).view(np.int64)).view(np.uint64)
        assert (error < tol).all(), f'Phase failure at {xs[error >= tol][:5]}'
        worst = max(worst, float(np.max(error/tol)))
    return dict(status='PASS', fresh_branch_shots=shots, worst_error_over_tolerance=worst)

def angle_xor_check(circuits, words, J, brot):
    from banked_angles import batch_deltas
    rng = np.random.default_rng(812904); count = 0
    deltas = batch_deltas(words, J)
    for k, c in enumerate(circuits):
        regs = c.register_data
        io = set(regs['selection'])
        for j in range(J): io.update(regs[f'word_{j}'])
        anc = km.array([km.q(i) for i in range(c.num_qubits) if km.q(i) not in io])
        sim = km.Simulator(batch_size=256, seed=9138+k); sim.use_same_registers_as(c)
        address = rng.integers(0, len(words), 256, dtype=np.uint64)
        address[:4] = [0,1,len(words)-2,len(words)-1]
        original = rng.integers(0, 1 << brot, (256,J), dtype=np.uint64)
        sr = km.array(regs['selection']); sim.write_across_shots(sr, IV.to_bits(address,len(sr)))
        for j in range(J):
            sim.write_across_shots(km.array(regs[f'word_{j}']), IV.to_bits(original[:,j],brot))
        sim.do(c)
        assert np.array_equal(IV.from_bits(sim.read_across_shots(sr)), address)
        assert not sim.read_across_shots(anc).any(), 'Banked QROM left scratch'
        assert not sim.read_phase_flipped_across_shots().any(), 'Banked QROM left a sign'
        for j in range(J):
            out = IV.from_bits(sim.read_across_shots(km.array(regs[f'word_{j}'])))
            expected = original[:,j] ^ deltas[k,address.astype(int),j].astype(np.uint64)
            assert np.array_equal(out,expected), 'QROM does not implement arbitrary-target XOR'
        count += 256
    return dict(status='PASS', shots=count, arbitrary_output_words=True,
                selection_restored=True, scratch_clean=True, phase_clean=True)


def paired_dqi(source,candidate,shots=4096):
    from dqi import verify_submission_dqi as D
    spec=D.ProblemSpecDQI.benchmark_instance(num_shots=shots);tables=D.FieldTables(km.GF2Field(12))
    weights=D.optimal_dqi_weights(spec.m,spec.max_errors,spec.degree,spec.r)**2
    rng=np.random.default_rng(90815);counts=[0,0]
    for batch in range(shots//256):
        syndromes,mbuc,expected=D.sample_shots(spec,tables,rng,256,weights);outputs=[]
        for index,c in enumerate([source,candidate]):
            syn,record,anc=D.validate_registers(c,spec);sim=km.Simulator(batch_size=256,seed=602+batch);sim.use_same_registers_as(c)
            bits=D.to_bits(syndromes,12);sim.write_across_shots(km.array(syn),bits)
            sim.write_across_shots(km.array(record),D.to_bits(mbuc,12));sim.do(c)
            out=sim.read_across_shots(km.array(syn));junk=sim.read_across_shots(anc).any(axis=0);phase=sim.read_phase_flipped_across_shots()
            counts[index]+=int((junk|(out^bits).any(axis=0)|(phase^expected)).sum());outputs.append((out,junk,phase))
        assert all(np.array_equal(a,b) for a,b in zip(outputs[0],outputs[1])),'Exact compiler changed decoder behavior'
    return dict(status='PASS',paired_shots=shots,source_errors=counts[0],candidate_errors=counts[1])
