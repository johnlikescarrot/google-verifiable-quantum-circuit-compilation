# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Full-domain phase38 model for the root12 half-numerator arithmetic.

This proves numerical accuracy only; native resource and all-branch proofs
are separate requirements. No official salt panels are run.
"""
from pathlib import Path
import argparse
import hashlib
import json
import time
import numpy as np
from scipy.optimize import linprog
import precision_sensitivity as ps
import root12_half_rounding as hr
from root11_extra_bit_phase import exact_screen

NOTICE = 'Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'


def phase_word38(v, U, exponent, extra_k=1, extra_start=27, k_overrides=None):
    d = 8193 + 2*v
    product = U & 32767
    r = 4096-d
    phase = np.full(len(v), -((1 << 38)-(1 << 30)), dtype=np.int64)
    for j in range(9, 37):
        sign = (r < 0).astype(np.int64)
        phase -= sign << (38-j)
        if j <= 23:
            bit = (product >> (23-j)) & 1
            if j == 9:
                bit = -bit
            raw = 2*r + (2*sign-1)*d + bit
        elif j == 24:
            raw = 2*r + (2*sign-1)*d
        else:
            cut = min(11, max(0, j-26)+extra_k) if extra_k and j >= extra_start else (j-26 if j >= 28 else 0)
            if k_overrides:
                cut = int(k_overrides.get(str(j), k_overrides.get(j, cut)))
            V = d//2
            A = (((V >> (cut+1))+((V >> cut) & 1)) << (cut+1))-(V & 1) if cut else V
            u = (r-1)//2
            raw = 2*(2*u+sign+(2*sign-1)*A)+1
        nextu = ((raw//2+8192) & 16383)-8192
        r = 2*nextu+(raw & 1)
    phase -= (r < 0).astype(np.int64)*2
    p = (phase-1) & ((1 << 38)-1)
    return ((p << exponent)+(p >> (28-exponent))) & ((1 << 38)-1)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--extra-k', type=int, choices=(0, 1), default=1)
    ap.add_argument('--extra-start', type=int, default=27)
    ap.add_argument('--k-overrides', default='{}')
    ap.add_argument('--rounds', type=int, default=30)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    overrides = json.loads(a.k_overrides)
    started = time.monotonic()
    _, _, oracle = ps.ra.load_everything()
    n = ps.ra.MAX_X
    F = np.zeros((n, 35), np.int8)
    fixed = np.zeros(n, np.int64)
    target = np.empty(n, np.uint64)
    tol = np.empty(n, np.uint64)
    product_hash, word_hash = hashlib.sha256(), hashlib.sha256()
    mismatch = top = seedbad = seedparity = 0
    for lo in range(0, n, 65536):
        hi = min(lo+65536, n)
        x = np.arange(lo+1, hi+1, dtype=np.uint64)
        _, chart = oracle._model.phase_units(x, return_chart=True)
        v = np.asarray(chart['v'], np.int64)
        h = np.asarray(chart['h'], np.int64)
        D = np.asarray(chart['D'], np.int64)
        k = np.asarray(chart['flags'], np.int64)
        old_seed = np.asarray(chart['seed'], np.int64)
        seed = old_seed//2
        product = hr.product_word(D, seed, h, 0, True)
        u = ((product+8192) & 16383)-8192
        mismatch += int(np.sum(u != hr.balanced_u(D, seed, h, 0, True)))
        top += int(np.sum((((product >> 14) ^ (product >> 13)) & 1) != 1))
        seedbad += int(np.sum((seed < -16) | (seed >= 16)))
        seedparity += int(np.sum((old_seed & 1) != (1 ^ ((D >> 11) & 1) ^ ((D >> 8) & 1))))
        product_hash.update(u.astype('<i8').tobytes())
        word = phase_word38(v, 2*u, k, a.extra_k, a.extra_start, overrides)
        word_hash.update(word.astype('<u8').tobytes())
        z = word & ((1 << 28)-1)
        p = ((z >> k) | (z << (28-k))) & ((1 << 28)-1)
        w = p >> 1
        r = ((w << k) | (w >> (27-k))) & ((1 << 27)-1)
        corr = r & ((1 << np.minimum(k, 10))-1)
        for j in range(27):
            F[lo:hi, j] = (r >> j) & 1
        for j in range(7):
            F[lo:hi, 27+j] = (corr >> j) & 1
        F[lo:hi, 34] = 1
        for j in (7, 8, 9):
            fixed[lo:hi] += ((corr >> j) & 1)*(1 << (40+j))
        target[lo:hi], tol[lo:hi] = ps.ra.reference(x)
    assert mismatch == top == seedbad == seedparity == 0, (mismatch, top, seedbad, seedparity)
    old = [1 << (13+j) for j in range(27)] + [1 << (40+j) for j in range(7)] + [0]
    baseline, e0raw, _ = exact_screen(F, fixed, target, tol, old)
    unit = float(1 << 27)
    e0, tt = e0raw.astype(float)/unit, tol.astype(float)/unit
    del e0raw
    report = dict(notice=NOTICE, status='ROOT12_HALF_PHASE38_MODEL_ONLY', full_domain_inputs=n,
                  extra_k=a.extra_k, extra_start=a.extra_start, k_overrides=overrides,
                  rounding_mask=0, last_zero=True, phase_word_units=38, phase_ring_bits=27,
                  physical_closed_form_mismatches=mismatch, top_retirement_failures=top,
                  seed_overflows=seedbad, seed_LSB_identity_failures=seedparity,
                  half_U_sha256=product_hash.hexdigest(), integer_phase_word38_sha256=word_hash.hexdigest(),
                  source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  native_whole_circuit_built=False, official_salt_panels_run=0, baseline=baseline)
    print('INITIAL', json.dumps(report), flush=True)
    active = set(np.argpartition(tt-np.abs(e0), 4000)[:4000].tolist())
    history = []
    for iteration in range(a.rounds):
        idx = np.asarray(sorted(active), np.int64)
        matrix = F[idx, :34].astype(float)
        ones = np.ones((len(idx), 1))
        upper = np.vstack([np.hstack([matrix, ones]), np.hstack([-matrix, ones])])
        bounds = np.r_[tt[idx]-e0[idx], tt[idx]+e0[idx]]
        objective = np.zeros(35)
        objective[-1] = -1
        solved = linprog(objective, A_ub=upper, b_ub=bounds, bounds=[(None, None)]*35, method='highs')
        assert solved.status == 0, solved.message
        adjust, margin = solved.x[:-1], float(solved.x[-1])
        errors = e0.copy()
        for lo in range(0, n, 100000):
            hi = min(lo+100000, n)
            errors[lo:hi] += F[lo:hi, :34].astype(float) @ adjust
        slack = tt-np.abs(errors)
        actual = float(slack.min())
        row = dict(iteration=iteration, active_inputs=len(idx), LP_margin_units37=margin,
                   full_domain_margin_units37=actual)
        history.append(row)
        print('LP', json.dumps(row), flush=True)
        if actual >= margin-1e-7:
            break
        active.update(np.argpartition(slack, 3000)[:3000].tolist())
    angles = [old[i]+int(round(adjust[i]*(1 << 13))) for i in range(34)] + [0]
    screen, _, phase = exact_screen(F, fixed, target, tol, angles)
    rotations = sum(bool(value % (1 << 47)) for value in angles)
    report.update(status='EXACT_ALL_INPUT_HALF_NUMERATOR_PHASE38_MODEL_ONLY', refit=screen,
                  new_angles_units50=angles, generic_rotations=rotations,
                  rotation_charge=ps.ra.rotation_charge(screen['minimum_margin_units64'], rotations)[0] if screen['minimum_margin_units64'] > 0 else None,
                  LP_converged=actual >= margin-1e-7, history=history,
                  phase50_sha256=hashlib.sha256(phase.astype('<u8').tobytes()).hexdigest(),
                  seconds=time.monotonic()-started)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=2)+'\n')
    print('RESULT', json.dumps({k:v for k,v in report.items() if k not in ('new_angles_units50', 'history')}), flush=True)


if __name__ == '__main__':
    main()
