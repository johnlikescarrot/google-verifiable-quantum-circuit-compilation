# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Record independent within-cell obstructions for the half-C14 table refit.

Two points in one correction cell receive the same correction and shift.
Their disjoint rational intervals therefore obstruct that cell independently
of the global interval-union optimizer. Witness values are recomputed with
80-digit Decimal square roots. This is a rational-model obstruction, not a
claim about native divider error or arbitrary changes to the frozen tables.
"""

from decimal import Decimal, localcontext
from itertools import product as cartesian_product
from pathlib import Path
import argparse
import hashlib
import json

import numpy as np

from refit_root11_half_correction_chem import NOTICE, batches, optimize
from screen_root11_half_numerator import balanced, product


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def toy_optimizer_audit():
    rng = np.random.default_rng(20261113)
    maximum_difference = 0.0
    for _ in range(40):
        lower = rng.normal(size=(5, 3))
        upper = lower + rng.uniform(0.01, 5, size=(5, 3))
        result = optimize(np.ones(5, np.int64), np.zeros((5, 3, 4), np.int64),
                          lower, upper, [-1, 0, 1], [-1, 0, 1])
        brute = max((min(upper[cell, index] for cell, index in enumerate(indices)) -
                     max(lower[cell, index] for cell, index in enumerate(indices))) / 2
                    for indices in cartesian_product(range(3), repeat=5))
        difference = abs(brute - result["minimum_Uprime_margin"])
        maximum_difference = max(maximum_difference, difference)
        assert difference < 1e-12
    return dict(status="PASS", families=40, exhaustive_tables_per_family=243,
                maximum_margin_difference=maximum_difference)


def decimal_endpoint(n, u, sign):
    with localcontext() as context:
        context.prec = 80
        nd = Decimal(n)
        q = int((4 * nd).sqrt())
        assert q * q <= 4 * n < (q + 1) * (q + 1)
        ideal = Decimal(2**23) * (2 * q + 1) / nd.sqrt() - Decimal(2**25)
        tolerance = 2 * (1 + ideal / Decimal(2**25))
        return ideal - u + sign * tolerance


def audit(path):
    report = json.loads(path.read_text())
    source = Path(report["contract"])
    assert digest(source) == report["contract_sha256"]
    record = json.loads(source.read_text())
    case = next(case for case in report["cases"]
                if case["family"] == "complete_seed_and_p_sign_family")
    values = report["correction_values"]
    index_of = {delta: index for index, delta in enumerate(values)}
    lower = report["common_shift_lower_by_cell_delta"]
    upper = report["common_shift_upper_by_cell_delta"]
    care = [cell for cell, count in enumerate(report["care_counts"]) if count]
    cell_bounds = []
    for cell in care:
        allowed = case["physically_admissible_values_per_cell"][cell]
        bound = max((upper[cell][index_of[delta]] - lower[cell][index_of[delta]]) / 2
                    for delta in allowed)
        cell_bounds.append((bound, cell))
    bound, cell = min(cell_bounds)
    allowed = case["physically_admissible_values_per_cell"][cell]
    delta = min(allowed, key=lambda value: (abs(value), value))
    max_lower = (-float("inf"), None)
    min_upper = (float("inf"), None)
    for n, v, h, region, p, c, base, ideal, tolerance in batches(record, 65536):
        select = region == cell
        if not np.any(select):
            continue
        n, c, base, h, p = n[select], c[select], base[select], h[select], p[select]
        ideal, tolerance = ideal[select], tolerance[select]
        seed = base + delta
        word = product(c, seed, h)
        u = ((word + 8192) & 16383) - 8192
        assert np.all(u == balanced(c, seed, h))
        assert np.all((((word >> 14) ^ (word >> 13)) & 1) == 1)
        assert np.all((seed >= -8) & (seed <= 7))
        assert np.all(p == (1 ^ ((seed >> 3) & 1)))
        lows = ideal - u - tolerance
        highs = ideal - u + tolerance
        for target, array, maximize in (("lower", lows, True), ("upper", highs, False)):
            index = int(np.argmax(array) if maximize else np.argmin(array))
            candidate = dict(normalized_input=int(n[index]), Uprime=int(u[index]),
                             C=int(c[index]), base_half_seed=int(base[index]),
                             seed=int(seed[index]), h=int(h[index]), p=int(p[index]))
            if target == "lower" and array[index] > max_lower[0]:
                max_lower = (float(array[index]), candidate)
            if target == "upper" and array[index] < min_upper[0]:
                min_upper = (float(array[index]), candidate)
    left = decimal_endpoint(max_lower[1]["normalized_input"], max_lower[1]["Uprime"], -1)
    right = decimal_endpoint(min_upper[1]["normalized_input"], min_upper[1]["Uprime"], +1)
    with localcontext() as context:
        context.prec = 80
        separation = left - right
        margin_upper = -separation / 2
    assert separation > 0
    assert abs(float(margin_upper) - bound) < 1e-7
    # Under every physical choice, the balanced numerator changes by delta only.
    baseline = index_of[delta]
    max_translation_error = max(
        max(abs(lower[cell][index_of[other]] - (lower[cell][baseline] - other + delta)),
            abs(upper[cell][index_of[other]] - (upper[cell][baseline] - other + delta)))
        for other in allowed)
    assert max_translation_error < 1e-12
    return dict(
        report=str(path.resolve()), report_sha256=digest(path),
        immutable_source_contract=str(source), immutable_source_contract_sha256=digest(source),
        complete_refit_minimum_Uprime_margin=case["minimum_Uprime_margin"],
        bottleneck_cell=cell, allowed_integer_corrections=allowed,
        witness_correction=delta,
        cells_with_negative_individual_maximum_margin=sum(value < 0 for value, _ in cell_bounds),
        cell_margin_upper_bound_binary64=bound,
        maximum_shift_translation_error_binary64=max_translation_error,
        lower_bound_witness=max_lower[1], upper_bound_witness=min_upper[1],
        witness_lower_endpoint_80digit=str(left), witness_upper_endpoint_80digit=str(right),
        interval_separation_80digit=str(separation),
        cell_margin_upper_bound_80digit=str(margin_upper),
        conclusion=("These two normalized inputs belong to the same cell. Every physically valid "
                    "integer correction shifts both exact balanced numerators equally. Their "
                    "rational accuracy intervals are disjoint for every common shift, so this "
                    "frozen-C/A/S table family has no positive rational margin."),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports", type=Path, nargs="+", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    results = [audit(path) for path in args.reports]
    report = dict(notice=NOTICE, status="RATIONAL_TABLE_FAMILY_OBSTRUCTIONS_REPRODUCED",
                  decimal_precision=80, optimizer_toy_audit=toy_optimizer_audit(), cases=results,
                  native_circuit_built=False, native_phase_proved=False,
                  source_sha256=digest(__file__),
                  refit_source_sha256=digest(Path(__file__).with_name("refit_root11_half_correction_chem.py")))
    args.out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
