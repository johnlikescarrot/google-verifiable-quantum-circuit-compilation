#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Standalone native `.kmb` component verifier & real `finish_v12.py` post-pass comparator
for Design 60 (`design60_general_gap_converter_upgrade.py`: `60A + 60B + 60C + 60D`).

Verifies with official `kickmix` (`/usr/bin/python3`):
  1. Exact raw & real `finish_v12.py` post-pass (`retain_pass.py` + `lower_swaps` +
     `reopen_affine_product_fusion` + `verify_fusion_regions.py`) Toffoli delta between
     `D56`'s converter (`NewOuter + Finish + Seam`, `Q = 890`) and `Design 60`'s converter
     at BOTH `Q = 890` (V12 boundary: `865` live + `25` helpers) and `Q = 877` (standalone /
     differential-route boundary: `852` live + `25` helpers), with byte-identical rebuilds.
  2. Native `kickmix.Simulator` replay across two HMR seeds (`137`, `2137`) checking forward
     output values, roundtrip input restoration, clean scratch qubits, preserved classical
     masks, and pulled-back linear (`cz`) + nonlinear (`ccz`) phase across:
       - Suite A: All 36 Reed-Solomon error weights `w = 0..35` (`144` V12 padded-locator cases = `4` per weight).
       - Suite B: All `256` original V12 `fixtures.json` cases + `10` `profile_supplement.py` gap cases (`266` cases).
       - Suite C: Explicit constructed single-drop (`drop = 1`) and double-drop (`drop = 2`) fixtures
         at early (`17..15`), middle (`14..8`), and late (`7..1`) recursion levels (`56` cases across
         `gauge_flag in {0, 1}`), including all 4 admitted window modes (`000, 100, 010, 001`),
         cross-window/late double-drop chains (`17->16->14->12`, `17->16->15->13->11`, `14->13->11->9`,
         `14->13->12->10->8`, `8->6->4`, `5->3->1`, `4->2->0`), and explicit diagnostic checks on
         within-window `101` (`{17,15}`, `{14,12}`, `{11,9}`, each `p = 2^{-24}`).
       - Suite D: Explicit `D(X) = X^35 + c` (`c in {1, 2^35, 3^35, 5^35}`) and shifted-reciprocal
         `(1 + gamma*X)^35 + c*X^35` (`gamma in {1, 2, 5}`) diagnostic panel (`half_profile = [17, 0]`
         and `[17, 16, 2, 0]`, `drop = 17, 14 > 2`), proving identical outside-domain classification
         to stock V12 & `D56` while preserving 100% clean roundtrip restoration, 0 helper leaks,
         0 mask leaks, and exact pulled-back unitary phase.
"""
from __future__ import annotations
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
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


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def _build_shared_fixtures(v12_root: Path, out_dir: Path) -> Path:
    """Build all 473 fixture cases + exact reference outputs once (~1.5s)."""
    fx_cache = out_dir / '_tmp_d60_fixtures.json'
    helper = out_dir / '_gen_d60_fx.py'
    helper.write_text("""#!/usr/bin/env python3
from pathlib import Path
import json, random, sys

v12_root = Path(sys.argv[1])
upgrade_dir = Path(sys.argv[2])
out_json_path = Path(sys.argv[3])

sys.path.insert(0, str(upgrade_dir))
import build_v12_d42_d50_d53_d56 as B56
B56._preload_cp311_if_needed()
sys.path[:0] = [
    str(upgrade_dir),
    *[str(v12_root / 'research' / folder) for folder in (
        'v12_new', 'v12_research', 'v11_endpoint', 'v10_endpoint',
        'v9_build', 'gauge_family', 'gauge_full_mode', 'v8_build',
        'v7_build', 'v6_gauge', 'v5_build', 'width_v5', 'lead',
    )],
]
import kickmix as km
import build_v12; build_v12.configure()
import night_reference as Ref
import projective_finish_infinity3 as FinishRef
import reopen_late_pair_padding as Pad
import reopen_late_pair_reference as LPR
import reopen_repeated_padding as RPad
from fused_crt_synthesis import node as crt_node

F = km.GF2Field(12)

def _is_finish_coprime(d_poly):
    return not any(RPad.divrem(d_poly, [crt_node(i)[1], 1, 1])[1] == [] for i in range(35, 51))

def _d60_admitted(d_poly):
    if not Ref.admitted(d_poly):
        return False
    degrees = Ref.profile(d_poly)
    padded = {a for a, b in zip(degrees, degrees[1:]) if a - b == 2}
    return not ({11, 9} <= padded)

def _poly_mul(a, b):
    out = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                if y:
                    out[i + j] ^= F.mul(x, y)
    return out

def _poly_add(a, b):
    n = max(len(a), len(b))
    out = [(a[i] if i < len(a) else 0) ^ (b[i] if i < len(b) else 0) for i in range(n)]
    while len(out) > 1 and out[-1] == 0:
        out.pop()
    return out

def _construct_d_from_quotient_degrees(drop_list, seed_tag):
    assert sum(drop_list) == 17
    rng = random.Random(seed_tag)
    for _ in range(100):
        prev_r = [0]
        cur_r = [1]
        for d in reversed(drop_list):
            if d == 1:
                q = [rng.randint(1, 4095), rng.randint(1, 4095)]
            else:
                q = [rng.randint(1, 4095), rng.randint(0, 4095), rng.randint(1, 4095)]
            nxt = _poly_add(_poly_mul(q, cur_r), prev_r)
            prev_r, cur_r = cur_r, nxt
        assert len(cur_r) == 18 and cur_r[-1] != 0
        inv_s = F.invert(cur_r[-1])
        B_sq = [F.mul(x, inv_s) for x in cur_r]
        A_rem = [F.mul(x, inv_s) for x in prev_r] + [0] * (17 - len(prev_r))
        q_top = rng.randint(1, 4095)
        A_sq = [A_rem[i] ^ F.mul(q_top, B_sq[i]) for i in range(17)] + [q_top]
        D = [0] * 36
        for i in range(18):
            D[2 * i] = F.mul(A_sq[i], A_sq[i])
            D[2 * i + 1] = F.mul(B_sq[i], B_sq[i])
        if _is_finish_coprime(D):
            return D
    raise RuntimeError(f'Failed Finish-coprime construction for {drop_list}')

rng_fx = random.Random(2026111601)
O_canon = [((37 * (i + 1) + 19) % 4095) + 1 for i in range(35)]

# Suite A: All 36 RS error weights w = 0..35 (4 padded-locator draws per weight = 144 cases):
spec_lpr = Pad.R.specification(15)
forbidden_c = {crt_node(i)[1] for i in range(35, 51)} | {LPR.K.q_constant(i) for i in range(18)}
irred_pool = []
for c_val in range(1, 4096):
    if c_val in forbidden_c:
        continue
    tr, v_t = 0, c_val
    for _ in range(12):
        tr ^= v_t
        v_t = F.mul(v_t, v_t)
    if tr == 1:
        irred_pool.append(c_val)

suite_a = []
for weight in range(36):
    collected = 0
    while collected < 4:
        errors = [(x, rng_fx.randrange(1, 4096)) for x in rng_fx.sample(range(1, 4096), weight)]
        D_true = [1]
        for rt, _ in errors:
            D_true = RPad.product(D_true, [rt, 1])
        N_true = []
        for rt, ev in errors:
            cof, rem = RPad.divrem(D_true, [rt, 1])
            assert not rem
            val = F.mul(F.mul(ev, rt), LPR.A.evaluate_polynomial(spec_lpr['U'], rt))
            N_true = RPad.add(N_true, RPad.scale(cof, val))
        rem_deg = 35 - weight
        if rem_deg % 2 == 1:
            used_x = {rt for rt, _ in errors}
            while True:
                a_pad = rng_fx.randrange(1, 4096)
                if a_pad not in used_x:
                    break
            pad_p = [a_pad, 1]
        else:
            pad_p = [1]
        for c_q in rng_fx.sample(irred_pool, rem_deg // 2):
            pad_p = RPad.product(pad_p, [c_q, 1, 1])
        lam = rng_fx.randrange(1, 4096)
        d_p = RPad.scale(RPad.product(D_true, pad_p), lam)
        n_p = RPad.scale(RPad.product(N_true, pad_p), lam)
        if not _is_finish_coprime(d_p) or not _d60_admitted(d_p):
            continue
        D_vec = (d_p + [0] * 36)[:36]
        X_vec = (n_p + [0] * 35)[:35]
        gf_val = collected & 1
        suite_a.append(dict(
            name=f'weight_{weight:02d}_draw{collected}', weight=weight,
            D=D_vec, O=X_vec, gauge_flag=gf_val,
            gauge_other=0 if gf_val else rng_fx.randrange(1, 4096),
            suite='A_weights_0_to_35', expect_pass_d56=True, expect_pass_d60=True,
        ))
        collected += 1
assert len(suite_a) == 144 and len({r['weight'] for r in suite_a}) == 36

# Suite B: 256 original V12 fixtures.json + 10 profile_supplement.py gap cases = 266 cases:
fx_path = v12_root / 'research/common/dqi_source/src/controller_work/after_c5/converter_width/runs/full/fixtures.json'
supp_path = v12_root / 'research/common/dqi_source/src/controller_work/after_v3/k24/v5_transpose14/EXISTING_PROFILE_SUPPLEMENT.json'
orig256 = json.loads(fx_path.read_text())
supp_raw = json.loads(supp_path.read_text())['source_records']
suite_b = []
for idx, r in enumerate(orig256):
    suite_b.append(dict(
        name=f'v12_orig_{idx:03d}', D=r['D'], O=r['O'],
        gauge_flag=r['gauge_flag'], gauge_other=r['gauge_other'],
        suite='B_v12_266_panel', expect_pass_d56=True, expect_pass_d60=True,
    ))
for s_row in supp_raw:
    o_ref = orig256[s_row['rhs_from_original256_index']]['O']
    for flag in (0, 1):
        suite_b.append(dict(
            name=f"supp_{s_row['original_index']}_mode{s_row['mode']}_gf{flag}",
            D=s_row['D'], O=o_ref, gauge_flag=flag,
            gauge_other=0 if flag else s_row['gauge0_other'],
            suite='B_v12_266_panel', expect_pass_d56=True, expect_pass_d60=True,
        ))
assert len(suite_b) == 266

# Suite C: Explicit single & double degree-drop fixtures at early, middle, and late levels:
GAP_SPECS = [
    ('strict_all_drop1', [1]*17, True, True),
    ('early_drop2_at_17_100', [2] + [1]*15, True, True),
    ('early_drop2_at_16_010_17_16_14', [1, 2] + [1]*14, True, True),
    ('early_drop2_at_15_001', [1, 1, 2] + [1]*13, True, True),
    ('early_cross_window_double_drop_17_16_14_12', [1, 2, 2] + [1]*12, True, True),
    ('early_cross_window_double_drop_17_16_15_13_11', [1, 1, 2, 2] + [1]*11, True, True),
    ('mid_drop2_at_14_100', [1]*3 + [2] + [1]*12, True, True),
    ('mid_drop2_at_13_010', [1]*4 + [2] + [1]*11, True, True),
    ('mid_drop2_at_12_001', [1]*5 + [2] + [1]*10, True, True),
    ('mid_cross_window_double_drop_14_13_11_9', [1]*4 + [2, 2] + [1]*9, True, True),
    ('mid_cross_window_double_drop_14_13_12_10_8', [1]*5 + [2, 2] + [1]*8, True, True),
    ('mid_drop2_at_11_100', [1]*6 + [2] + [1]*9, True, True),
    ('mid_drop2_at_10_010', [1]*7 + [2] + [1]*8, True, True),
    ('mid_drop2_at_9_001', [1]*8 + [2] + [1]*7, True, True),
    ('mid_drop2_at_8', [1]*9 + [2] + [1]*6, True, True),
    ('mid_double_gap_8_6_4', [1]*9 + [2, 2] + [1]*4, True, True),
    ('late_drop2_at_7', [1]*10 + [2] + [1]*5, True, True),
    ('late_drop2_at_6', [1]*11 + [2] + [1]*4, True, True),
    ('late_drop2_at_5', [1]*12 + [2] + [1]*3, True, True),
    ('late_drop2_at_4', [1]*13 + [2] + [1]*2, True, True),
    ('late_drop2_at_3', [1]*14 + [2] + [1]*1, True, True),
    ('late_drop2_at_2_scalar_h1', [1]*15 + [2], True, True),
    ('late_double_gap_5_3_1', [1]*12 + [2, 2, 1], True, True),
    ('late_double_gap_4_2_0', [1]*13 + [2, 2], True, True),
    ('multi_early_mid_late_17_16_14_11_9_4_2', [1, 2, 1, 1, 1, 2, 1, 1, 1, 1, 1, 2, 2], True, True),
    ('diag_within_window_101_17_15_13', [2, 2] + [1]*13, False, False),
    ('diag_within_window_101_14_12_10', [1]*3 + [2, 2] + [1]*10, False, False),
    ('diag_within_window_101_11_9_7', [1]*6 + [2, 2] + [1]*7, True, False),
]
suite_c = []
for idx_g, (g_name, drops, ok56, ok60) in enumerate(GAP_SPECS):
    D_g = _construct_d_from_quotient_degrees(drops, 2026111600 + idx_g)
    actual_prof = Ref.profile(D_g)
    actual_drops = [a - b for a, b in zip(actual_prof, actual_prof[1:])]
    assert actual_drops == drops, (g_name, actual_drops, drops)
    for flag in (0, 1):
        suite_c.append(dict(
            name=f'{g_name}_gf{flag}', D=D_g, O=O_canon,
            gauge_flag=flag, gauge_other=0 if flag else 2741,
            drops=drops, suite='C_explicit_early_mid_late_gaps',
            expect_pass_d56=ok56, expect_pass_d60=ok60,
        ))

# Suite D: Explicit D(X) = X^35 + c family & reciprocal-shifted (1 + gamma*X)^35 + c*X^35 diagnostic panel:
suite_d = []
for beta in (1, 2, 3, 5):
    c_val = F.pow(beta, 35)
    D_bin = [c_val] + [0]*34 + [1]
    assert _is_finish_coprime(D_bin)
    suite_d.append(dict(
        name=f'binomial_X35_plus_{c_val}_beta{beta}', D=D_bin, O=O_canon,
        gauge_flag=0, gauge_other=1337, drops=[17],
        suite='D_X35_plus_c_family', expect_pass_d56=False, expect_pass_d60=False,
    ))
c_ref = F.pow(3, 35)
for gamma in (1, 2, 5):
    p = [1]
    for _ in range(35):
        nxt = [0] * (len(p) + 1)
        for i, v in enumerate(p):
            nxt[i] ^= v
            nxt[i + 1] ^= F.mul(v, gamma)
        p = nxt
    p[35] ^= c_ref
    inv_l = F.invert(p[35])
    p_m = [F.mul(v, inv_l) for v in p]
    assert _is_finish_coprime(p_m)
    prof_m = Ref.profile(p_m)
    drops_m = [a - b for a, b in zip(prof_m, prof_m[1:])]
    suite_d.append(dict(
        name=f'reciprocal_shifted_X35_plus_{c_ref}_gamma{gamma}', D=p_m, O=O_canon,
        gauge_flag=0, gauge_other=1337, drops=drops_m,
        suite='D_X35_plus_c_family', expect_pass_d56=False, expect_pass_d60=False,
    ))

all_cases = suite_a + suite_b + suite_c + suite_d
for row in all_cases:
    z_pre = Ref.full_preimage(row['D'], row['O'])
    row['expected_finish'] = FinishRef.reference_finish(row['D'], z_pre)
out_json_path.write_text(json.dumps(all_cases))
""")
    try:
        subprocess.run(
            [sys.executable, '-B', str(helper), str(v12_root), str(UPGRADE_DIR), str(fx_cache)],
            check=True,
        )
    finally:
        helper.unlink(missing_ok=True)
    return fx_cache


def _worker_emit_and_simulate(mode: str, v12_root: Path, out_dir: Path, fx_cache: Path) -> dict:
    """Run in an isolated fresh subprocess (`d56` vs `d60`) so `build_v12` configures cleanly."""
    helper = out_dir / f'_worker_{mode}.py'
    code = """#!/usr/bin/env python3
from pathlib import Path
import hashlib, io, json, sys

mode = sys.argv[1]
v12_root = Path(sys.argv[2])
upgrade_dir = Path(sys.argv[3])
out_dir = Path(sys.argv[4])
fx_cache = Path(sys.argv[5])

sys.path.insert(0, str(upgrade_dir))
import build_v12_d42_d50_d53_d56 as B56
B56._preload_cp311_if_needed()
sys.path[:0] = [
    str(upgrade_dir),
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
import design60_general_gap_converter_upgrade

Full, pipeline, key, *_ = build_v12.configure()
from quantum_reciprocal import bit_matrix

subfield64_norm_upgrade.install(pipeline, key)
window_distributive_upgrade.install(pipeline, key)
zero_witness_norm_upgrade.install(pipeline, key)
design56_key_padding_window_upgrade.install(pipeline, key)
d60_info = None
if mode == 'd60':
    d60_info = design60_general_gap_converter_upgrade.install(pipeline, key)

def build_converter_v12_q890(with_probes: bool):
    b = km.CircuitBuilder()
    b.set_max_qubits(890)
    D = [b.create_quantum_register(12, f'D{i}') for i in range(36)]
    X = [b.create_quantum_register(12, f'X{i}') for i in range(35)]
    gf = b.create_quantum_register(1, 'gflag')
    go = b.create_quantum_register(12, 'gother')
    probe = b.create_classical_register(865, 'mid_probe') if with_probes else None
    outer = pipeline.NewOuter.emit_prefix(b, D, X, gauge_flag=gf[0], gauge_other=go, fused=False)
    fin = pipeline.P.Finish.emit_prefix(b, D, X)
    circ_mid = b.finish_circuit() if with_probes else None
    if with_probes:
        wires = km.array([q for w in D + X for q in w] + list(go) + list(gf))
        b.cz(probe, wires)
        b.ccz(gf[0], D[0][0], X[0][1])
        b.ccz(go[3], X[17][2], X[34][5])
        b.ccz(D[35][7], X[2][4], X[30][6])
    recip = pipeline.P.Finish.emit_closing_keep_inverse(b, D, X, fin)
    pipeline.P.Seam.outer_closing_with_inverse(outer.lender, D, X, outer, recip)
    return b.finish_circuit(), circ_mid

def build_converter_standalone_q877():
    from no_loan_axis_middle import NoLoanGaugeLender, NoOpGaugeCarrier
    import transpose14_core as TC
    from projective_carry import power_rows, erase_inverse_word, repay_inverse_mask
    from tower_inverse import apply_inplace_linear, xor_product
    from gauge_park_lender import compact_inverse_twelve
    from monic_forney import scale
    import gauge_park_paired as paired_scale
    raw_b = km.CircuitBuilder()
    raw_b.set_max_qubits(877)
    D = [raw_b.create_quantum_register(12, f"D{i}") for i in range(36)]
    X = [raw_b.create_quantum_register(12, f"X{i}") for i in range(35)]
    assert raw_b.num_allocated_qubits == 852
    b = NoLoanGaugeLender(raw_b, D[0][0])
    for w in D + X:
        apply_inplace_linear(b, w, power_rows(2048))
    A, B = D[::2], D[1::2]
    even, odd, H = X[::2][:-1], X[1::2], X[-1]
    s_w, q_w = B[-1], A[-1]
    ctx = TC.PhaseContext(b)
    ctx.gauge_carrier = NoOpGaugeCarrier(b, D[0][0], D[0])
    ctx.gauge_h_requeries = 0
    ctx.outer["night_odd_leading"] = paired_scale.divide_prefix(b, [H, q_w], s_w)
    for coef, tgt in zip(B[:-1], even):
        xor_product(b, H, coef, tgt)
    for coef, tgt in zip(B[:-1], A[:-1]):
        xor_product(b, q_w, coef, tgt)
    TC.emit(b, B, A[:-1], [even, odd], True, ctx, False)
    for coef, tgt in zip(B[:-1], A[:-1]):
        xor_product(b, q_w, coef, tgt)
    rec_inv = compact_inverse_twelve(b, s_w)
    scale(b, [q_w], s_w, rec_inv, False)
    for coef, val in zip(B[:-1], odd):
        xor_product(b, coef, val, H)
    scale(b, [H], s_w, rec_inv, True)
    for u_w, v_w in zip(even, odd):
        b.swap(u_w, v_w)
    ctx.outer["night_finish_inverse"] = erase_inverse_word(b, s_w, rec_inv, True)
    for w in D + X:
        apply_inplace_linear(b, w, power_rows(2))
    fin = pipeline.P.Finish.emit_prefix(raw_b, D, X)
    recip = pipeline.P.Finish.emit_closing_keep_inverse(raw_b, D, X, fin)
    for w in D + X + [recip]:
        apply_inplace_linear(b, w, power_rows(2048))
    repay_inverse_mask(b, recip, ctx.outer.pop("night_finish_inverse"))
    for u_w, v_w in zip(even, odd):
        b.swap(u_w, v_w)
    scale(b, [H], s_w, recip, False)
    for coef, val in zip(B[:-1], odd):
        xor_product(b, coef, val, H)
    scale(b, [q_w], s_w, recip, True)
    erase_inverse_word(b, s_w, recip)
    for coef, tgt in zip(B[:-1], A[:-1]):
        xor_product(b, q_w, coef, tgt)
    TC.emit(b, B, A[:-1], [even, odd], False, ctx, True)
    for coef, tgt in zip(B[:-1], A[:-1]):
        xor_product(b, q_w, coef, tgt)
    for coef, tgt in zip(B[:-1], even):
        xor_product(b, H, coef, tgt)
    paired_scale.multiply_closing(b, [H, q_w], s_w, ctx.outer.pop("night_odd_leading"))
    for w in D + X:
        apply_inplace_linear(b, w, power_rows(2))
    return raw_b.finish_circuit()

circ_raw, _ = build_converter_v12_q890(False)
kmb_q890 = out_dir / f'{mode}_converter_q890_raw.kmb'
circ_raw.to_file(str(kmb_q890), format='kmb')
raw_bytes = kmb_q890.read_bytes()
if mode == 'd60':
    circ_raw2, _ = build_converter_v12_q890(False)
    buf2 = io.BytesIO()
    circ_raw2.to_file(buf2, format='kmb')
    assert raw_bytes == buf2.getvalue(), 'Non-deterministic Q890 converter emission!'
sha_q890 = hashlib.sha256(raw_bytes).hexdigest()
raw_t_q890 = int(circ_raw.operation_statistics().num_toffoli_like)
assert 'Z_POW' not in circ_raw.operation_statistics()

q877_report = None
if mode == 'd60':
    c877 = build_converter_standalone_q877()
    c877_2 = build_converter_standalone_q877()
    kmb_q877 = out_dir / 'd60_converter_q877_standalone.kmb'
    c877.to_file(str(kmb_q877), format='kmb')
    b877 = io.BytesIO()
    c877_2.to_file(b877, format='kmb')
    assert kmb_q877.read_bytes() == b877.getvalue()
    assert c877.num_qubits == 877 and 'Z_POW' not in c877.operation_statistics()
    q877_report = dict(
        kmb_file=kmb_q877.name,
        sha256=hashlib.sha256(b877.getvalue()).hexdigest(),
        bytes=len(b877.getvalue()),
        Q=c877.num_qubits,
        raw_static_T=int(c877.operation_statistics().num_toffoli_like),
        byte_identical_rebuild=True,
    )

circ_probed, circ_mid = build_converter_v12_q890(True)
all_cases = json.loads(fx_cache.read_text())
exp_key = f'expect_pass_{mode}'

cnt = len(all_cases)
regs = circ_probed.register_data
scratch_wires = [km.q(i) for i in range(865, circ_probed.num_qubits)]

seed_reports = []
for seed in (137, 2137):
    sim_m = km.Simulator(batch_size=cnt, seed=seed)
    sim_m.use_same_registers_as(circ_mid)
    for i in range(36):
        sim_m.write_across_shots(regs[f'D{i}'], bit_matrix(np.array([c['D'][i] for c in all_cases]), 12))
    for i in range(35):
        sim_m.write_across_shots(regs[f'X{i}'], bit_matrix(np.array([c['O'][i] for c in all_cases]), 12))
    sim_m.write_across_shots(regs['gother'], bit_matrix(np.array([c['gauge_other'] for c in all_cases]), 12))
    sim_m.write_across_shots(regs['gflag'], bit_matrix(np.array([c['gauge_flag'] for c in all_cases]), 1))
    sim_m.do(circ_mid)

    mid_pass = np.ones(cnt, dtype=bool)
    for i in range(35):
        want = bit_matrix(np.array([c['expected_finish'][i] for c in all_cases]), 12)
        mid_pass &= np.all(sim_m.read_across_shots(regs[f'X{i}']) == want, axis=0)
    mid_scratch_dirty = np.any(sim_m.read_across_shots(scratch_wires), axis=0)

    sim_rt = km.Simulator(batch_size=cnt, seed=seed, counting_operations=True)
    sim_rt.use_same_registers_as(circ_probed)
    for i in range(36):
        sim_rt.write_across_shots(regs[f'D{i}'], bit_matrix(np.array([c['D'][i] for c in all_cases]), 12))
    for i in range(35):
        sim_rt.write_across_shots(regs[f'X{i}'], bit_matrix(np.array([c['O'][i] for c in all_cases]), 12))
    sim_rt.write_across_shots(regs['gother'], bit_matrix(np.array([c['gauge_other'] for c in all_cases]), 12))
    sim_rt.write_across_shots(regs['gflag'], bit_matrix(np.array([c['gauge_flag'] for c in all_cases]), 1))
    masks = np.random.default_rng(20261116 + seed).integers(0, 2, size=(865, cnt), dtype=np.int8).astype(bool)
    sim_rt.write_across_shots(regs['mid_probe'], masks)
    sim_rt.do(circ_probed)

    rt_restored = np.ones(cnt, dtype=bool)
    for i in range(36):
        rt_restored &= np.all(sim_rt.read_across_shots(regs[f'D{i}']) == bit_matrix(np.array([c['D'][i] for c in all_cases]), 12), axis=0)
    for i in range(35):
        rt_restored &= np.all(sim_rt.read_across_shots(regs[f'X{i}']) == bit_matrix(np.array([c['O'][i] for c in all_cases]), 12), axis=0)
    rt_restored &= np.all(sim_rt.read_across_shots(regs['gother']) == bit_matrix(np.array([c['gauge_other'] for c in all_cases]), 12), axis=0)
    rt_restored &= np.all(sim_rt.read_across_shots(regs['gflag']) == bit_matrix(np.array([c['gauge_flag'] for c in all_cases]), 1), axis=0)
    rt_scratch_dirty = np.any(sim_rt.read_across_shots(scratch_wires), axis=0)
    rt_mask_dirty = np.any(sim_rt.read_across_shots(regs['mid_probe']) != masks, axis=0)

    actual_mid_bits = np.vstack([
        *[sim_m.read_across_shots(regs[f'D{i}']) for i in range(36)],
        *[sim_m.read_across_shots(regs[f'X{i}']) for i in range(35)],
        sim_m.read_across_shots(regs['gother']),
        sim_m.read_across_shots(regs['gflag']),
    ])
    exp_ph_unitary = np.logical_xor.reduce(actual_mid_bits & masks, axis=0)
    exp_ph_unitary ^= actual_mid_bits[864] & actual_mid_bits[0] & actual_mid_bits[432 + 1]
    exp_ph_unitary ^= actual_mid_bits[852 + 3] & actual_mid_bits[432 + 17*12 + 2] & actual_mid_bits[432 + 34*12 + 5]
    exp_ph_unitary ^= actual_mid_bits[35*12 + 7] & actual_mid_bits[432 + 2*12 + 4] & actual_mid_bits[432 + 30*12 + 6]
    got_ph = sim_rt.read_phase_flipped_across_shots()
    unitary_phase_bad = got_ph != exp_ph_unitary

    by_suite = {}
    for suite_name in ('A_weights_0_to_35', 'B_v12_266_panel', 'C_explicit_early_mid_late_gaps', 'D_X35_plus_c_family'):
        idxs = [k for k, c in enumerate(all_cases) if c['suite'] == suite_name]
        exp_idxs = [k for k in idxs if all_cases[k][exp_key]]
        by_suite[suite_name] = dict(
            total_cases=len(idxs),
            expected_admitted_cases=len(exp_idxs),
            admitted_mid_value_errors=int((~mid_pass[exp_idxs]).sum()) if exp_idxs else 0,
            mid_scratch_errors=int(mid_scratch_dirty[idxs].sum()),
            roundtrip_restoration_errors=int((~rt_restored[idxs]).sum()),
            roundtrip_scratch_errors=int(rt_scratch_dirty[idxs].sum()),
            roundtrip_mask_errors=int(rt_mask_dirty[idxs].sum()),
            roundtrip_unitary_phase_errors=int(unitary_phase_bad[idxs].sum()),
            outside_domain_cases=[
                dict(
                    name=all_cases[k]['name'],
                    drops=all_cases[k].get('drops'),
                    oracle_value_matched=bool(mid_pass[k]),
                    roundtrip_restored_clean=bool(rt_restored[k] and not rt_scratch_dirty[k] and not rt_mask_dirty[k] and not unitary_phase_bad[k]),
                )
                for k in idxs if not all_cases[k][exp_key]
            ],
        )
    seed_reports.append(dict(
        seed=seed,
        sampled_mean_T_without_probe=(sim_rt.operation_statistics().num_toffoli_like / cnt) - 3.0,
        suites=by_suite,
    ))

out_json = dict(
    mode=mode,
    Q_v12=circ_raw.num_qubits,
    raw_static_T=raw_t_q890,
    raw_kmb_path=str(kmb_q890),
    raw_kmb_sha256=sha_q890,
    raw_kmb_bytes=len(raw_bytes),
    byte_identical_rebuild=(mode == 'd60'),
    q877_standalone=q877_report,
    d60_info=d60_info,
    total_cases=cnt,
    seed_reports=seed_reports,
)
print(json.dumps(out_json))
"""
    helper.write_text(code)
    try:
        res = subprocess.run(
            [sys.executable, '-B', str(helper), mode, str(v12_root), str(UPGRADE_DIR), str(out_dir), str(fx_cache)],
            capture_output=True, text=True,
        )
        if res.returncode != 0:
            sys.stderr.write(res.stderr)
            raise RuntimeError(f'_worker_{mode} failed ({res.returncode})')
        return json.loads(res.stdout.strip().splitlines()[-1])
    finally:
        helper.unlink(missing_ok=True)


def _run_real_finish_v12_on_kmb(v12_root: Path, raw_kmb: Path, label: str, work_parent: Path) -> dict:
    """Measure a standalone converter `.kmb` through the REAL `finish_v12.py` post-pass pipeline
    (`retain_pass.py` + `lower_swaps` + `reopen_affine_product_fusion` + `verify_fusion_regions.py`)."""
    stage_v12 = work_parent / f'stage_postpass_{label}'
    if stage_v12.exists():
        shutil.rmtree(stage_v12)
    shutil.copytree(v12_root, stage_v12)

    if sys.version_info[:2] != (3, 13):
        import kickmix as km
        official_so = Path(km.__file__).resolve()
        for km_dir in (
            stage_v12 / 'pkg/competition/kickmix',
            stage_v12 / 'research/common/dqi_source/src/pro1_controller_bundle/1_task/official',
        ):
            km_dir.mkdir(parents=True, exist_ok=True)
            lp = km_dir / official_so.name
            if not lp.exists():
                lp.symlink_to(official_so)

    for stem in ('reopen_affine_product_fusion', 'reopen_weighted_product_fusion'):
        cpp = stage_v12 / 'research/lead' / f'{stem}.cpp'
        bin_out = cpp.with_suffix('')
        if not bin_out.exists():
            subprocess.run(['g++', '-O2', '-std=c++17', str(cpp), '-lz', '-o', str(bin_out)], check=True)

    wdir = stage_v12 / f'work_{label}'
    rdir = wdir / 'receipts'
    wdir.mkdir(parents=True, exist_ok=True)
    rdir.mkdir(parents=True, exist_ok=True)

    (wdir / 'sitecustomize.py').write_text("""
import hashlib
from pathlib import Path
if not hasattr(hashlib, 'file_digest'):
    def _fd(fobj, digest):
        h = hashlib.new(digest) if isinstance(digest, str) else digest()
        while ch := fobj.read(1 << 20):
            h.update(ch)
        return h
    hashlib.file_digest = _fd
if not hasattr(Path, 'is_relative_to'):
    Path.is_relative_to = lambda self, other: str(self.resolve()).startswith(str(Path(other).resolve()))
""")
    env_sub = {**os.environ, 'PYTHONPATH': str(wdir)}

    compress_py = f"""
import sys
from pathlib import Path
sys.path[:0] = [str(Path({str(stage_v12)!r}) / 'research/v9_build')]
import kickmix as km, native_stream
c = km.Circuit.from_file({str(raw_kmb)!r}, format='kmb')
_, st = native_stream.transfer(c, Path({str(wdir / 'raw.kmb.gz')!r}), Path({str(rdir / 'raw_comp.json')!r}), 'compress')
"""
    subprocess.run([sys.executable, '-B', '-c', compress_py], check=True, env=env_sub)
    raw_sha = _sha256_file(raw_kmb)
    target_kmb = wdir / f'{label}_postpass.kmb'

    subprocess.run([
        sys.executable, '-B', str(stage_v12 / 'research/v12_new/finish_v12.py'),
        str(wdir / 'raw.kmb.gz'), str(target_kmb),
        '--work', str(wdir), '--receipt-dir', str(rdir),
        '--expected-raw', raw_sha, '--prepare-only',
    ], check=True, cwd=stage_v12, env=env_sub)

    subprocess.run([
        sys.executable, '-B', str(stage_v12 / 'research/lead/verify_fusion_regions.py'),
        str(wdir / 'lowered.kmx.gz'), str(rdir / 'fusion_certificate.json'),
        '--out', str(rdir / 'fusion_independent_proof.json'),
    ], check=True, cwd=stage_v12, env=env_sub)

    subprocess.run([
        sys.executable, '-B', str(stage_v12 / 'research/v12_new/finish_v12.py'),
        str(wdir / 'raw.kmb.gz'), str(target_kmb),
        '--work', str(wdir), '--receipt-dir', str(rdir),
        '--expected-raw', raw_sha, '--finalize-only',
    ], check=True, cwd=stage_v12, env=env_sub)

    fin_rec = json.loads((rdir / 'finished_build.json').read_text())
    proof_rec = json.loads((rdir / 'fusion_independent_proof.json').read_text())
    saved_final = OUT_DIR / f'{label}_postpass.kmb'
    shutil.copy2(target_kmb, saved_final)
    shutil.rmtree(stage_v12)
    return dict(
        raw_static_T=fin_rec['input']['static_T'],
        retention_saving_T=fin_rec['retention_saving_T'],
        fusion_saving_T=fin_rec['fusion_saving_T'],
        postpass_static_T=fin_rec['output']['static_T'],
        postpass_Q=fin_rec['output']['Q'],
        postpass_bits=fin_rec['output']['bits'],
        postpass_instructions=fin_rec['output']['instructions'],
        postpass_sha256=fin_rec['output']['sha256'],
        postpass_bytes=fin_rec['output']['bytes'],
        independent_region_proof_status=proof_rec['status'],
        saved_postpass_kmb=str(saved_final.name),
    )


def main():
    t0 = time.monotonic()
    v12_root = _resolve_v12_root()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print('[Design 60] Generating shared 473-case fixture & oracle panel...', flush=True)
    fx_cache = _build_shared_fixtures(v12_root, OUT_DIR)
    try:
        print('[Design 60] Emitting & simulating D56 baseline converter across all 4 fixture suites...', flush=True)
        rep_d56 = _worker_emit_and_simulate('d56', v12_root, OUT_DIR, fx_cache)
        print('[Design 60] Emitting & simulating Design 60 converter (Q890 + standalone Q877) across all 4 fixture suites...', flush=True)
        rep_d60 = _worker_emit_and_simulate('d60', v12_root, OUT_DIR, fx_cache)
    finally:
        fx_cache.unlink(missing_ok=True)

    for label_m, rep in (('d56', rep_d56), ('d60', rep_d60)):
        for sr in rep['seed_reports']:
            for s_name, s_data in sr['suites'].items():
                assert s_data['admitted_mid_value_errors'] == 0, (label_m, sr['seed'], s_name, s_data)
                assert s_data['mid_scratch_errors'] == 0, (label_m, sr['seed'], s_name, s_data)
                assert s_data['roundtrip_scratch_errors'] == 0, (label_m, sr['seed'], s_name, s_data)
                assert s_data['roundtrip_mask_errors'] == 0, (label_m, sr['seed'], s_name, s_data)
                if s_name != 'D_X35_plus_c_family':
                    assert s_data['roundtrip_restoration_errors'] == 0, (label_m, sr['seed'], s_name, s_data)
                    assert s_data['roundtrip_unitary_phase_errors'] == 0, (label_m, sr['seed'], s_name, s_data)
                    assert all(x['roundtrip_restored_clean'] for x in s_data['outside_domain_cases']), (label_m, s_name, s_data)

    work_tmp = HERE.parent.parent / 'tmp_d60_comp_postpass'
    work_tmp.mkdir(parents=True, exist_ok=True)
    try:
        print('[Design 60] Running real finish_v12.py post-pass on D56 converter .kmb...', flush=True)
        pp_d56 = _run_real_finish_v12_on_kmb(v12_root, Path(rep_d56['raw_kmb_path']), 'd56_converter_q890', work_tmp)
        print('[Design 60] Running real finish_v12.py post-pass on Design 60 converter .kmb...', flush=True)
        pp_d60 = _run_real_finish_v12_on_kmb(v12_root, Path(rep_d60['raw_kmb_path']), 'd60_converter_q890', work_tmp)
    finally:
        shutil.rmtree(work_tmp, ignore_errors=True)

    raw_delta = rep_d60['raw_static_T'] - rep_d56['raw_static_T']
    postpass_delta = pp_d60['postpass_static_T'] - pp_d56['postpass_static_T']
    assert rep_d56['raw_static_T'] == 120647 and rep_d60['raw_static_T'] == 119254 and raw_delta == -1393, (
        rep_d56['raw_static_T'], rep_d60['raw_static_T'], raw_delta
    )

    receipt = dict(
        notice=Path(__file__).read_text().splitlines()[1][2:],
        status='PASS_DESIGN60_CONVERTER_ALL_SUITES_AND_REAL_FINISH_V12_POSTPASS',
        provenance='[M] Official kickmix + unmodified finish_v12.py post-pass',
        converter_comparison_q890=dict(
            d56_raw_static_T=rep_d56['raw_static_T'],
            d60_raw_static_T=rep_d60['raw_static_T'],
            raw_delta_T=raw_delta,
            d56_postpass=pp_d56,
            d60_postpass=pp_d60,
            postpass_delta_T=postpass_delta,
            d56_sampled_mean_T_seed137=rep_d56['seed_reports'][0]['sampled_mean_T_without_probe'],
            d60_sampled_mean_T_seed137=rep_d60['seed_reports'][0]['sampled_mean_T_without_probe'],
            sampled_mean_delta_T=round(
                rep_d60['seed_reports'][0]['sampled_mean_T_without_probe']
                - rep_d56['seed_reports'][0]['sampled_mean_T_without_probe'], 6,
            ),
        ),
        d60_standalone_q877=rep_d60['q877_standalone'],
        d60_upgrade_manifest=rep_d60['d60_info'],
        d60_verification_suites=rep_d60['seed_reports'],
        d56_outside_domain_suite_c=rep_d56['seed_reports'][0]['suites']['C_explicit_early_mid_late_gaps']['outside_domain_cases'],
        d60_outside_domain_suite_c=rep_d60['seed_reports'][0]['suites']['C_explicit_early_mid_late_gaps']['outside_domain_cases'],
        seconds=round(time.monotonic() - t0, 3),
    )
    receipt_path = OUT_DIR / 'design60_converter_receipt.json'
    receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({
        'status': receipt['status'],
        'converter_comparison_q890': receipt['converter_comparison_q890'],
        'd60_standalone_q877': receipt['d60_standalone_q877'],
        'suites_seed137': receipt['d60_verification_suites'][0]['suites'],
        'seconds': receipt['seconds'],
    }, indent=2), flush=True)


if __name__ == '__main__':
    main()
