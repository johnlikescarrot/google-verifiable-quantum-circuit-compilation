# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Screen one larger correction partition for the frozen root11 half model.

The C/A/S and original seed arrays remain unchanged. Root-high and reflected
residual-high widths are explicit arguments. The core refit enumerates all
physically admissible integer corrections and optimizes a common rational
Uprime shift. A positive rational margin is not a native phase or cost proof.
"""

from pathlib import Path
import argparse
import hashlib
import json
import time

import numpy as np

from refit_root11_half_correction_chem import (
    FIRST, STOP, GATES, NOTICE, SEED_RULE, collect, optimize, sha256, verify,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--root-high-bits", type=int, required=True, choices=range(1, 12))
    parser.add_argument("--reflected-residual-high-bits", type=int, required=True, choices=range(1, 11))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--chunk", type=int, default=65536)
    args = parser.parse_args()
    started = time.monotonic()
    record = json.loads(args.contract.read_text())
    source_partition = [int(record["root_high_bits"]), int(record["reflected_residual_high_bits"])]
    record["root_high_bits"] = args.root_high_bits
    record["reflected_residual_high_bits"] = args.reflected_residual_high_bits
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
    print(json.dumps(dict(stage="start", contract=str(args.contract),
                          partition=[args.root_high_bits, args.reflected_residual_high_bits],
                          complete_seed_valid_range=complete_values)), flush=True)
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
    report = dict(
        notice=NOTICE,
        status="ROOT11_HALF_PARTITION_REFIT_PHYSICAL_AND_RATIONAL_SCREEN_ONLY",
        normalized_domain=[FIRST, STOP - 1], normalized_inputs=STOP - FIRST,
        seed_rule=SEED_RULE,
        region_rule="((v >> (11-root_high_bits)) << reflected_residual_high_bits) | ((h ^ (h >> 10)) >> (10-reflected_residual_high_bits))",
        contract=str(args.contract.resolve()), contract_sha256=sha256(args.contract),
        immutable_arrays={name: hashlib.sha256(np.asarray(record[name], dtype="<i8").tobytes()).hexdigest()
                          for name in ("C", "A", "S", "base_seed")},
        original_partition=source_partition,
        root_high_bits=args.root_high_bits,
        reflected_residual_high_bits=args.reflected_residual_high_bits,
        correction_values=values,
        complete_range_justification="The union over roots of 8*p-8-floor(base_seed/2) <= delta <= 8*p-1-floor(base_seed/2) contains every integer correction that can satisfy seed4/sign bounds.",
        care_counts=counts.tolist(), care_set=(counts > 0).tolist(),
        care_cells=int(np.sum(counts > 0)), cells=len(counts),
        gate_order=list(GATES), gate_failures_by_cell_delta_gate=failures.tolist(),
        first_failure_by_delta_gate=first_failure.tolist(),
        common_shift_lower_by_cell_delta=[[float(x) if counts[cell] else None for x in row]
                                         for cell, row in enumerate(lower)],
        common_shift_upper_by_cell_delta=[[float(x) if counts[cell] else None for x in row]
                                         for cell, row in enumerate(upper)],
        cases=cases,
        native_circuit_built=False, native_cost_measured=False,
        correction_lookup_cost_priced=False, native_phase_proved=False, official_salt_panels_run=0,
        source_sha256=sha256(__file__),
        core_refit_source_sha256=sha256(Path(__file__).with_name("refit_root11_half_correction_chem.py")),
        physical_model_source_sha256=sha256(Path(__file__).with_name("screen_root11_half_numerator.py")),
        seconds=time.monotonic() - started,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    args.out.with_name(args.out.stem + "_source.py").write_bytes(Path(__file__).read_bytes())
    for result in cases:
        if not result["physical_family_nonempty"]:
            continue
        table = np.asarray(result["half_correction_table"], dtype="<i8")
        selected_contract = dict(
            notice=NOTICE, status="ROOT11_HALF_NUMERATOR_TABLE_MODEL_NOT_NATIVE_CIRCUIT",
            seed_rule=SEED_RULE, region_rule=report["region_rule"],
            source_contract=str(args.contract.resolve()), source_contract_sha256=sha256(args.contract),
            source_report=str(args.out.resolve()), source_report_sha256=sha256(args.out),
            C=record["C"], A=record["A"], S=record["S"], original_base_seed=record["base_seed"],
            half_seed_base=half_seed.tolist(), root_high_bits=args.root_high_bits,
            reflected_residual_high_bits=args.reflected_residual_high_bits,
            half_correction_table=table.tolist(), half_correction_table_sha256=hashlib.sha256(table.tobytes()).hexdigest(),
            care_set=(counts > 0).tolist(), care_counts=counts.tolist(),
            care_set_sha256=hashlib.sha256((counts > 0).astype(np.uint8).tobytes()).hexdigest(),
            truth_table_order="Ascending integer region address; root-high bits precede reflected-residual-high bits.",
            common_Uprime_shift=result["common_Uprime_shift"], minimum_Uprime_margin=result["minimum_Uprime_margin"],
            physical_and_rational_verification=result["assembled_table_verification"],
            native_circuit_built=False, native_cost_measured=False,
            correction_lookup_cost_priced=False, native_phase_proved=False,
        )
        model_path = args.out.with_name(args.out.stem + "_" + result["family"] + "_model.json")
        model_path.write_text(json.dumps(selected_contract, indent=2, allow_nan=False) + "\n")
    print(json.dumps(dict(stage="complete", report=str(args.out.resolve()),
                          report_sha256=sha256(args.out), seconds=report["seconds"],
                          positive_family=any(case.get("positive_rational_promise", False) for case in cases))), flush=True)


if __name__ == "__main__":
    main()
