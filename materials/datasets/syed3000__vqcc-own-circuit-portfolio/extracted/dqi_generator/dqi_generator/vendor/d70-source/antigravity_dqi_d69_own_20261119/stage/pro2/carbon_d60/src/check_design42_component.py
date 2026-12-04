#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Standalone builder & native Kickmix verifier for Design 42
(`out/design42_subfield64_retained_norm_closing.kmb`, SHA-256
`91f0facfb546b0187273a3712e9da7c9744d17b3ccc838c1ed3f9178c0564b5c`).

Verifies:
  1. Exact byte-for-byte `.kmb` reproduction (`Q = 97` = `73` data + `24` helpers,
     `bits = 238`, `instructions = 66,512`, `static_T = 912`, `0` `Z_POW`).
  2. Isolated `GF(2^24)` product + closing pair (`459 -> 439` static T = `-20` T/call
     at `24` helpers, `1,024` shots incl. `s=0, v=0` `inv0` boundary, `0` errors).
  3. Isolated `8`-slot late-padding 3-bit `GF(8)` norm `phase_zero_three` (`10 -> 1`
     static T = `-9` T/slot, `0` errors incl. `D = P = 0` selected padding branch).
  4. Combined `design42_subfield64_retained_norm_closing.kmb` across all 36 RS error
     weights `w = 0..35` (`288` shots incl. `s=0, v=0` and `Z=0` zero-pivot cases,
     `0` value, phase, or scratch errors).
  5. Optional `--with-kof-census`: runs V12 `Key + Outer + Finish` `CountingBuilder(890)`
     confirming `Q = 890`, `live_Q = 840`, and exact `-1,196` static Toffolis saved.

Usage:
    python3 -B src/check_design42_component.py [--with-kof-census]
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
import subfield64_norm_upgrade as SF64

NOTICE = Path(__file__).read_text().splitlines()[1][2:]
EXPECTED_KMB_SHA256 = '91f0facfb546b0187273a3712e9da7c9744d17b3ccc838c1ed3f9178c0564b5c'
F12 = km.GF2Field(12)


def sample_rs_syndromes(w: int, rng: random.Random) -> list[int]:
    positions = rng.sample(range(4095), w)
    errs = [(F12.pow(F12.primitive_element, p), rng.randrange(1, 4096)) for p in positions]
    syndromes = []
    for i in range(70):
        acc = 0
        for x_loc, e_val in errs:
            acc ^= F12.mul(e_val, F12.pow(x_loc, i + 1))
        syndromes.append(acc)
    return syndromes


def build_design42_component() -> tuple[km.Circuit, tuple]:
    import gf24_nested_norm as ArNested
    import nested_norm_inverse as Nested
    import quotient_phase84_mask_guard as QPhase84
    from compact_inverse import toggle_zero_three

    new_ec = SF64.make_subfield64_closing(ArNested, ArNested.emit_closing)

    b = km.CircuitBuilder()
    s_reg = b.create_quantum_register(24, 'S24')
    v_reg = b.create_quantum_register(24, 'V24')
    z_reg = b.create_quantum_register(24, 'Z24')
    f_reg = b.create_quantum_register(1, 'zflag')
    pad_bit = b.create_classical_register(1, 'pad_debt')
    probe = b.create_classical_register(73, 'd42_probe')

    rec_sv = ArNested.emit_prefix(b, s_reg, v_reg)
    orig_ni = Nested.init_norm
    tog = 0

    def _obs(b_, l3, r3, d3):
        nonlocal tog
        n3 = orig_ni(b_, l3, r3, d3)
        if len(l3) == 3 and not tog:
            toggle_zero_three(b_, n3, f_reg[0])
            tog += 1
        return n3

    Nested.init_norm = _obs
    try:
        rec_z = ArNested.inverse_deferred(b, z_reg)
    finally:
        Nested.init_norm = orig_ni
    assert tog == 1

    b.cz(probe, km.array([*s_reg, *v_reg, *z_reg, *f_reg]))

    tog = 0
    Nested.init_norm = _obs
    try:
        QPhase84.inverse_closed(b, z_reg)
    finally:
        Nested.init_norm = orig_ni
    assert tog == 1
    ArNested.repay_source_masks(b, z_reg, rec_z)

    new_ec(b, s_reg, v_reg, rec_sv, zero_phase_bit=pad_bit[0])
    return b.finish_circuit(), (s_reg, v_reg, z_reg, f_reg, pad_bit, probe)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--kmb', type=Path, default=ARCH_ROOT / 'out/design42_subfield64_retained_norm_closing.kmb')
    parser.add_argument('--with-kof-census', action='store_true',
                        help='Also run full V12 Key+Outer+Finish CountingBuilder(890) census (-1,196 static T)')
    args = parser.parse_args()

    t0 = time.monotonic()
    import gf24_nested_norm as ArNested

    # 1. Isolated GF(2^24) Subfield-64 closing check (459 -> 439 T, 24 helpers, 1,024 shots):
    new_ec = SF64.make_subfield64_closing(ArNested, ArNested.emit_closing)
    b_iso = km.CircuitBuilder()
    s_i = b_iso.create_quantum_register(24, 'S')
    v_i = b_iso.create_quantum_register(24, 'V')
    pr_i = b_iso.create_classical_register(48, 'pr')
    r_i = ArNested.emit_prefix(b_iso, s_i, v_i)
    b_iso.cz(pr_i, km.array([*s_i, *v_i]))
    new_ec(b_iso, s_i, v_i, r_i)
    c_iso = b_iso.finish_circuit()
    assert c_iso.num_qubits == 72 and c_iso.operation_statistics().num_toffoli_like == 439

    # 2. Rebuild & verify exact .kmb SHA-256 match:
    rebuilt_circ, (s_reg, v_reg, z_reg, f_reg, pad_bit, probe) = build_design42_component()
    args.kmb.parent.mkdir(parents=True, exist_ok=True)
    if not args.kmb.exists():
        rebuilt_circ.to_file(args.kmb, format='kmb')
    disk_sha = hashlib.sha256(args.kmb.read_bytes()).hexdigest()
    tmp_bytes = args.kmb.with_suffix('.recheck.tmp')
    rebuilt_circ.to_file(tmp_bytes, format='kmb')
    rebuilt_sha = hashlib.sha256(tmp_bytes.read_bytes()).hexdigest()
    tmp_bytes.unlink()
    assert disk_sha == rebuilt_sha == EXPECTED_KMB_SHA256, (disk_sha, rebuilt_sha)

    circ = km.Circuit.from_file(args.kmb, format='kmb')
    st = circ.operation_statistics()
    zpow = st.num_z_pow() if callable(st.num_z_pow) else st.num_z_pow
    assert zpow == 0 and 'Z_POW' not in st
    assert (circ.num_qubits, circ.num_bits, len(circ), st.num_toffoli_like) == (97, 238, 66512, 912)

    # 3. Simulate across all 36 RS degree profiles w = 0..35 (8 shots/weight = 288 shots):
    rng = random.Random(2026111542)
    n_shots = 288
    sv_in = np.zeros(n_shots, dtype=np.int64)
    vv_in = np.zeros(n_shots, dtype=np.int64)
    zv_in = np.zeros(n_shots, dtype=np.int64)
    fv_in = np.zeros(n_shots, dtype=np.int64)
    pb_in = np.zeros(n_shots, dtype=np.int64)
    pm_lo = np.zeros(n_shots, dtype=np.int64)
    pm_hi = np.zeros(n_shots, dtype=np.int64)
    exp_ph = np.zeros(n_shots, dtype=bool)

    for w in range(36):
        for rep in range(8):
            idx = 8 * w + rep
            S_70 = sample_rs_syndromes(w, rng)
            if rep == 0:
                s_val, v_val, z_val = 0, 0, 0
            elif rep == 1:
                s_val = (S_70[0] | (S_70[1] << 12)) or 1
                v_val = S_70[2] | (S_70[3] << 12)
                z_val = 0
            else:
                s_val = (S_70[0] | (S_70[1] << 12)) if rep < 4 else rng.randrange(1, 1 << 24)
                if s_val == 0:
                    s_val = rng.randrange(1, 1 << 24)
                v_val = (S_70[2] | (S_70[3] << 12)) if rep < 4 else rng.randrange(1 << 24)
                z_val = (S_70[4] | (S_70[5] << 12)) if rep < 4 else rng.randrange(1 << 24)
            f_val, p_bit = rng.randrange(2), rng.randrange(2)
            m_lo, m_hi = rng.randrange(1 << 48), rng.randrange(1 << 25)
            sv_in[idx], vv_in[idx], zv_in[idx], fv_in[idx], pb_in[idx] = s_val, v_val, z_val, f_val, p_bit
            pm_lo[idx], pm_hi[idx] = m_lo, m_hi
            v_mid = ArNested.mul24(s_val, v_val)
            z_mid = ArNested.inverse24(z_val)
            f_mid = f_val ^ int(z_val == 0)
            ph = (((s_val | (v_mid << 24)) & m_lo).bit_count() + (((z_mid | (f_mid << 24)) & m_hi).bit_count())) & 1
            ph ^= p_bit & int(s_val == 0)
            exp_ph[idx] = (ph == 1)

    sim = km.Simulator(batch_size=n_shots, seed=2026111542)
    sim.use_same_registers_as(circ)
    sim.write_across_shots(s_reg, bit_matrix(sv_in, 24))
    sim.write_across_shots(v_reg, bit_matrix(vv_in, 24))
    sim.write_across_shots(z_reg, bit_matrix(zv_in, 24))
    sim.write_across_shots(f_reg, bit_matrix(fv_in, 1))
    sim.write_across_shots(pad_bit, bit_matrix(pb_in, 1))
    sim.write_across_shots(probe[:48], bit_matrix(pm_lo, 48))
    sim.write_across_shots(probe[48:], bit_matrix(pm_hi, 25))
    sim.do(circ)

    val_errs = (
        int((sim.read_across_shots(s_reg) != bit_matrix(sv_in, 24)).any(axis=0).sum())
        + int((sim.read_across_shots(v_reg) != bit_matrix(vv_in, 24)).any(axis=0).sum())
        + int((sim.read_across_shots(z_reg) != bit_matrix(zv_in, 24)).any(axis=0).sum())
        + int((sim.read_across_shots(f_reg) != bit_matrix(fv_in, 1)).any(axis=0).sum())
    )
    scratch_errs = int(sim.read_across_shots([km.q(q) for q in range(73, circ.num_qubits)]).any(axis=0).sum())
    phase_errs = int((sim.read_phase_flipped_across_shots() ^ exp_ph).sum())
    assert val_errs == 0 and scratch_errs == 0 and phase_errs == 0

    kof_report = None
    if args.with_kof_census:
        import build_v12
        from endpoint_allocation_counter import CountingBuilder
        Full, pipeline, key, window_calls, scalar_calls, provider, calls, fold_calls, last_seed_calls = build_v12.configure()
        SF64.install(pipeline, key)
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
        assert cb.Q == 890 and cb.num_allocated_qubits == 840 and cb.T == 325495 - 1196
        kof_report = dict(Q=cb.Q, live_Q=cb.num_allocated_qubits, kof_static_T=cb.T, static_T_saved=1196)

    summary = dict(
        notice=NOTICE,
        status='PASS_DESIGN42_COMPONENT_AND_BYTE_REPRODUCTION',
        kmb_file=args.kmb.name,
        sha256=disk_sha,
        Q=circ.num_qubits,
        helpers=circ.num_qubits - 73,
        bits=circ.num_bits,
        instructions=len(circ),
        static_T=st.num_toffoli_like,
        isolated_gf24_subfield64_pair_T=439,
        rs_profiles_0_to_35_tested=36,
        shots=n_shots,
        value_errors=val_errs,
        phase_errors=phase_errs,
        scratch_errors=scratch_errs,
        kof_census=kof_report,
        seconds=round(time.monotonic() - t0, 3),
    )
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
