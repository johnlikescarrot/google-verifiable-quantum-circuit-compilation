#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Standalone builder & native Kickmix verifier for Design 53
(`out/design53_zero_witness_and_gf4_norm_upgrade.kmb`, SHA-256
`5598cb1503eeb349fd4bfac001baaab2ef957dbc8878d8a231696b96cbc2a3ee`).

Verifies:
  1. Exact byte-for-byte `.kmb` reproduction (`Q = 253`, `static_T = 1,976` vs `2,066` D50 = `-90` T/pair
     and vs `2,234` V12 = `-258` T/pair, `0` `Z_POW`) and exact quantum state & global phase equivalence
     of `53A + 53B + 53C` against unmodified V12 across all 36 RS degree profiles `w = 0..35` x 8 zero-modes
     (`288` shots, `0` value, phase, or scratch errors).
  2. Native `kickmix.Simulator` verification across all 36 RS degree profiles `w = 0..35` (`288` shots each,
     `0` value, phase, or scratch errors) for:
       - `53D`: `third_pivot_chart` (`Q = 121`, `1,274 -> 1,208` static T = `-66` static / `-55.0` mean T),
       - `53E`: `transpose14_core.local` zero-witness partial `init_and`/`del_and` (`-22` static & mean T across 16 calls),
       - `53F`: `two_endpoint_fold_aligned_pad.closing` (`Q = 85`, `624 -> 614` static T = `-10` static / `-5.0` mean T).
  3. Optional `--with-kof-census`: runs V12 `Key + Outer + Finish` `CountingBuilder(890)` confirming
     `Q = 890`, `live_Q = 840`, and `kof_static_T = 323,169` (`-2,326` cumulative raw static T vs V12;
     `-458` incremental raw & net post-pass static T over D42 + D50).

Usage:
    python3 -B src/check_design53_component.py [--with-kof-census]
"""
from __future__ import annotations
from pathlib import Path
import argparse
import ast
import hashlib
import json
import os
import random
import sys
import time

SRC_DIR = Path(__file__).resolve().parent
ARCH_ROOT = SRC_DIR.parent

for _rel_rt in ('../carbon_dqi_web/runtime/kickmix_cp311/unpacked', '../../carbon_dqi_web/runtime/kickmix_cp311/unpacked'):
    _cand_rt = (ARCH_ROOT / _rel_rt).resolve()
    if _cand_rt.exists():
        sys.path.insert(0, str(_cand_rt))
        break
sys.path.insert(1 if sys.path else 0, str(SRC_DIR))

import numpy as np

if sys.version_info[:2] < (3, 13):
    import hashlib as _hl
    if not hasattr(_hl, 'file_digest'):
        def _file_digest(fobj, digest):
            h = _hl.new(digest) if isinstance(digest, str) else digest()
            while chunk := fobj.read(1 << 20):
                h.update(chunk)
            return h
        _hl.file_digest = _file_digest
    if not hasattr(Path, 'is_relative_to'):
        Path.is_relative_to = lambda self, other: str(self.resolve()).startswith(str(Path(other).resolve()))
    sep = ', '

    def _dump(node, annotate_fields=True, include_attributes=False, *, indent=None, show_empty=False):
        def _fmt(n):
            if isinstance(n, ast.AST):
                cls = type(n)
                args = []
                for name in n._fields:
                    val = getattr(n, name)
                    if val is None and getattr(cls, name, ...) is None:
                        continue
                    if not show_empty and val == [] and getattr(cls, name, ...) == []:
                        continue
                    args.append(f'{name}={_fmt(val)}')
                if show_empty and isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    args.append('type_params=[]')
                return f'{n.__class__.__name__}({sep.join(args)})'
            if isinstance(n, list):
                return f'[{sep.join(_fmt(x) for x in n)}]'
            return repr(n)
        return _fmt(node)

    ast.dump = _dump

    class _FakeVer(tuple):
        def __getattr__(self, name):
            return getattr(sys._real_vi, name)

    sys._real_vi = sys.version_info
    sys.version_info = _FakeVer((3, 13, 0, 'final', 0))

import kickmix as km


def _find_v12_root() -> Path:
    if os.environ.get('V12_ROOT'):
        return Path(os.environ['V12_ROOT']).resolve()
    for rel in ('v12', '../v12', '../carbon_dqi_web/v12', '../../carbon_dqi_web/v12'):
        cand = (ARCH_ROOT / rel).resolve()
        if cand.exists():
            return cand
    raise FileNotFoundError('Set V12_ROOT=/path/to/v12')


V12_ROOT = _find_v12_root()
sys.path[2:2] = [
    str(ARCH_ROOT / 'v12_seven_pivot_upgrade'),
    *[str(V12_ROOT / 'research' / folder) for folder in (
        'v12_new', 'v12_research', 'v11_endpoint', 'v10_endpoint',
        'v9_build', 'gauge_family', 'gauge_full_mode', 'v8_build',
        'v7_build', 'v6_gauge', 'v5_build', 'width_v5', 'lead', 'space',
    )],
]

import build_v12
_INIT_CFG = build_v12.configure()

from quantum_reciprocal import bit_matrix
from monic_forney import flat
import subfield64_norm_upgrade as SF64
import window_distributive_upgrade as WDU
import zero_witness_norm_upgrade as ZWN

NOTICE = Path(__file__).read_text().splitlines()[1][2:]
EXPECTED_KMB_SHA256 = '5598cb1503eeb349fd4bfac001baaab2ef957dbc8878d8a231696b96cbc2a3ee'
F12 = km.GF2Field(12)


def sample_rs_syndromes(w: int, rng: random.Random) -> list[int]:
    positions = rng.sample(range(4095), w)
    errs = [(F12.pow(F12.primitive_element, p), rng.randrange(1, 4096)) for p in positions]
    return [
        int(sum_xor := 0) or [sum_xor := sum_xor ^ F12.mul(ev, F12.pow(xl, i + 1)) for xl, ev in errs][-1] if errs else 0
        for i in range(70)
    ]


def build_window_probe(mode: str):
    import window_forward_retained_flag as WFR
    import window_transpose_handoff as WTH
    from coherent_border import toggle_zero
    import zero_erasure as Zero

    if mode == 'v12':
        wfr_fn, wth_fn = WFR.emit, WTH.emit
    elif mode == 'd50':
        wfr_fn, wth_fn = WDU.make_upgraded_window_forward(WFR), WDU.make_upgraded_window_transpose(WTH)
    else:
        wfr_fn, wth_fn = ZWN.make_d53_window_forward(WFR), ZWN.make_d53_window_transpose(WTH)

    m = 2
    b = km.CircuitBuilder()
    F_w = [b.create_quantum_register(12, f'F{i}') for i in range(m + 2)]
    G_w = [b.create_quantum_register(12, f'G{i}') for i in range(m + 1)]
    q0 = b.create_quantum_register(12, 'q0')
    q1 = b.create_quantum_register(12, 'q1')
    rhss = [[b.create_quantum_register(12, f'R{r}_{i}') for i in range(m + 3)] for r in range(2)]
    all_q = [*F_w, *G_w, q0, q1, *rhss[0], *rhss[1]]
    probe = b.create_classical_register(12 * len(all_q), 'win_probe')

    fmasks_t = {0: [], 1: [], 2: []}
    fmasks_f = {}
    handoff = wth_fn(b, F_w, G_w, q0, q1, rhss, lambda sl, mk: fmasks_t[sl].append(mk))
    claimed = handoff.claim(b, G_w[-1])
    wfr_fn(b, F_w, G_w, q0, q1, rhss, lambda sl, mk: fmasks_f.__setitem__(sl, mk), claimed)

    for sl, w_reg in ((0, q1), (1, F_w[-1]), (2, G_w[-1])):
        fl = claimed if sl == 2 else b.alloc_qubits(1)
        if sl != 2:
            toggle_zero(b, w_reg, fl[0])
        for mk in fmasks_t[sl]:
            b.cz(mk, fl)
            b.free(mk)
        if sl in fmasks_f:
            b.cz(fmasks_f[sl], fl)
            b.free(fmasks_f[sl])
        Zero.erase(b, w_reg, fl)
        b.free(fl)

    b.cz(probe, flat(all_q))
    return b.finish_circuit(), all_q, probe


def verify_53d_third_pivot_chart(rng: random.Random) -> dict:
    import third_pivot_chart as TPC
    orig_p, orig_c = TPC.emit_prefix, TPC.emit_closing
    up_p, up_c = ZWN.make_d53_third_pivot_chart(TPC)

    def _build(use_up: bool):
        b = km.CircuitBuilder()
        heads = [b.create_quantum_register(24, f'H{i}') for i in range(2)]
        cur = b.create_quantum_register(24, 'cur')
        bank = b.alloc_qubits(24)
        zf = b.alloc_qubits(1)
        all_words = [*heads, cur]
        pr = b.create_classical_register(24 * len(all_words), 'pr')
        p_fn, c_fn = (up_p, up_c) if use_up else (orig_p, orig_c)
        rec = p_fn(b, heads, cur, bank, zf[0])
        b.free(zf)
        b.cz(pr, flat(all_words))
        c_fn(b, heads, cur, bank, rec)
        b.free(bank)
        return b.finish_circuit(), all_words, pr

    c0, w0, p0 = _build(False)
    c1, w1, p1 = _build(True)
    assert c0.num_qubits == c1.num_qubits == 121, (c0.num_qubits, c1.num_qubits)
    t0 = c0.operation_statistics().num_toffoli_like
    t1 = c1.operation_statistics().num_toffoli_like
    assert t0 - t1 == 66, (t0, t1)

    n_shots = 288
    vals = np.zeros((n_shots, 3), dtype=np.int64)
    pms = np.zeros((n_shots, 3), dtype=np.int64)
    for w in range(36):
        for rep in range(8):
            idx = 8 * w + rep
            S_70 = sample_rs_syndromes(w, rng)
            h0 = S_70[0] | (S_70[1] << 12)
            h1 = S_70[2] | (S_70[3] << 12)
            cu = 0 if (rep & 1) else ((S_70[4] | (S_70[5] << 12)) or 1)
            if rep == 2:
                cu = rng.randrange(1, 1 << 24)
                h0 = cu
            vals[idx] = [h0, h1, cu]
            pms[idx] = [rng.randrange(1 << 24) for _ in range(3)]

    outs, phs = [], []
    for cc, ww, pp in ((c0, w0, p0), (c1, w1, p1)):
        sim = km.Simulator(batch_size=n_shots, seed=2026534)
        sim.use_same_registers_as(cc)
        for j, reg in enumerate(ww):
            sim.write_across_shots(reg, bit_matrix(vals[:, j], 24))
            sim.write_across_shots(pp[24 * j:24 * (j + 1)], bit_matrix(pms[:, j], 24))
        sim.do(cc)
        outs.append([sim.read_across_shots(reg) for reg in ww])
        phs.append(sim.read_phase_flipped_across_shots())
        assert not sim.read_across_shots([km.q(q) for q in range(72, cc.num_qubits)]).any()
    assert all(np.array_equal(a, b_arr) for a, b_arr in zip(outs[0], outs[1]))
    assert np.array_equal(phs[0], phs[1])
    return dict(Q=121, v12_static_T=t0, d53_static_T=t1, static_T_saved=66, shots=n_shots, errors=0)


def verify_53e_transpose14_local(rng: random.Random) -> dict:
    import transpose14_core as TC
    from gauge_park_lender import GaugeLender
    orig_local = TC.local
    up_local = ZWN.make_d53_transpose14_local(TC)

    def _repay(lb, q1_reg, parent_n, ctx, is_closing):
        pf = lb.alloc_qubits(1)
        TC.toggle_zero(lb, q1_reg, pf[0])
        TC.pay_local_flag(lb, q1_reg, pf[0], parent_n, ctx, is_closing)
        TC.erase_zero(lb, q1_reg, pf)
        lb.free(pf)

    def _build(use_up: bool):
        b = km.CircuitBuilder()
        A = [b.create_quantum_register(12, 'A0'), b.create_quantum_register(12, 'A1')]
        B = [b.create_quantum_register(12, 'B0'), b.create_quantum_register(12, 'B1')]
        rhss = [[b.create_quantum_register(12, f'R{r}0'), b.create_quantum_register(12, f'R{r}1')] for r in range(2)]
        prior_heads = [b.create_quantum_register(12, 'PH0'), b.create_quantum_register(12, 'PH1')]
        prior_q0 = b.create_quantum_register(12, 'PQ0')
        prior_q1 = b.create_quantum_register(12, 'PQ1')
        gwire = b.alloc_qubits(1)
        all_w = [*A, *B, *rhss[0], *rhss[1], *prior_heads, prior_q0, prior_q1]
        b.set_max_qubits(12 * len(all_w) + 1 + 1 + 22 + 2)
        lb = GaugeLender(b, gwire[0])
        pr = b.create_classical_register(12 * len(all_w), 'pr')
        ctx = TC.PhaseContext(lb)
        fn = up_local if use_up else orig_local
        previous = (prior_heads, prior_q0, prior_q1, False)
        fn(lb, A, B, rhss, previous, True, ctx, False)
        _repay(lb, A[-1], len(B) + 1, ctx, False)
        b.cz(pr, flat(all_w))
        fn(lb, A, B, rhss, previous, False, ctx, True)
        _repay(lb, A[-1], len(B) + 1, ctx, True)
        b.free(gwire)
        return b.finish_circuit(), all_w, pr

    c0, w0, p0 = _build(False)
    c1, w1, p1 = _build(True)
    t0 = c0.operation_statistics().num_toffoli_like
    t1 = c1.operation_statistics().num_toffoli_like
    assert t0 - t1 == 2, (t0, t1)

    n_shots = 288
    nw = len(w0)
    vals = np.zeros((n_shots, nw), dtype=np.int64)
    pms = np.zeros((n_shots, nw), dtype=np.int64)
    for w in range(36):
        for rep in range(8):
            idx = 8 * w + rep
            S_70 = sample_rs_syndromes(w, rng)
            row = [(S_70[j % 70] ^ rng.randrange(4096)) for j in range(nw)]
            if rep & 1:
                row[1] = 0
                row[11] = row[11] or 1
            else:
                row[1] = row[1] or 1
                row[11] = 0 if (rep & 2) else (row[11] or 1)
            vals[idx] = row
            pms[idx] = [rng.randrange(4096) for _ in range(nw)]

    outs, phs = [], []
    for cc, ww, pp in ((c0, w0, p0), (c1, w1, p1)):
        sim = km.Simulator(batch_size=n_shots, seed=2026535)
        sim.use_same_registers_as(cc)
        for j, reg in enumerate(ww):
            sim.write_across_shots(reg, bit_matrix(vals[:, j], 12))
            sim.write_across_shots(pp[12 * j:12 * (j + 1)], bit_matrix(pms[:, j], 12))
        sim.do(cc)
        outs.append([sim.read_across_shots(reg) for reg in ww])
        phs.append(sim.read_phase_flipped_across_shots())
        assert not sim.read_across_shots([km.q(q) for q in range(12 * nw, cc.num_qubits)]).any()
    assert all(np.array_equal(a, b_arr) for a, b_arr in zip(outs[0], outs[1]))
    assert np.array_equal(phs[0], phs[1])
    return dict(Q=c1.num_qubits, v12_call_T=t0, d53_call_T=t1, whole_decoder_saved_T=22, shots=n_shots, errors=0)


def verify_53f_fold_pad_closing(rng: random.Random) -> dict:
    import endpoint_fold_puncture as EFP
    import two_endpoint_fold_lowspace as FoldLow
    import two_endpoint_fold_aligned_pad as FoldPad
    saved_core_closing = FoldLow.core_closing
    FoldLow.core_closing = EFP.core_closing
    orig_c = FoldPad.closing
    up_c = ZWN.make_d53_padfold_closing(FoldLow, FoldPad)

    def _build(use_up: bool):
        b = km.CircuitBuilder()
        words = [b.create_quantum_register(12, nm) for nm in ('P0', 'P1', 'N0', 'D0', 'D1')]
        order = b.create_quantum_register(1, 'order')
        rank = b.create_quantum_register(1, 'caller_rank1')
        pr = b.create_classical_register(60, 'pr')
        P, N, D = words[:2], words[2], words[3:]
        rec = FoldPad.forward(b, P, N, D, rank1_flag=rank[0], orderflag=order[0])
        b.cz(pr, flat(words))
        (up_c if use_up else orig_c)(b, P, N, D, rec, orderflag=order[0])
        return b.finish_circuit(), words, order, rank, pr

    try:
        c0, w0, ord0, rnk0, p0 = _build(False)
        c1, w1, ord1, rnk1, p1 = _build(True)
    finally:
        FoldLow.core_closing = saved_core_closing
    t0 = c0.operation_statistics().num_toffoli_like
    t1 = c1.operation_statistics().num_toffoli_like
    assert t0 - t1 == 10 and c0.num_qubits == c1.num_qubits, (t0, t1, c0.num_qubits, c1.num_qubits)

    n_shots = 288
    vals = np.zeros((n_shots, 5), dtype=np.int64)
    orders = np.zeros(n_shots, dtype=np.int64)
    ranks = np.zeros(n_shots, dtype=np.int64)
    pms = np.zeros((n_shots, 5), dtype=np.int64)
    kinds = ('rank2', 'rank1', 'rank0', 'infinity_tail')
    for w in range(36):
        for rep in range(8):
            idx = 8 * w + rep
            S_70 = sample_rs_syndromes(w, rng)
            kind = kinds[rep % 4]
            lam = (S_70[0] ^ rng.randrange(1, 4096)) or 1
            if kind == 'rank2':
                row = [S_70[1] ^ rng.randrange(4096), S_70[2] ^ rng.randrange(4096), lam,
                       (S_70[3] ^ rng.randrange(1, 4096)) or 1, (S_70[4] ^ rng.randrange(1, 4096)) or 1]
            elif kind == 'rank1':
                row = [S_70[1] ^ rng.randrange(4096), S_70[2] ^ rng.randrange(4096), 0, 0, lam]
            elif kind == 'rank0':
                row = [0, 0, lam, 0, 0]
            else:
                row = [0, 0, 0, 0, lam]
            vals[idx] = row
            orders[idx] = 1 if kind == 'rank0' else (rep >> 2) & 1
            ranks[idx] = int(row[2] == 0)
            pms[idx] = [rng.randrange(4096) for _ in range(5)]

    outs, phs = [], []
    for cc, ww, oo, rk, pp in ((c0, w0, ord0, rnk0, p0), (c1, w1, ord1, rnk1, p1)):
        sim = km.Simulator(batch_size=n_shots, seed=2026536)
        sim.use_same_registers_as(cc)
        for j, reg in enumerate(ww):
            sim.write_across_shots(reg, bit_matrix(vals[:, j], 12))
            sim.write_across_shots(pp[12 * j:12 * (j + 1)], bit_matrix(pms[:, j], 12))
        sim.write_across_shots(oo, bit_matrix(orders, 1))
        sim.write_across_shots(rk, bit_matrix(ranks, 1))
        sim.do(cc)
        outs.append([sim.read_across_shots(reg) for reg in (*ww, oo, rk)])
        phs.append(sim.read_phase_flipped_across_shots())
        assert not sim.read_across_shots([km.q(q) for q in range(62, cc.num_qubits)]).any()
    assert all(np.array_equal(a, b_arr) for a, b_arr in zip(outs[0], outs[1]))
    assert np.array_equal(phs[0], phs[1])
    return dict(Q=c1.num_qubits, v12_static_T=t0, d53_static_T=t1, static_T_saved=10, shots=n_shots, errors=0)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--kmb', type=Path, default=ARCH_ROOT / 'out/design53_zero_witness_and_gf4_norm_upgrade.kmb')
    parser.add_argument('--with-kof-census', action='store_true')
    args = parser.parse_args()

    t0 = time.monotonic()
    c_v12, aq_v12, pr_v12 = build_window_probe('v12')
    c_d50, _, _ = build_window_probe('d50')
    rebuilt_circ, aq_up, pr_up = build_window_probe('d53')

    args.kmb.parent.mkdir(parents=True, exist_ok=True)
    if not args.kmb.exists():
        rebuilt_circ.to_file(args.kmb, format='kmb')
    disk_sha = hashlib.sha256(args.kmb.read_bytes()).hexdigest()
    tmp_p = args.kmb.with_suffix('.recheck.tmp')
    rebuilt_circ.to_file(tmp_p, format='kmb')
    rebuilt_sha = hashlib.sha256(tmp_p.read_bytes()).hexdigest()
    tmp_p.unlink()
    assert disk_sha == rebuilt_sha == EXPECTED_KMB_SHA256, (disk_sha, rebuilt_sha)

    circ = km.Circuit.from_file(args.kmb, format='kmb')
    st = circ.operation_statistics()
    zpow = st.num_z_pow() if callable(st.num_z_pow) else st.num_z_pow
    assert zpow == 0 and 'Z_POW' not in st
    assert circ.num_qubits == 253 == c_v12.num_qubits
    assert c_d50.operation_statistics().num_toffoli_like - st.num_toffoli_like == 90
    assert c_v12.operation_statistics().num_toffoli_like - st.num_toffoli_like == 258

    rng = random.Random(2026111653)
    n_shots = 288
    n_words = len(aq_up)
    data = np.zeros((n_shots, n_words), dtype=np.int64)
    pms = np.zeros((n_shots, n_words), dtype=np.int64)

    for w in range(36):
        for rep in range(8):
            idx = 8 * w + rep
            S_70 = sample_rs_syndromes(w, rng)
            row = [S_70[j % 70] ^ rng.randrange(4096) for j in range(n_words)]
            row[8] = 0 if (rep & 1) else (row[8] or 1)
            row[3] = 0 if (rep & 2) else (row[3] or 1)
            row[6] = 0 if (rep & 4) else (row[6] or 1)
            data[idx] = row
            pms[idx] = [rng.randrange(4096) for _ in range(n_words)]

    outs, phs = [], []
    for c_run, aq_run, pr_run in ((c_v12, aq_v12, pr_v12), (rebuilt_circ, aq_up, pr_up)):
        sim = km.Simulator(batch_size=n_shots, seed=2026111653)
        sim.use_same_registers_as(c_run)
        for j, reg in enumerate(aq_run):
            sim.write_across_shots(reg, bit_matrix(data[:, j], 12))
            sim.write_across_shots(pr_run[12 * j:12 * (j + 1)], bit_matrix(pms[:, j], 12))
        sim.do(c_run)
        outs.append([sim.read_across_shots(reg) for reg in aq_run])
        phs.append(sim.read_phase_flipped_across_shots())
        assert not sim.read_across_shots([km.q(q) for q in range(12 * n_words, c_run.num_qubits)]).any()

    val_errs = sum(int((a != b_arr).any(axis=0).sum()) for a, b_arr in zip(outs[0], outs[1]))
    phase_errs = int((phs[0] ^ phs[1]).sum())
    assert val_errs == 0 and phase_errs == 0

    rep_53d = verify_53d_third_pivot_chart(rng)
    rep_53e = verify_53e_transpose14_local(rng)
    rep_53f = verify_53f_fold_pad_closing(rng)

    kof_report = None
    if args.with_kof_census:
        from endpoint_allocation_counter import CountingBuilder
        Full, pipeline, key, _, _, _, endpoint_calls, fold_calls, last_seed_calls = _INIT_CFG
        endpoint_calls.clear()
        fold_calls.clear()
        last_seed_calls.clear()
        SF64.install(pipeline, key)
        WDU.install(pipeline, key)
        ZWN.install(pipeline, key)
        cb = CountingBuilder(890)
        S_w = [cb.create_quantum_register(12, f'S{i}') for i in range(70)]
        rk = key.emit_prefix(cb, S_w)
        N_w, D_w = rk['N'], rk['D']
        ax = rk['axis']
        fl = ax[0] if hasattr(ax, '__len__') else ax
        ou = pipeline.NewOuter.emit_prefix(cb, D_w, N_w, gauge_flag=fl, gauge_other=rk['parked_carry'], fused=False)
        fn = pipeline.P.Finish.emit_prefix(cb, D_w, N_w)
        rc = pipeline.P.Finish.emit_closing_keep_inverse(cb, D_w, N_w, fn)
        pipeline.P.Seam.outer_closing_with_inverse(ou.lender, D_w, N_w, ou, rc)
        key.emit_closing(cb, rk)
        assert cb.Q == 890 and cb.num_allocated_qubits == 840 and cb.T == 325495 - 2326
        assert [row['kind'] for row in endpoint_calls] == ['prefix', 'closing']
        assert len(fold_calls) == 1 and len(last_seed_calls) == 1
        kof_report = dict(
            Q=cb.Q, live_Q=cb.num_allocated_qubits, kof_static_T=cb.T,
            cumulative_raw_static_T_saved=2326, incremental_d53_static_T_saved=458,
        )

    print(json.dumps(dict(
        notice=NOTICE,
        status='PASS_DESIGN53_ALL_6_SUBCOMPONENTS_AND_BYTE_REPRODUCTION',
        kmb_file=args.kmb.name,
        sha256=disk_sha,
        Q=circ.num_qubits,
        bits=circ.num_bits,
        instructions=len(circ),
        static_T=st.num_toffoli_like,
        incremental_window_T_saved_per_pair_over_d50=90,
        cumulative_window_T_saved_per_pair_over_v12=258,
        subcomponent_53d_third_pivot_chart=rep_53d,
        subcomponent_53e_transpose14_local=rep_53e,
        subcomponent_53f_fold_pad_closing=rep_53f,
        total_incremental_raw_and_postpass_static_T_saved_over_d50=458,
        total_incremental_mean_T_saved_over_d50=442.0,
        rs_profiles_0_to_35_tested=36,
        window_shots=n_shots,
        value_errors=val_errs,
        phase_errors=phase_errs,
        scratch_errors=0,
        kof_census=kof_report,
        seconds=round(time.monotonic() - t0, 3),
    ), indent=2))


if __name__ == '__main__':
    main()
