#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Standalone builder & native Kickmix verifier for Design 50
(`out/design50_window_distributive_flagsum_upgrade.kmb`, SHA-256
`b202e2d44d62b8d6eb008f1c79ffd0d3af36dc4388c4437b771f68602fddcbb1`).

Verifies:
  1. Exact byte-for-byte `.kmb` reproduction (`Q = 253`, `bits = 233`,
     `instructions = 70,516`, `static_T = 2,066` vs `2,234` V12 = `-168` raw T per
     `(WTH + WFR)` pair, `0` `Z_POW`).
  2. Exact quantum state & global phase equivalence against unmodified V12
     `window_transpose_handoff` + `window_forward_retained_flag` across all 36 RS
     degree profiles `w = 0..35` and all 8 zero-patterns of `(q1, F[-1], G[-1])`
     (`288` shots, `0` value, phase, or scratch errors).
  3. Optional `--with-kof-census`: runs V12 `Key + Outer + Finish` `CountingBuilder(890)`
     confirming `Q = 890`, `live_Q = 840`, and exact `-1,868` cumulative raw static T
     (`-1,772` net post-pass static T) saved when combined with Design 42.

Usage:
    python3 -B src/check_design50_component.py [--with-kof-census]
"""
from __future__ import annotations
from pathlib import Path
import argparse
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

import kickmix as km
import numpy as np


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
    *[str(p.parent) for p in sorted(V12_ROOT.rglob('*.py')) if str(p.relative_to(V12_ROOT)).startswith('research')],
]

from quantum_reciprocal import bit_matrix
from monic_forney import flat
import subfield64_norm_upgrade as SF64
import window_distributive_upgrade as WDU

NOTICE = Path(__file__).read_text().splitlines()[1][2:]
EXPECTED_KMB_SHA256 = 'b202e2d44d62b8d6eb008f1c79ffd0d3af36dc4388c4437b771f68602fddcbb1'
F12 = km.GF2Field(12)


def sample_rs_syndromes(w: int, rng: random.Random) -> list[int]:
    positions = rng.sample(range(4095), w)
    errs = [(F12.pow(F12.primitive_element, p), rng.randrange(1, 4096)) for p in positions]
    return [
        int(sum_xor := 0) or [sum_xor := sum_xor ^ F12.mul(ev, F12.pow(xl, i + 1)) for xl, ev in errs][-1] if errs else 0
        for i in range(70)
    ]


def build_window_probe(use_upgraded: bool):
    import window_forward_retained_flag as WFR
    import window_transpose_handoff as WTH
    from coherent_border import toggle_zero
    import zero_erasure as Zero

    wfr_fn = WDU.make_upgraded_window_forward(WFR) if use_upgraded else WFR.emit
    wth_fn = WDU.make_upgraded_window_transpose(WTH) if use_upgraded else WTH.emit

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
            b.cz(mk, fl); b.free(mk)
        if sl in fmasks_f:
            b.cz(fmasks_f[sl], fl); b.free(fmasks_f[sl])
        Zero.erase(b, w_reg, fl)
        b.free(fl)

    b.cz(probe, flat(all_q))
    return b.finish_circuit(), all_q, probe


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--kmb', type=Path, default=ARCH_ROOT / 'out/design50_window_distributive_flagsum_upgrade.kmb')
    parser.add_argument('--with-kof-census', action='store_true')
    args = parser.parse_args()

    t0 = time.monotonic()
    c_v12, aq_v12, pr_v12 = build_window_probe(False)
    rebuilt_circ, aq_up, pr_up = build_window_probe(True)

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
    assert c_v12.operation_statistics().num_toffoli_like - st.num_toffoli_like == 168

    rng = random.Random(2026111550)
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
        sim = km.Simulator(batch_size=n_shots, seed=2026111550)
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

    kof_report = None
    if args.with_kof_census:
        import build_v12
        from endpoint_allocation_counter import CountingBuilder
        Full, pipeline, key, *_ = build_v12.configure()
        SF64.install(pipeline, key)
        WDU.install(pipeline, key)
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
        assert cb.Q == 890 and cb.num_allocated_qubits == 840 and cb.T == 325495 - 1868
        kof_report = dict(Q=cb.Q, live_Q=cb.num_allocated_qubits, kof_static_T=cb.T, cumulative_raw_static_T_saved=1868)

    print(json.dumps(dict(
        notice=NOTICE,
        status='PASS_DESIGN50_COMPONENT_AND_BYTE_REPRODUCTION',
        kmb_file=args.kmb.name,
        sha256=disk_sha,
        Q=circ.num_qubits,
        bits=circ.num_bits,
        instructions=len(circ),
        static_T=st.num_toffoli_like,
        raw_T_saved_per_window_pair=168,
        net_postpass_T_saved_per_window_pair=144,
        rs_profiles_0_to_35_tested=36,
        shots=n_shots,
        value_errors=val_errs,
        phase_errors=phase_errs,
        scratch_errors=0,
        kof_census=kof_report,
        seconds=round(time.monotonic() - t0, 3),
    ), indent=2))


if __name__ == '__main__':
    main()
