# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Enumerate all64 affine carry policies for the last two half-product rows.

Mask bits0,1,2 select q,p,constant respectively. Row8 uses D0*L(q8,p),
and row9 uses L(q9,p). Earlier rows and the floor seed stay unchanged.
Physical modular checks cover every normalized input; rational common-shift
ranking covers every official input. Neither is a native circuit proof.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path
import numpy as np
import precision_sensitivity as ps
import root12_half_product as hp
import root12_half_rounding as hr


def affine(mask, q, p):
    assert 0 <= mask < 8
    return (q if mask & 1 else 0) ^ (p if mask & 2 else 0) ^ ((mask >> 2) & 1)


def prefix_word(D, seed, h):
    D = np.asarray(D, np.int64)
    word = (np.asarray(seed, np.int64) & 31) | ((np.asarray(h, np.int64) & 1023) << 5)
    word ^= 1 << 14
    p = (D >> 8) & 1
    for i in range(8):
        q = (word >> (5 + i)) & 1
        shift = 8 - i
        source = D >> (shift + 1)
        upper = (D >> shift) & 1
        lower = (D >> (shift - 1)) & 1
        carry = ((lower ^ upper) * (q ^ p ^ 1)) ^ upper
        mask = (1 << (5 + i)) - 1
        word = (word & ~mask) | ((word + (1 - 2 * q) * (source + carry)) & mask)
    return word


def finish_word(D, prefix, carry8_mask, carry9_mask):
    D = np.asarray(D, np.int64)
    p = (D >> 8) & 1
    q8 = (prefix >> 13) & 1
    c8 = (D & 1) * affine(carry8_mask, q8, p)
    word = (prefix & ~8191) | ((prefix + (1 - 2 * q8) * ((D >> 1) + c8)) & 8191)
    q9 = (word >> 14) & 1
    c9 = affine(carry9_mask, q9, p)
    word = (word & ~16383) | ((word + (1 - 2 * q9) * (D + c9)) & 16383)
    return word ^ (1 << 14)


def product_word(D, seed, h, carry8_mask=3, carry9_mask=0):
    return finish_word(D, prefix_word(D, seed, h), carry8_mask, carry9_mask)


def closed_delta(D, h, carry8_mask, carry9_mask):
    D = np.asarray(D, np.int64)
    q = np.asarray(h, np.int64) + 512
    p = (D >> 8) & 1
    q8, q9 = (q >> 8) & 1, (q >> 9) & 1
    old8 = (D & 1) * (q8 ^ p)
    new8 = (D & 1) * affine(carry8_mask, q8, p)
    new9 = affine(carry9_mask, q9, p)
    return (1 - 2 * q8) * (new8 - old8) + (1 - 2 * q9) * new9


def balanced_u(D, seed, h, carry8_mask=3, carry9_mask=0):
    return hr.balanced_u(D, seed, h, 0, True) + closed_delta(D, h, carry8_mask, carry9_mask)


def delta_table(carry8_mask, carry9_mask):
    pattern = np.arange(16, dtype=np.int64)
    d0, p, q8, q9 = pattern & 1, (pattern >> 1) & 1, (pattern >> 2) & 1, (pattern >> 3) & 1
    return ((1 - 2*q8) * d0 * (affine(carry8_mask, q8, p) - (q8 ^ p))
            + (1 - 2*q9) * affine(carry9_mask, q9, p))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    started = time.time()
    _, _, oracle = ps.ra.load_everything()
    Dtable = np.asarray(oracle._model.MODEL['C'], np.int64) // 2
    seedtable = np.asarray(oracle._model.MODEL['U0'], np.int64)
    policies = [(m8, m9) for m8 in range(8) for m9 in range(8)]
    checks = []
    hashes = []
    for m8, m9 in policies:
        checks.append({'carry8_mask': m8, 'carry9_mask': m9, 'normalized_inputs': 0,
                       'physical_closed_delta_mismatches': 0, 'closed_range_failures': 0,
                       'top_retirement_failures': 0, 'seed_overflows': 0,
                       'seed_LSB_identity_failures': 0, 'first_failure_n': None,
                       'Uprime_min': 100000, 'Uprime_max': -100000})
        hashes.append(hashlib.sha256())
    for lo in range(1 << 20, 1 << 22, 65536):
        n = np.arange(lo, min(lo + 65536, 1 << 22), dtype=np.int64)
        Q = np.sqrt(16*n).astype(np.int64)
        assert np.all(Q*Q <= 16*n) and np.all((Q+1)*(Q+1) > 16*n)
        v = Q - 4096
        d = 2*Q + 1
        h = (64*n - d*d) // 64
        D, oldseed = Dtable[v], seedtable[v]
        seed = oldseed // 2
        prefix = prefix_word(D, seed, h)
        q, p = h + 512, (D >> 8) & 1
        base = hp.balanced_u(D, seed, h) + ((q >> 9) & 1) + p - 1
        assert np.array_equal(product_word(D, seed, h, 3, 0), hr.product_word(D, seed, h, 0, True))
        badseed = (seed < -16) | (seed >= 16)
        badidentity = (oldseed & 1) != (1 ^ ((D >> 11) & 1) ^ p)
        for index, (m8, m9) in enumerate(policies):
            word = finish_word(D, prefix, m8, m9)
            physical = hp.signed_u(word)
            closed = base + closed_delta(D, h, m8, m9)
            mismatch = physical != closed
            wrap = (closed < -8192) | (closed >= 8192)
            top = (((word >> 14) ^ (word >> 13)) & 1) != 1
            row = checks[index]
            row['normalized_inputs'] += len(n)
            for name, mask in [('physical_closed_delta_mismatches', mismatch), ('closed_range_failures', wrap),
                               ('top_retirement_failures', top), ('seed_overflows', badseed),
                               ('seed_LSB_identity_failures', badidentity)]:
                row[name] += int(mask.sum())
            bad = mismatch | wrap | top | badseed | badidentity
            if bad.any() and row['first_failure_n'] is None:
                row['first_failure_n'] = int(n[np.flatnonzero(bad)[0]])
            row['Uprime_min'] = min(row['Uprime_min'], int(closed.min()))
            row['Uprime_max'] = max(row['Uprime_max'], int(closed.max()))
            hashes[index].update(physical.astype('<i8').tobytes())
    for row, digest in zip(checks, hashes):
        row['normalized_physical_Uprime_sha256'] = digest.hexdigest()
        row['physical_invariants_pass'] = row['first_failure_n'] is None
    print(json.dumps({'normalized_checks_complete': True,
                      'physically_valid_policies': sum(row['physical_invariants_pass'] for row in checks),
                      'seconds': time.time() - started}), flush=True)

    # Exact grouping of the finite policy deltas; only the sqrt-based ranking
    # target/tolerance is binary64, as in the supplied policy screen.
    count = ps.ra.MAX_X
    base = np.empty(count, np.int16)
    patterns = np.empty(count, np.int8)
    target = np.empty(count, np.float64)
    tol = np.empty(count, np.float64)
    group_low = np.full(16, -np.inf)
    group_high = np.full(16, np.inf)
    for lo in range(0, count, 65536):
        hi = min(lo + 65536, count)
        xs = np.arange(lo + 1, hi + 1, dtype=np.uint64)
        _, ch = oracle._model.phase_units(xs, return_chart=True)
        D, h = np.asarray(ch['D'], np.int64), np.asarray(ch['h'], np.int64)
        seed = np.asarray(ch['seed'], np.int64) // 2
        q, p = h + 512, (D >> 8) & 1
        base[lo:hi] = hr.balanced_u(D, seed, h, 0, True)
        patterns[lo:hi] = ((D & 1) | (p << 1) | (((q >> 8) & 1) << 2) | (((q >> 9) & 1) << 3))
        d = 2 * np.asarray(ch['v'], np.int64) + 8193
        n = np.asarray(ch['n'], np.int64)
        target[lo:hi] = (2.0**23) * d / np.sqrt(n) - 2.0**26
        tol[lo:hi] = 4 * (1 + target[lo:hi] / (2.0**26))
        difference = target[lo:hi] - base[lo:hi]
        for pattern in range(16):
            select = patterns[lo:hi] == pattern
            if select.any():
                group_low[pattern] = max(group_low[pattern], float(np.max(difference[select] - tol[lo:hi][select])))
                group_high[pattern] = min(group_high[pattern], float(np.min(difference[select] + tol[lo:hi][select])))
    ranked = []
    for row in checks:
        if not row['physical_invariants_pass']:
            continue
        m8, m9 = row['carry8_mask'], row['carry9_mask']
        delta = delta_table(m8, m9)
        low, high = float(np.max(group_low - delta)), float(np.min(group_high - delta))
        shift, margin = (low + high) / 2, (high - low) / 2
        value = base + delta[patterns]
        relative = np.abs(value + shift - target) / tol
        worst = int(np.argmax(relative))
        ranked.append({'carry8_mask': m8, 'carry9_mask': m9,
                       'common_Uprime_shift': shift, 'minimum_Uprime_margin': margin,
                       'rational_violations_after_common_shift': int(np.sum(relative > 1)),
                       'worst_relative_error': float(relative[worst]), 'worst_x': worst + 1,
                       'official_domain_Uprime_sha256': hashlib.sha256(value.astype('<i8').tobytes()).hexdigest()})
    ranked.sort(key=lambda row: (-row['minimum_Uprime_margin'], row['rational_violations_after_common_shift']))
    base_row = next(row for row in ranked if (row['carry8_mask'], row['carry9_mask']) == (3, 0))
    assert abs(base_row['minimum_Uprime_margin'] - 0.12157399949513148) < 1e-12
    assert base_row['official_domain_Uprime_sha256'] == '5bfc9551a09acf1df683bd8094191c46f5ae47ecc5c5dc36b1ea63a69c422943'
    report = {'copyright': Path(__file__).read_text().splitlines()[0][2:],
              'status': 'ALL64_FINAL_CARRY_PHYSICAL_AND_COMMON_SHIFT_RANKING_ONLY',
              'mask_convention': 'bit0=q, bit1=p=D8, bit2=constant',
              'carry8': 'D0 * affine(mask8,q8,p)', 'carry9': 'affine(mask9,q9,p)',
              'base_policy': [3, 0], 'earlier_rounding_mask': 0, 'seed_mode': 'floor',
              'normalized_physical_inputs_per_policy': 3 * (1 << 20),
              'official_ranking_inputs': count, 'policies_tested': 64,
              'physical_valid_count': len(ranked), 'physical_checks': checks,
              'base_ranking': base_row, 'ranked_valid_policies': ranked,
              'rank_margin_arithmetic': 'binary64 favorable rational/common-Uprime-shift rank only',
              'native_cost_hypothesis': 'Row8 at most one AND; row9 affine carry; no native cost or ownership proof here',
              'native_circuit_or_phase_proved': False, 'salt_panels_or_submissions': 0,
              'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'old_product_source_sha256': hashlib.sha256(Path(hr.__file__).read_bytes()).hexdigest(),
              'seconds': time.time() - started}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=2) + '\n')
    a.out.with_name(a.out.stem + '_source.py').write_text(Path(__file__).read_text())
    print(json.dumps({'best': ranked[:8], 'physical_valid_count': len(ranked),
                      'seconds': report['seconds']}, indent=2), flush=True)


if __name__ == '__main__':
    main()
