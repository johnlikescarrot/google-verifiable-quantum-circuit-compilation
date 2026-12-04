# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Refit the root11/C14 half-numerator correction table on the full domain.

This keeps C/A/S and the original base seed frozen. The NEW seed rule is
    seed = floor(original_base_seed[v] / 2) + correction[region].
It is deliberately not floor((original_base_seed + correction) / 2).

All physical gates are exact integer checks. Rational accuracy is a binary64
common-Uprime-shift screen; native divider/phase/circuit/cost proofs are absent.
The continuous common shift is optimized by intersecting finite unions of
per-cell intervals, covering every table in the enumerated correction family.
"""

from pathlib import Path
import argparse
import hashlib
import json
import time

import numpy as np

from screen_root11_half_numerator import balanced, product


NOTICE = "Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research."
SEED_RULE = "floor(original_base_seed[v]/2) + half_correction_table[region]"
GATES = ("physical_mismatches", "top_failures", "seed_overflows", "p_retirement_failures")
FIRST = 1 << 20
STOP = 1 << 22


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def batches(record, chunk):
    ctable = np.asarray(record["C"], np.int64)
    original_seed = np.asarray(record["base_seed"], np.int64)
    rb = int(record["root_high_bits"])
    hb = int(record["reflected_residual_high_bits"])
    for first in range(FIRST, STOP, chunk):
        n = np.arange(first, min(first + chunk, STOP), dtype=np.int64)
        q = np.sqrt(4 * n).astype(np.int64)
        assert np.all(q * q <= 4 * n) and np.all(4 * n < (q + 1) * (q + 1))
        v = q - 2048
        denominator = 2 * q + 1
        h = (16 * n - denominator * denominator) // 16
        region = ((v >> (11 - rb)) << hb) | ((h ^ (h >> 10)) >> (10 - hb))
        p = (v * (v + 1) // 2) & 1
        base = original_seed[v] // 2
        ideal = 2.0**23 * denominator / np.sqrt(n) - 2.0**25
        tolerance = 2 * (1 + ideal / 2.0**25)
        yield n, v, h, region, p, ctable[v], base, ideal, tolerance


def gate_arrays(word, u, expected, seed, p):
    return (
        u != expected,
        (((word >> 14) ^ (word >> 13)) & 1) != 1,
        (seed < -8) | (seed > 7),
        p != (1 ^ ((seed >> 3) & 1)),
    )


def collect(record, values, chunk):
    cells = 1 << (int(record["root_high_bits"]) + int(record["reflected_residual_high_bits"]))
    counts = np.zeros(cells, np.int64)
    failures = np.zeros((cells, len(values), len(GATES)), np.int64)
    lower = np.full((cells, len(values)), -np.inf)
    upper = np.full((cells, len(values)), np.inf)
    first_failure = np.full((len(values), len(GATES)), -1, np.int64)
    for batch_index, (n, v, h, region, p, c, base, ideal, tolerance) in enumerate(batches(record, chunk)):
        counts += np.bincount(region, minlength=cells)
        base_balanced = balanced(c, base, h)
        for index, delta in enumerate(values):
            seed = base + delta
            word = product(c, seed, h)
            u = ((word + 8192) & 16383) - 8192
            for gate_index, fail in enumerate(gate_arrays(word, u, base_balanced + delta, seed, p)):
                failures[:, index, gate_index] += np.bincount(region[fail], minlength=cells)
                if first_failure[index, gate_index] < 0 and np.any(fail):
                    first_failure[index, gate_index] = int(n[np.flatnonzero(fail)[0]])
            np.maximum.at(lower[:, index], region, ideal - u - tolerance)
            np.minimum.at(upper[:, index], region, ideal - u + tolerance)
        if (batch_index + 1) % 12 == 0:
            print(json.dumps({"stage": "collect", "normalized_inputs": int(n[-1]) - FIRST + 1}), flush=True)
    return counts, failures, lower, upper, first_failure


def merge_intervals(intervals):
    result = []
    for left, right in sorted(intervals):
        if left > right:
            continue
        if result and left <= result[-1][1]:
            result[-1] = (result[-1][0], max(result[-1][1], right))
        else:
            result.append((left, right))
    return result


def intersect_intervals(first, second):
    result = []
    i = j = 0
    while i < len(first) and j < len(second):
        left = max(first[i][0], second[j][0])
        right = min(first[i][1], second[j][1])
        if left <= right:
            result.append((left, right))
        if first[i][1] < second[j][1]:
            i += 1
        else:
            j += 1
    return result


def optimize(counts, failures, lower, upper, values, requested_values):
    care = np.flatnonzero(counts)
    allowed = []
    for cell in range(len(counts)):
        allowed.append([index for index, delta in enumerate(values)
                        if delta in requested_values and not np.any(failures[cell, index])])
    impossible = [int(cell) for cell in care if not allowed[cell]]
    summary = {
        "correction_values": requested_values,
        "physically_admissible_values_per_cell": [[values[index] for index in row] for row in allowed],
        "care_cells_without_physical_choice": impossible,
        "physical_family_nonempty": not impossible,
    }
    if impossible:
        return summary

    def feasible(margin):
        common = [(-np.inf, np.inf)]
        for cell in care:
            possible = merge_intervals([(float(lower[cell, index] + margin),
                                         float(upper[cell, index] - margin))
                                        for index in allowed[cell]])
            common = intersect_intervals(common, possible)
            if not common:
                break
        return common

    initial = [min(allowed[cell], key=lambda index: (abs(values[index]), values[index])) for cell in care]
    initial_low = max(float(lower[cell, index]) for cell, index in zip(care, initial))
    initial_high = min(float(upper[cell, index]) for cell, index in zip(care, initial))
    initial_margin = (initial_high - initial_low) / 2
    low = initial_margin - 1e-9 * max(1.0, abs(initial_margin))
    high = min(max(float((upper[cell, index] - lower[cell, index]) / 2)
                   for index in allowed[cell]) for cell in care) + 1e-9
    assert feasible(low) and not feasible(high)
    for _ in range(90):
        middle = (low + high) / 2
        if middle == low or middle == high:
            break
        if feasible(middle):
            low = middle
        else:
            high = middle
    intervals = feasible(low)
    assert intervals
    # Prefer the feasible optimum shift nearest zero if disconnected ties exist.
    interval = min(intervals, key=lambda pair: (abs((pair[0] + pair[1]) / 2), pair[0]))
    shift = (interval[0] + interval[1]) / 2
    selected = []
    for cell in range(len(counts)):
        if not counts[cell]:
            selected.append(0 if 0 in requested_values else requested_values[0])
            continue
        index = max(allowed[cell], key=lambda index: (
            min(shift - lower[cell, index], upper[cell, index] - shift),
            -abs(values[index]), -values[index]))
        selected.append(values[index])
    chosen_index = {delta: index for index, delta in enumerate(values)}
    common_low = max(float(lower[cell, chosen_index[selected[cell]]]) for cell in care)
    common_high = min(float(upper[cell, chosen_index[selected[cell]]]) for cell in care)
    shift = (common_low + common_high) / 2
    margin = (common_high - common_low) / 2
    assert margin >= low - 1e-12
    assert margin <= high + 1e-12
    summary.update(
        half_correction_table=selected,
        common_Uprime_shift=shift,
        minimum_Uprime_margin=margin,
        common_shift_interval=[common_low, common_high],
        global_optimum_margin_binary64_bracket=[low, high],
        margin_bracket_width=high - low,
        positive_rational_promise=margin > 0,
        optimization="Finite interval-union intersection plus bisection; every enumerated physical table covered in binary64 arithmetic.",
    )
    return summary


def verify(record, result, chunk):
    table = np.asarray(result["half_correction_table"], np.int64)
    shift = result["common_Uprime_shift"]
    failures = {name: 0 for name in GATES}
    first_failure = {name: None for name in GATES}
    digest = hashlib.sha256()
    low, high = -np.inf, np.inf
    minimum_margin = np.inf
    worst_n = None
    rational_violations = 0
    maximum_relative_error = 0.0
    umin, umax = 100000, -100000
    for n, v, h, region, p, c, base, ideal, tolerance in batches(record, chunk):
        seed = base + table[region]
        word = product(c, seed, h)
        u = ((word + 8192) & 16383) - 8192
        for name, bad in zip(GATES, gate_arrays(word, u, balanced(c, seed, h), seed, p)):
            failures[name] += int(np.sum(bad))
            if first_failure[name] is None and np.any(bad):
                first_failure[name] = int(n[np.flatnonzero(bad)[0]])
        local_low = ideal - u - tolerance
        local_high = ideal - u + tolerance
        low = max(low, float(local_low.max()))
        high = min(high, float(local_high.min()))
        margins = np.minimum(shift - local_low, local_high - shift)
        worst = int(np.argmin(margins))
        if margins[worst] < minimum_margin:
            minimum_margin = float(margins[worst])
            worst_n = int(n[worst])
        rational_violations += int(np.sum(margins < 0))
        maximum_relative_error = max(maximum_relative_error,
                                     float(np.max(np.abs(u + shift - ideal) / (2.0**25 + ideal))))
        umin, umax = min(umin, int(u.min())), max(umax, int(u.max()))
        digest.update(u.astype("<i8").tobytes())
    direct_margin = (high - low) / 2
    assert abs(direct_margin - result["minimum_Uprime_margin"]) <= 1e-12
    assert abs((low + high) / 2 - shift) <= 1e-12
    assert not any(failures.values())
    return dict(
        normalized_inputs=STOP - FIRST,
        physical_gate_failures=failures,
        first_physical_failure=first_failure,
        all_physical_gates_passed=not any(failures.values()),
        common_shift_interval=[low, high],
        common_Uprime_shift=shift,
        minimum_Uprime_margin=minimum_margin,
        worst_normalized_input=worst_n,
        rational_model_violations=rational_violations,
        maximum_rational_relative_error=maximum_relative_error,
        rational_relative_error_tolerance=2.0**-24,
        Uprime_range=[umin, umax],
        normalized_Uprime_sha256=digest.hexdigest(),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--chunk", type=int, default=65536)
    args = parser.parse_args()
    started = time.monotonic()
    record = json.loads(args.contract.read_text())
    original_seed = np.asarray(record["base_seed"], np.int64)
    assert len(original_seed) == len(record["C"]) == 2048
    v = np.arange(2048, dtype=np.int64)
    p = (v * (v + 1) // 2) & 1
    half_seed = original_seed // 2
    seed_delta_low = 8 * p - 8 - half_seed
    seed_delta_high = 8 * p - 1 - half_seed
    complete_values = list(range(int(seed_delta_low.min()), int(seed_delta_high.max()) + 1))
    requested_values = list(range(8))
    values = sorted(set(complete_values + requested_values))
    print(json.dumps({"stage": "start", "contract": str(args.contract),
                      "requested_values": requested_values,
                      "complete_seed_valid_range": complete_values}), flush=True)
    counts, failures, lower, upper, first_failure = collect(record, values, args.chunk)
    cases = []
    for label, subset in (("requested_0_through_7", requested_values),
                          ("complete_seed_and_p_sign_family", complete_values)):
        result = optimize(counts, failures, lower, upper, values, subset)
        result["family"] = label
        if result["physical_family_nonempty"]:
            result["assembled_table_verification"] = verify(record, result, args.chunk)
        cases.append(result)
        print(json.dumps({key: value for key, value in result.items()
                          if key not in ("half_correction_table", "physically_admissible_values_per_cell")}), flush=True)
    # Nulls mark absent cells rather than emitting nonstandard JSON infinities.
    lower_json = [[float(value) if counts[cell] else None for value in row]
                  for cell, row in enumerate(lower)]
    upper_json = [[float(value) if counts[cell] else None for value in row]
                  for cell, row in enumerate(upper)]
    report = dict(
        notice=NOTICE,
        status="ROOT11_HALF_TABLE_REFIT_PHYSICAL_AND_RATIONAL_SCREEN_ONLY",
        normalized_domain=[FIRST, STOP - 1],
        normalized_inputs=STOP - FIRST,
        seed_rule=SEED_RULE,
        contract=str(args.contract.resolve()),
        contract_sha256=sha256(args.contract),
        immutable_arrays={name: hashlib.sha256(np.asarray(record[name], dtype="<i8").tobytes()).hexdigest()
                          for name in ("C", "A", "S", "base_seed")},
        root_high_bits=int(record["root_high_bits"]),
        reflected_residual_high_bits=int(record["reflected_residual_high_bits"]),
        correction_values=values,
        complete_range_justification=(
            "For each root v, seed4 bounds and p-sign retirement jointly require "
            "8*p-8 <= floor(base_seed[v]/2)+delta <= 8*p-1. The union of these "
            "per-root intervals bounds every possible integer correction for every care cell. "
            "All values in that bound are screened against every physical gate per cell."),
        per_root_seed_delta_lower=seed_delta_low.tolist(),
        per_root_seed_delta_upper=seed_delta_high.tolist(),
        care_counts=counts.tolist(),
        care_cells=int(np.sum(counts > 0)),
        gate_order=list(GATES),
        gate_failures_by_cell_delta_gate=failures.tolist(),
        first_failure_by_delta_gate=first_failure.tolist(),
        common_shift_lower_by_cell_delta=lower_json,
        common_shift_upper_by_cell_delta=upper_json,
        cases=cases,
        native_circuit_built=False,
        native_cost_measured=False,
        native_phase_proved=False,
        official_salt_panels_run=0,
        source_sha256=sha256(__file__),
        physical_model_source_sha256=sha256(Path(__file__).with_name("screen_root11_half_numerator.py")),
        seconds=time.monotonic() - started,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    source_copy = args.out.with_name(args.out.stem + "_source.py")
    source_copy.write_bytes(Path(__file__).read_bytes())
    for result in cases:
        if not result["physical_family_nonempty"]:
            continue
        selected_contract = dict(
            notice=NOTICE,
            status="ROOT11_HALF_NUMERATOR_TABLE_MODEL_NOT_NATIVE_CIRCUIT",
            seed_rule=SEED_RULE,
            source_contract=str(args.contract.resolve()),
            source_contract_sha256=sha256(args.contract),
            source_report=str(args.out.resolve()),
            source_report_sha256=sha256(args.out),
            C=record["C"], A=record["A"], S=record["S"],
            original_base_seed=record["base_seed"],
            half_seed_base=half_seed.tolist(),
            root_high_bits=int(record["root_high_bits"]),
            reflected_residual_high_bits=int(record["reflected_residual_high_bits"]),
            half_correction_table=result["half_correction_table"],
            common_Uprime_shift=result["common_Uprime_shift"],
            minimum_Uprime_margin=result["minimum_Uprime_margin"],
            physical_verification=result["assembled_table_verification"],
            native_circuit_built=False, native_cost_measured=False, native_phase_proved=False,
        )
        model_path = args.out.with_name(args.out.stem + "_" + result["family"] + "_model.json")
        model_path.write_text(json.dumps(selected_contract, indent=2, allow_nan=False) + "\n")
    print(json.dumps({"stage": "complete", "report": str(args.out.resolve()),
                      "report_sha256": sha256(args.out), "seconds": report["seconds"]}), flush=True)


if __name__ == "__main__":
    main()
