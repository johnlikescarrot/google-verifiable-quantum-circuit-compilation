# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Full-domain numerical angle fit for an own 64-row coefficient contract.

This checks integer arithmetic and phase accuracy. It is not a native circuit
proof or a resource claim. No official verification panels are run.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time
import numpy as np
from scipy.optimize import linprog

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'fusion'))
import coefficient64 as c64
import precision_sensitivity as ps
import product_precision as full
import root12_half_product as half_base
import root12_half_rounding as half
from refit_half_phase38 import phase_word38
from root11_extra_bit_phase import exact_screen


def calculate_word(v, h, k, D, seed, product_mode, phase_bits, extra_k, extra_start, return_masks=False):
    if product_mode == 'half':
        physical = half.product_word(D, seed // 2, h, 0, True)
        u = half_base.signed_u(physical)
        desired = half.balanced_u(D, seed // 2, h, 0, True)
        top_bad = (((physical >> 14) ^ (physical >> 13)) & 1) != 1
        seed_bad = (seed // 2 < -16) | (seed // 2 >= 16)
        U = 2 * u
    else:
        physical = full.product_word(D, seed, h)
        u = full.signed_u(physical)
        desired = half_base.balanced_u(2 * D, seed, h)
        top_bad = ~full.high_retirement_valid(physical)
        seed_bad = (seed < -32) | (seed >= 32)
        U = u
    if phase_bits == 38:
        word = phase_word38(v, U, k, extra_k, extra_start)
    else:
        word = ps.coarse_word(v, U, k, extra_k=extra_k, extra_start=extra_start)
    if return_masks:
        return word, u, u != desired, top_bad, seed_bad
    return word, u, int(np.sum(u != desired)), int(np.sum(top_bad)), int(np.sum(seed_bad))


def word_features(word, k, phase_bits):
    ring = phase_bits - 11
    z = word & ((1 << (ring+1))-1)
    p = ((z >> k) | (z << (ring+1-k))) & ((1 << (ring+1))-1)
    w = p >> 1
    r = ((w << k) | (w >> (ring-k))) & ((1 << ring)-1)
    corr = r & ((1 << np.minimum(k, 10))-1)
    F = np.zeros((len(word), ring+8), np.int8)
    for j in range(ring):
        F[:, j] = (r >> j) & 1
    for j in range(7):
        F[:, ring+j] = (corr >> j) & 1
    F[:, -1] = 1
    fixed = np.zeros(len(word), np.int64)
    for j in (7, 8, 9):
        fixed += ((corr >> j) & 1) * (1 << (40+j))
    return F, fixed


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--table', type=Path, required=True)
    ap.add_argument('--product', choices=('full', 'half'), required=True)
    ap.add_argument('--phase-bits', type=int, choices=(37, 38), required=True)
    ap.add_argument('--extra-k', type=int, choices=(0, 1), default=1)
    ap.add_argument('--extra-start', type=int, default=27)
    ap.add_argument('--rounds', type=int, default=30)
    ap.add_argument('--initial-angles', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    began = time.monotonic()
    contract = json.loads(a.table.read_text())
    Dtable = np.asarray(contract['D'], np.int64)
    seedtable = np.asarray(contract['seed_full'], np.int64)
    roots = np.arange(4096, dtype=np.int64)
    A = np.asarray(contract['A'], np.int64)
    S = np.asarray(contract['S'], np.int64)
    rebuilt = c64.coefficient(A[roots >> 6], S[roots >> 6], roots,
                              contract['coefficient_storage_bits']) * contract['coefficient_scale']
    assert np.array_equal(rebuilt, Dtable)
    assert np.array_equal(c64.seed_full(roots, Dtable), seedtable)
    assert np.all((seedtable & 1) == (1 ^ ((Dtable >> 11) & 1) ^ ((Dtable >> 8) & 1)))
    _, _, oracle = ps.ra.load_everything()
    n = ps.ra.MAX_X
    ring = a.phase_bits-11
    nr = ring+7
    F = np.zeros((n, nr+1), np.int8)
    fixed = np.zeros(n, np.int64)
    target = np.empty(n, np.uint64)
    tol = np.empty(n, np.uint64)
    word_hash, product_hash = hashlib.sha256(), hashlib.sha256()
    mismatch = top_bad = seed_bad = 0
    for lo in range(0, n, 65536):
        hi = min(n, lo+65536)
        x = np.arange(lo+1, hi+1, dtype=np.uint64)
        _, chart = oracle._model.phase_units(x, return_chart=True)
        v, h, k = [np.asarray(chart[name], np.int64) for name in ('v', 'h', 'flags')]
        word, u, bad, top, sb = calculate_word(v, h, k, Dtable[v], seedtable[v],
                                             a.product, a.phase_bits, a.extra_k, a.extra_start)
        mismatch += bad
        top_bad += top
        seed_bad += sb
        F[lo:hi], fixed[lo:hi] = word_features(word, k, a.phase_bits)
        target[lo:hi], tol[lo:hi] = ps.ra.reference(x)
        word_hash.update(word.astype('<u8').tobytes())
        product_hash.update(u.astype('<i8').tobytes())
    report = dict(notice=c64.NOTICE, status='NUMERICAL64_ROW_PHASE_FIT_ONLY',
                  full_domain_inputs=n, table=str(a.table.resolve()),
                  table_sha256=hashlib.sha256(a.table.read_bytes()).hexdigest(),
                  product_mode=a.product, phase_bits=a.phase_bits, phase_ring_bits=ring,
                  extra_k=a.extra_k, extra_start=a.extra_start,
                  coefficient_storage_bits=contract['coefficient_storage_bits'],
                  even_slope=contract['even_slope'],
                  product_closed_form_mismatches=mismatch,
                  top_retirement_failures=top_bad, seed_overflows=seed_bad,
                  seed_LSB_identity_failures=0,
                  integer_phase_word_sha256=word_hash.hexdigest(),
                  product_U_sha256=product_hash.hexdigest(),
                  source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  native_whole_circuit_built=False, official_salt_panels_run=0)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    if mismatch or top_bad or seed_bad:
        report['status'] = 'NUMERICAL_PHYSICAL_INVARIANT_FAILURE'
        a.out.write_text(json.dumps(report, indent=2)+'\n')
        print(json.dumps(report), flush=True)
        return
    old = [1 << (40-ring+j) for j in range(ring)] + [1 << (40+j) for j in range(7)] + [0]
    if a.initial_angles:
        old = json.loads(a.initial_angles.read_text())['new_angles_units50']
        assert len(old) == nr+1
    baseline, e0raw, _ = exact_screen(F, fixed, target, tol, old)
    unit = float(1 << 27)
    e0, tt = e0raw.astype(float)/unit, tol.astype(float)/unit
    del e0raw
    report['baseline'] = baseline
    print('INITIAL', json.dumps(report), flush=True)
    active = set(np.argpartition(tt-np.abs(e0), 4000)[:4000].tolist())
    history = []
    for iteration in range(a.rounds):
        idx = np.asarray(sorted(active), np.int64)
        matrix = F[idx, :nr].astype(float)
        ones = np.ones((len(idx), 1))
        upper = np.vstack([np.hstack([matrix, ones]), np.hstack([-matrix, ones])])
        bounds = np.r_[tt[idx]-e0[idx], tt[idx]+e0[idx]]
        objective = np.zeros(nr+1)
        objective[-1] = -1
        solved = linprog(objective, A_ub=upper, b_ub=bounds,
                         bounds=[(None, None)]*(nr+1), method='highs')
        assert solved.status == 0, solved.message
        adjust, margin = solved.x[:-1], float(solved.x[-1])
        errors = e0.copy()
        for lo in range(0, n, 100000):
            hi = min(n, lo+100000)
            errors[lo:hi] += F[lo:hi, :nr].astype(float) @ adjust
        slack = tt-np.abs(errors)
        actual = float(slack.min())
        row = dict(iteration=iteration, active_inputs=len(idx), LP_margin_units37=margin,
                   full_domain_margin_units37=actual, seconds=time.monotonic()-began)
        history.append(row)
        print('LP', json.dumps(row), flush=True)
        if actual >= margin-1e-7:
            break
        active.update(np.argpartition(slack, 3000)[:3000].tolist())
    angles = [old[i]+int(round(adjust[i]*(1 << 13))) for i in range(nr)] + [0]
    screen, _, phase = exact_screen(F, fixed, target, tol, angles)
    rotations = sum(bool(value % (1 << 47)) for value in angles)
    report.update(status='EXACT_ALL_INPUT64_ROW_NUMERICAL_MODEL_ONLY', refit=screen,
                  new_angles_units50=angles, generic_rotations=rotations,
                  rotation_charge=ps.ra.rotation_charge(screen['minimum_margin_units64'], rotations)[0]
                  if screen['minimum_margin_units64'] > 0 else None,
                  LP_converged=actual >= margin-1e-7, history=history,
                  phase50_sha256=hashlib.sha256(phase.astype('<u8').tobytes()).hexdigest(),
                  seconds=time.monotonic()-began)
    a.out.write_text(json.dumps(report, indent=2)+'\n')
    print('RESULT', json.dumps({k:v for k,v in report.items()
                                if k not in ('new_angles_units50', 'history')}), flush=True)


if __name__ == '__main__':
    main()
