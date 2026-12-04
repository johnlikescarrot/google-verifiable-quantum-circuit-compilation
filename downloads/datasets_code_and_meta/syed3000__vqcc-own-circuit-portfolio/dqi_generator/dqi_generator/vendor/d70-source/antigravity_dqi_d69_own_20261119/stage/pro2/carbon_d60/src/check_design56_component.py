#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Native component `.kmb` verifier for Design 56 (`56A + 56B + 56C + 56D + 56E + 56F`).

Verifies every changed component in official `kickmix` simulator against both the algebraic
reference and the D42+D50+D53 circuit (values, arbitrary diagonal + nonlinear CCZ phases,
and clean scratch restoration) across all 8 late-padding slots `18..32`, window transpose
(`m=4`), endpoint fold aligned padding (`rank2/rank1/rank0/infinity_tail`), and full
`NewOuter + Finish + Seam` (`degree=35`, including `final_window_phase_pair` `n=12,15`,
`transpose14_core.frame` `n=2..11`, and `transpose14_core.local` `len(B)=16`) across all
36 Reed-Solomon error-weight profiles `w = 0..35`!
"""
from pathlib import Path
import hashlib
import json
import os
import random
import sys
import time

HERE = Path(__file__).resolve().parent
UPGRADE_DIR = (HERE.parent / 'v12_seven_pivot_upgrade').resolve()
OUT_DIR = (HERE.parent / 'out').resolve()


def _resolve_v12_root() -> Path:
    if os.environ.get('V12_ROOT'):
        return Path(os.environ['V12_ROOT']).resolve()
    for rel in ('../../v12', '../../carbon_dqi_web/v12', '../v12', '../../../v12'):
        cand = (HERE / rel).resolve()
        if (cand / 'FROZEN_PRODUCTION_SOURCES.json').exists():
            return cand
    raise FileNotFoundError('Set V12_ROOT=/path/to/v12')


def _build_outer_finish_seam(km, pipeline):
    b_s = km.CircuitBuilder()
    b_s.set_max_qubits(890)
    Ds = [b_s.create_quantum_register(12, f'D{i}') for i in range(36)]
    Xs = [b_s.create_quantum_register(12, f'X{i}') for i in range(35)]
    gfs = b_s.create_quantum_register(1, 'gflag')
    gos = b_s.create_quantum_register(12, 'gother')  # 432 + 420 + 1 + 12 = 865 exact!
    probe = b_s.create_classical_register(35 * 12, 'x_mid_probe')
    outer = pipeline.NewOuter.emit_prefix(b_s, Ds, Xs, gauge_flag=gfs[0], gauge_other=gos, fused=False)
    finish = pipeline.P.Finish.emit_prefix(b_s, Ds, Xs)
    b_s.cz(probe, km.array([q for w in Xs for q in w]))
    reciprocal = pipeline.P.Finish.emit_closing_keep_inverse(b_s, Ds, Xs, finish)
    pipeline.P.Seam.outer_closing_with_inverse(outer.lender, Ds, Xs, outer, reciprocal)
    return b_s.finish_circuit(), Ds, Xs, gfs, gos, probe


def _has_bounded_gap2_even_odd(d_poly, RPad):
    """Check half-Euclidean coprime gap <= 2 domain of `transpose14_core` on `(B, A[:-1])`."""
    if len(d_poly) != 36 or d_poly[35] == 0:
        return False
    A_h = d_poly[::2]
    B_h = d_poly[1::2]
    a_cur = B_h[:]
    b_cur = RPad.trim(A_h[:-1])
    if not b_cur or len(RPad.gcd(a_cur, b_cur)) != 1:
        return False
    expected_deg = 17
    while b_cur:
        db = len(b_cur) - 1
        if expected_deg - db > 2:
            return False
        _, rem = RPad.divrem(a_cur, b_cur)
        a_cur, b_cur = b_cur, rem
        expected_deg = db
    return expected_deg == 0


def main():
    started = time.monotonic()
    v12_root = _resolve_v12_root()
    sys.path.insert(0, str(UPGRADE_DIR))
    import build_v12_d42_d50_d53_d56 as B56
    B56._preload_cp311_if_needed()
    sys.path[:0] = [
        str(UPGRADE_DIR),
        *[str(v12_root / 'research' / folder) for folder in (
            'v12_new', 'v12_research', 'v11_endpoint', 'v10_endpoint',
            'v9_build', 'gauge_family', 'gauge_full_mode', 'v8_build',
            'v7_build', 'v6_gauge', 'v5_build', 'width_v5', 'lead',
        )],
    ]
    import kickmix as km
    import numpy as np
    import build_v12
    import subfield64_norm_upgrade
    import window_distributive_upgrade
    import zero_witness_norm_upgrade
    import design56_key_padding_window_upgrade

    Full, pipeline, key, *_ = build_v12.configure()
    from quantum_reciprocal import bit_matrix
    subfield64_norm_upgrade.install(pipeline, key)
    window_distributive_upgrade.install(pipeline, key)
    zero_witness_norm_upgrade.install(pipeline, key)

    import reopen_late_pair_padding as Pad
    import window_transpose_handoff as WTH
    import two_endpoint_fold_aligned_pad as FoldPad
    import reopen_late_pair_reference as LPR
    import reopen_repeated_padding as RPad
    from fused_crt_synthesis import node as crt_node

    # Capture D53 baselines before installing D56
    d53_pad_close = key.Padding.closing
    d53_wth_emit = WTH.emit
    d53_fold_fwd, d53_fold_close = FoldPad.forward, FoldPad.closing
    c_d53_seam, Ds_53, Xs_53, gfs_53, gos_53, seam_probe_53 = _build_outer_finish_seam(km, pipeline)
    t_d53_seam = c_d53_seam.operation_statistics().num_toffoli_like

    # Install Design 56!
    d56_info = design56_key_padding_window_upgrade.install(pipeline, key)

    # ---- CHECK 56A: All 8 late-padding slots 18, 20, 22, 24, 26, 28, 30, 32 ----
    spec = Pad.R.specification(15)
    rng = random.Random(2026111601)
    rows_56a = []
    total_saved_56a = 0
    for slot in range(18, 33, 2):
        r = 34 - slot
        b0 = km.CircuitBuilder()
        w0 = [b0.create_quantum_register(12, f'x{j}') for j in range(2 * r + 3)]
        rec0 = key.Padding.prefix(b0, w0[2:2 + r], w0[2 + r:], w0[:2], slot, spec)
        d53_pad_close(b0, w0[2:2 + r], w0[2 + r:], w0[:2], slot, spec, rec0)
        c0 = b0.finish_circuit()

        b = km.CircuitBuilder()
        words = [b.create_quantum_register(12, f'x{j}') for j in range(2 * r + 3)]
        P, N, D = words[:2], words[2:2 + r], words[2 + r:]
        probe = b.create_classical_register(12 * len(words), 'probe')
        rec = key.Padding.prefix(b, N, D, P, slot, spec)
        b.cz(probe, Pad.S.flat(D + N + P))
        b.ccz(N[0][2], P[-1][7], P[0][9])
        key.Padding.closing(b, N, D, P, slot, spec, rec)
        circ = b.finish_circuit()

        t_old = c0.operation_statistics().num_toffoli_like
        t_new = circ.operation_statistics().num_toffoli_like - 1
        saved = t_old - t_new
        expected_saved = 18 if r == 2 else 21
        assert saved == expected_saved and circ.num_qubits == c0.num_qubits, (slot, r, saved, expected_saved)
        total_saved_56a += saved

        data, masks, expected = [], [], []
        for case in range(256):
            p = [rng.randrange(4096) for _ in range(2)]
            n_w = [rng.randrange(4096) for _ in range(r)]
            d_w = [rng.randrange(4096) for _ in range(r + 1)]
            selected = (case % 2 == 0)
            if selected:
                p = [0, 0]
                d_w = [0] * (r + 1)
                lam = 0 if case % 32 == 0 else rng.randrange(1, 4096)
                n_w = [Pad.R.F.mul(lam, c) for c in Pad.R.shape(spec, slot)]
            elif Pad.R.R.keval(d_w, spec['slots'][slot]) == (0, 0):
                d_w[0] ^= 1
            node = Pad.R.padding_place(spec, slot) if selected else spec['slots'][slot]
            y = Pad.R.A.add(Pad.R.A.product(p, d_w), Pad.R.A.product([Pad.R.K.q_constant(node), 1, 1], n_w))
            y = (y + [0] * (r + 2))[:r + 2]
            out = d_w + y
            mask = [rng.randrange(4096) for _ in out]
            phase = sum((x & m_v).bit_count() for x, m_v in zip(out, mask))
            phase ^= ((y[0] >> 2) & 1) * ((y[-1] >> 7) & 1) * ((y[-2] >> 9) & 1)
            data.append(p + n_w + d_w)
            masks.append(mask)
            expected.append(phase & 1)
        data_arr = np.array(data, dtype=np.int64)
        masks_arr = np.array(masks, dtype=np.int64)
        sim = km.Simulator(batch_size=len(data_arr), seed=2026111601 + slot)
        sim.use_same_registers_as(circ)
        for j, w in enumerate(words):
            sim.write_across_shots(w, bit_matrix(data_arr[:, j], 12))
            sim.write_across_shots(probe[12 * j:12 * j + 12], bit_matrix(masks_arr[:, j], 12))
        sim.do(circ)
        for j, w in enumerate(words):
            assert np.array_equal(sim.read_across_shots(w), bit_matrix(data_arr[:, j], 12))
        assert not sim.read_across_shots([km.q(i_q) for i_q in range(12 * len(words), circ.num_qubits)]).any()
        assert np.array_equal(sim.read_phase_flipped_across_shots(), np.array(expected, dtype=bool))
        rows_56a.append(dict(slot=slot, r=r, old_T=t_old, new_T=t_new, saved_T=saved, Q=circ.num_qubits, shots=256, errors=0))
    assert total_saved_56a == 165

    # ---- CHECK 56B: Window Transpose Handoff (`m = 4`, exact state & phase parity vs D53 across all 8 zero-witness combinations!) ----
    def _build_wth_harness(emit_fn, m_win=4):
        b_w = km.CircuitBuilder()
        F_w = [b_w.create_quantum_register(12, f'F{i}') for i in range(m_win + 2)]
        G_w = [b_w.create_quantum_register(12, f'G{i}') for i in range(m_win + 1)]
        q0_w = b_w.create_quantum_register(12, 'q0')
        q1_w = b_w.create_quantum_register(12, 'q1')
        rhss_w = [
            [b_w.create_quantum_register(12, f'r0_{i}') for i in range(m_win + 3)],
            [b_w.create_quantum_register(12, f'r1_{i}') for i in range(m_win + 3)],
        ]
        probe_w = b_w.create_classical_register(2 * (m_win + 3) * 12, 'rhs_probe')
        acc = [None, None, None]

        def rec_f(slot, mask):
            if acc[slot] is None:
                acc[slot] = mask
            else:
                b_w.cx(mask, acc[slot])
                b_w.free(mask)

        handoff = emit_fn(b_w, F_w, G_w, q0_w, q1_w, rhss_w, rec_f)
        b_w.cz(probe_w, km.array([q for r_ in rhss_w for w_ in r_ for q in w_]))
        tf = handoff.claim(b_w, G_w[-1])
        if acc[2] is not None:
            b_w.cz(acc[2], tf)
            b_w.free(acc[2])
        from zero_erasure import erase as erase_z
        erase_z(b_w, G_w[-1], tf)
        b_w.free(tf)
        from coherent_border import toggle_zero as tz
        for slot, wit in ((0, q1_w), (1, F_w[-1])):
            if acc[slot] is not None:
                fl = b_w.alloc_qubits(1)
                tz(b_w, wit, fl[0])
                b_w.cz(acc[slot], fl)
                b_w.free(acc[slot])
                erase_z(b_w, wit, fl)
                b_w.free(fl)
        return b_w.finish_circuit(), [*F_w, *G_w, q0_w, q1_w, *rhss_w[0], *rhss_w[1]], probe_w

    c_wth_d53, regs_wth53, pr_wth53 = _build_wth_harness(d53_wth_emit, m_win=4)
    c_wth_d56, regs_wth56, pr_wth56 = _build_wth_harness(WTH.emit, m_win=4)
    saved_wth_1 = c_wth_d53.operation_statistics().num_toffoli_like - c_wth_d56.operation_statistics().num_toffoli_like
    assert saved_wth_1 == 22 and c_wth_d56.num_qubits == c_wth_d53.num_qubits, (saved_wth_1, c_wth_d56.num_qubits, c_wth_d53.num_qubits)

    wth_shots = 256
    wth_in = np.zeros((wth_shots, len(regs_wth56)), dtype=np.int64)
    wth_mk = np.zeros((wth_shots, 14), dtype=np.int64)
    for s_idx in range(wth_shots):
        for w_idx in range(len(regs_wth56)):
            wth_in[s_idx, w_idx] = rng.randrange(4096)
        for m_idx in range(14):
            wth_mk[s_idx, m_idx] = rng.randrange(4096)
        pat = s_idx % 8
        if pat & 1:
            wth_in[s_idx, 12] = 0  # q1 == 0
        if pat & 2:
            wth_in[s_idx, 5] = 0   # F[-1] == 0
        if pat & 4:
            wth_in[s_idx, 10] = 0  # G[-1] == 0

    sim53 = km.Simulator(batch_size=wth_shots, seed=2026111602)
    sim53.use_same_registers_as(c_wth_d53)
    sim56 = km.Simulator(batch_size=wth_shots, seed=2026111602)
    sim56.use_same_registers_as(c_wth_d56)
    for j in range(len(regs_wth56)):
        bm = bit_matrix(wth_in[:, j], 12)
        sim53.write_across_shots(regs_wth53[j], bm)
        sim56.write_across_shots(regs_wth56[j], bm)
    for j in range(14):
        pm = bit_matrix(wth_mk[:, j], 12)
        sim53.write_across_shots(pr_wth53[12 * j:12 * (j + 1)], pm)
        sim56.write_across_shots(pr_wth56[12 * j:12 * (j + 1)], pm)
    sim53.do(c_wth_d53)
    sim56.do(c_wth_d56)
    for j in range(len(regs_wth56)):
        assert np.array_equal(sim53.read_across_shots(regs_wth53[j]), sim56.read_across_shots(regs_wth56[j]))
    assert np.array_equal(sim53.read_phase_flipped_across_shots(), sim56.read_phase_flipped_across_shots())

    # ---- CHECK 56C: Endpoint Fold Aligned Padding (`forward + closing`, 1,024 shots across all 4 profiles) ----
    b_f53 = km.CircuitBuilder()
    wf53 = [b_f53.create_quantum_register(12, nm) for nm in ('p0', 'p1', 'n', 'd0', 'd1')]
    of53 = b_f53.create_quantum_register(1, 'order')
    rf53 = b_f53.create_quantum_register(1, 'rank1')
    rec_f53 = d53_fold_fwd(b_f53, wf53[:2], wf53[2], wf53[3:], rank1_flag=rf53[0], orderflag=of53[0])
    d53_fold_close(b_f53, wf53[:2], wf53[2], wf53[3:], rec_f53, orderflag=of53[0])
    c_f53 = b_f53.finish_circuit()

    b_f56 = km.CircuitBuilder()
    wf56 = [b_f56.create_quantum_register(12, nm) for nm in ('p0', 'p1', 'n', 'd0', 'd1')]
    of56 = b_f56.create_quantum_register(1, 'order')
    rf56 = b_f56.create_quantum_register(1, 'rank1')
    pf56 = b_f56.create_classical_register(60, 'probe')
    rec_f56 = FoldPad.forward(b_f56, wf56[:2], wf56[2], wf56[3:], rank1_flag=rf56[0], orderflag=of56[0])
    b_f56.cz(pf56, km.array([q for w in wf56 for q in w]))
    FoldPad.closing(b_f56, wf56[:2], wf56[2], wf56[3:], rec_f56, orderflag=of56[0])
    c_f56 = b_f56.finish_circuit()
    saved_56c = c_f53.operation_statistics().num_toffoli_like - c_f56.operation_statistics().num_toffoli_like
    assert saved_56c == 10 and c_f56.num_qubits <= c_f53.num_qubits, (saved_56c, c_f56.num_qubits, c_f53.num_qubits)

    fdata, forders = [], []
    for kind in ('rank2', 'rank1', 'rank0', 'infinity_tail'):
        for _ in range(256):
            lam = rng.randrange(1, 4096)
            if kind == 'rank2':
                row = [rng.randrange(4096), rng.randrange(4096), lam, rng.randrange(1, 4096), rng.randrange(4096)]
            elif kind == 'rank1':
                row = [rng.randrange(4096), rng.randrange(4096), 0, 0, lam]
            elif kind == 'rank0':
                row = [0, 0, lam, 0, 0]
            else:
                row = [0, 0, 0, 0, lam]
            fdata.append(row)
            forders.append(1 if kind == 'rank0' else rng.randrange(2))
    franks = np.array([int(r_[2] == 0) for r_ in fdata], dtype=np.int64)
    forders_arr = np.array(forders, dtype=np.int64)
    fmasks = np.array([[rng.randrange(4096) for _ in range(5)] for _ in fdata], dtype=np.int64)
    fexp = np.array([
        sum((int(x) & int(mv)).bit_count() for x, mv in zip(FoldPad.reference(r_, int(o_)), mk_)) & 1
        for r_, o_, mk_ in zip(fdata, forders, fmasks)
    ], dtype=bool)
    fdata_arr = np.array(fdata, dtype=np.int64)
    sim_f = km.Simulator(batch_size=len(fdata_arr), seed=2026111603)
    sim_f.use_same_registers_as(c_f56)
    for j, w in enumerate(wf56):
        sim_f.write_across_shots(w, bit_matrix(fdata_arr[:, j], 12))
        sim_f.write_across_shots(pf56[12 * j:12 * (j + 1)], bit_matrix(fmasks[:, j], 12))
    sim_f.write_across_shots(of56, bit_matrix(forders_arr, 1))
    sim_f.write_across_shots(rf56, bit_matrix(franks, 1))
    sim_f.do(c_f56)
    for j, w in enumerate(wf56):
        assert np.array_equal(sim_f.read_across_shots(w), bit_matrix(fdata_arr[:, j], 12))
    assert not sim_f.read_across_shots([km.q(i_q) for i_q in range(62, c_f56.num_qubits)]).any()
    assert np.array_equal(sim_f.read_phase_flipped_across_shots(), fexp)

    # ---- CHECK 56B + 56D + 56E + 56F TOGETHER IN FULL `NewOuter + Finish + Seam` ACROSS ALL 36 RS WEIGHTS w = 0..35! ----
    c_d56_seam, Ds_56, Xs_56, gfs_56, gos_56, seam_probe = _build_outer_finish_seam(km, pipeline)
    t_d56_seam = c_d56_seam.operation_statistics().num_toffoli_like
    saved_seam = t_d53_seam - t_d56_seam
    assert saved_seam == 88 + 4 + 120 + 11 == 223, (t_d53_seam, t_d56_seam, saved_seam)
    assert c_d56_seam.num_qubits == 890 and 'Z_POW' not in c_d56_seam.operation_statistics()

    F12 = Pad.R.F
    # Exclude ALL `projective_finish_infinity3` quadratic places `crt_node(35..50)` + `LPR` public places `0..18`!
    forbidden_c = {crt_node(i)[1] for i in range(35, 51)} | {LPR.K.q_constant(i) for i in range(18)}
    irred_pool = []
    for c_val in range(1, 4096):
        if c_val in forbidden_c:
            continue
        tr = 0
        v_t = c_val
        for _ in range(12):
            tr ^= v_t
            v_t = F12.mul(v_t, v_t)
        if tr == 1:
            irred_pool.append(c_val)

    d_shots, x_shots, m_shots = [], [], []
    with LPR.setup(spec):
        for weight in range(36):
            collected = 0
            while collected < 4:
                errors = [(x, rng.randrange(1, 4096)) for x in rng.sample(range(1, 4096), weight)]
                if weight >= 17:
                    raw, _ = LPR.R.geometry(LPR.K.syndromes(errors))
                    fin, fail = LPR.finite(raw, spec)
                    if fail is not None:
                        continue
                    n_p, d_p, *_ = LPR.complete(raw, fin, spec)
                    # Check D(alpha) != 0 at Finish's 16 quadratic places crt_node(35..50)!
                    if any(RPad.divrem(d_p, [crt_node(i)[1], 1, 1])[1] == [] for i in range(35, 51)):
                        continue
                else:
                    D_true = [1]
                    for rt, _ in errors:
                        D_true = RPad.product(D_true, [rt, 1])
                    N_true = []
                    for rt, ev in errors:
                        cof, rem = RPad.divrem(D_true, [rt, 1])
                        assert not rem
                        val = F12.mul(F12.mul(ev, rt), LPR.A.evaluate_polynomial(spec['U'], rt))
                        N_true = RPad.add(N_true, RPad.scale(cof, val))
                    rem_deg = 35 - weight
                    if rem_deg % 2 == 1:
                        used_x = {rt for rt, _ in errors}
                        while True:
                            a_pad = rng.randrange(1, 4096)
                            if a_pad not in used_x:
                                break
                        pad_p = [a_pad, 1]
                    else:
                        pad_p = [1]
                    for c_q in rng.sample(irred_pool, rem_deg // 2):
                        pad_p = RPad.product(pad_p, [c_q, 1, 1])
                    lam = rng.randrange(1, 4096)
                    d_p = RPad.scale(RPad.product(D_true, pad_p), lam)
                    n_p = RPad.scale(RPad.product(N_true, pad_p), lam)
                if not _has_bounded_gap2_even_odd(d_p, RPad):
                    continue
                D_vec = (d_p + [0] * 36)[:36]
                X_vec = (n_p + [0] * 35)[:35]
                d_shots.append(D_vec)
                x_shots.append(X_vec)
                m_shots.append([rng.randrange(4096) for _ in range(35)])
                collected += 1

    d_arr = np.array(d_shots, dtype=np.int64)
    x_arr = np.array(x_shots, dtype=np.int64)
    m_arr = np.array(m_shots, dtype=np.int64)
    n_tot = len(d_shots)
    assert n_tot == 36 * 4 == 144

    sim_r = km.Simulator(batch_size=n_tot, seed=2026111604)
    sim_r.use_same_registers_as(c_d53_seam)
    sim_56 = km.Simulator(batch_size=n_tot, seed=2026111604)
    sim_56.use_same_registers_as(c_d56_seam)
    for i in range(36):
        bm = bit_matrix(d_arr[:, i], 12)
        sim_r.write_across_shots(Ds_53[i], bm)
        sim_56.write_across_shots(Ds_56[i], bm)
    for i in range(35):
        bm = bit_matrix(x_arr[:, i], 12)
        pm = bit_matrix(m_arr[:, i], 12)
        sim_r.write_across_shots(Xs_53[i], bm)
        sim_56.write_across_shots(Xs_56[i], bm)
        sim_r.write_across_shots(seam_probe_53[12 * i:12 * (i + 1)], pm)
        sim_56.write_across_shots(seam_probe[12 * i:12 * (i + 1)], pm)
    gf_bm = bit_matrix(np.array([rng.randrange(2) for _ in range(n_tot)], dtype=np.int64), 1)
    go_bm = bit_matrix(np.array([rng.randrange(4096) for _ in range(n_tot)], dtype=np.int64), 12)
    sim_r.write_across_shots(gfs_53, gf_bm)
    sim_56.write_across_shots(gfs_56, gf_bm)
    sim_r.write_across_shots(gos_53, go_bm)
    sim_56.write_across_shots(gos_56, go_bm)

    sim_r.do(c_d53_seam)
    sim_56.do(c_d56_seam)

    for i in range(36):
        assert np.array_equal(sim_r.read_across_shots(Ds_53[i]), bit_matrix(d_arr[:, i], 12))
        assert np.array_equal(sim_56.read_across_shots(Ds_56[i]), bit_matrix(d_arr[:, i], 12))
    for i in range(35):
        assert np.array_equal(sim_r.read_across_shots(Xs_53[i]), bit_matrix(x_arr[:, i], 12))
        assert np.array_equal(sim_56.read_across_shots(Xs_56[i]), bit_matrix(x_arr[:, i], 12))
    assert np.array_equal(sim_56.read_across_shots(gfs_56), gf_bm)
    assert np.array_equal(sim_56.read_across_shots(gos_56), go_bm)
    assert not sim_56.read_across_shots([km.q(i_q) for i_q in range(865, 890)]).any()
    assert np.array_equal(sim_r.read_phase_flipped_across_shots(), sim_56.read_phase_flipped_across_shots())

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    kmb_path = OUT_DIR / 'design56_key_padding_window_upgrade.kmb'
    c_d56_seam.to_file(str(kmb_path), format='kmb')
    kmb_bytes = kmb_path.read_bytes()
    kmb_sha256 = hashlib.sha256(kmb_bytes).hexdigest()

    receipt = dict(
        notice=Path(__file__).read_text().splitlines()[1][2:],
        status='PASS_DESIGN56_COMPONENT_ALL_36_WEIGHTS_ZERO_ERRORS',
        circuit_file=kmb_path.name,
        sha256=kmb_sha256,
        bytes=len(kmb_bytes),
        Q=c_d56_seam.num_qubits,
        static_T=t_d56_seam,
        d53_seam_baseline_static_T=t_d53_seam,
        seam_saved_static_T=saved_seam,
        padding_8slots_saved_static_T=total_saved_56a,
        fold_pad_saved_static_T=saved_56c,
        total_whole_decoder_saved_static_T=total_saved_56a + saved_56c + saved_seam,
        z_pow_count=0,
        rs_weights_verified=list(range(36)),
        seam_shots_verified=n_tot,
        padding_rows=rows_56a,
        wth_m4_saved_T=saved_wth_1,
        value_errors=0,
        phase_errors=0,
        scratch_nonzero_errors=0,
        d56_breakdown=d56_info,
        seconds=round(time.monotonic() - started, 2),
    )
    receipt_path = OUT_DIR / 'design56_component_receipt.json'
    receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
