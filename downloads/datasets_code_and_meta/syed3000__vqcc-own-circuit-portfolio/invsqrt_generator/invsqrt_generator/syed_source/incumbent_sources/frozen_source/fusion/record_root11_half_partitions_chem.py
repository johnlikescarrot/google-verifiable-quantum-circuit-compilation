# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Assemble the bounded root11 half-numerator partition-screen receipt."""

from pathlib import Path
import hashlib
import json

import numpy as np

from refit_root11_half_correction_chem import NOTICE


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    base = Path(__file__).resolve().parent
    rows = []
    positive = False
    for rb, hb in ((5, 4), (4, 5), (5, 5), (6, 4)):
        for name in ("even", "free"):
            path = base / "search" / f"chem_root11_half_partition_{name}_r{rb}_h{hb}.json"
            report = json.loads(path.read_text())
            assert digest(report["contract"]) == report["contract_sha256"]
            assert digest(base / "refit_root11_half_partition_chem.py") == report["source_sha256"]
            assert digest(base / "refit_root11_half_correction_chem.py") == report["core_refit_source_sha256"]
            record = json.loads(Path(report["contract"]).read_text())
            for array, expected in report["immutable_arrays"].items():
                actual = hashlib.sha256(np.asarray(record[array], dtype="<i8").tobytes()).hexdigest()
                assert actual == expected
            case = max(report["cases"], key=lambda item: item.get("minimum_Uprime_margin", -float("inf")))
            verification = case["assembled_table_verification"]
            assert verification["all_physical_gates_passed"]
            table = np.asarray(case["half_correction_table"], dtype="<i8")
            positive = bool(case["positive_rational_promise"])
            row = dict(
                layout=name, root_high_bits=rb, reflected_residual_high_bits=hb,
                cells=report["cells"], care_cells=report["care_cells"],
                report=str(path), report_sha256=digest(path),
                family=case["family"], common_Uprime_shift=case["common_Uprime_shift"],
                minimum_Uprime_margin=case["minimum_Uprime_margin"],
                rational_model_violations=verification["rational_model_violations"],
                physical_gate_failures=verification["physical_gate_failures"],
                normalized_inputs=verification["normalized_inputs"],
                normalized_Uprime_sha256=verification["normalized_Uprime_sha256"],
                half_correction_table_sha256=hashlib.sha256(table.tobytes()).hexdigest(),
                correction_range=[int(table.min()), int(table.max())],
                positive_rational_promise=positive,
                model=str(path.with_name(path.stem + "_" + case["family"] + "_model.json")),
                command_argv=["/usr/bin/python3.13", "-u", str(base / "refit_root11_half_partition_chem.py"),
                              "--contract", report["contract"], "--root-high-bits", str(rb),
                              "--reflected-residual-high-bits", str(hb), "--out", str(path)],
            )
            rows.append(row)
            if positive:
                break
        if positive:
            break
    status = "STOPPED_AT_FIRST_POSITIVE_RATIONAL_FAMILY_UNPRICED" if positive else "ALL_EIGHT_AUTHORIZED_FROZEN_LAYOUT_PARTITIONS_NEGATIVE"
    result = dict(
        notice=NOTICE, status=status,
        scope="Frozen C/A/S and base_seed; seed=floor(original_base_seed/2)+per-cell integer correction; one shared continuous Uprime shift.",
        authorized_partitions=[[5, 4], [4, 5], [5, 5], [6, 4]],
        screen_order="For each partition in listed order: even-slope C/A/S, then free-slope C/A/S; stop at first positive family.",
        all_seed_and_sign_possible_corrections=list(range(-6, 8)),
        cases=rows,
        environment=dict(PYTHONPATH="/workspace/scratch/394c5ff892d3/recovered/candidate32/runtime_deps",
                         OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"),
        correction_lookup_cost_priced=False, native_phase_proved=False,
        native_circuit_built_by_this_screen=False, official_salt_panels_run=0,
        source_sha256=digest(__file__),
    )
    out = base / "search" / "chem_root11_half_partition_summary.json"
    out.write_text(json.dumps(result, indent=2) + "\n")
    lines = [f"<!-- {NOTICE} -->", "# Root11 half-numerator: bounded larger-partition screen", "",
             "## Outcome", ""]
    if positive:
        lines.append("Stopped at the first positive rational family. Its selected table and care set are recorded in the model artifact. Lookup synthesis, width cost, and native phase accuracy remain unproved; this is not a candidate.")
    else:
        lines.append("All four authorized partitions were negative for both frozen C/A/S layouts. This bounded correction-representation route is closed. No phase fitting or lookup synthesis was started.")
    lines.extend(["", "| Layout | Root bits | Reflected-h bits | Care cells | Best Uprime margin | Common shift | Rational violations |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for row in rows:
        lines.append(f"| {row['layout']} | {row['root_high_bits']} | {row['reflected_residual_high_bits']} | {row['care_cells']} | {row['minimum_Uprime_margin']:.12f} | {row['common_Uprime_shift']:.12f} | {row['rational_model_violations']:,} |")
    lines.extend(["", "## Verification and scope", "",
                  "Every selected table passes physical-product equality with the independent balanced formula, top retirement, seed4 range, and p-sign retirement on all 3,145,728 normalized inputs. The C/A/S and original base_seed arrays are unchanged, and the receipt checks their hashes against both frozen source contracts.", "",
                  "Both the requested corrections 0 through 7 and the complete seed/sign-permitted integer family −6 through 7 are screened. Finite unions of per-cell shift intervals cover all admissible tables for the fixed partition. Rational calculations use binary64; they are explicitly separate from native phase accuracy. Every report includes the full selected truth tables, care sets, per-cell gate failures, rational intervals, source hashes, and normalized-output hashes.", "",
                  "The parent reports measured half-product savings of 49.5 Toffolis for the even-slope owner layout and 53 for the free layout. This screen does not independently price those products or the additional lookup required by larger partitions. It makes no net circuit-cost claim.", "",
                  "This closure is specific to the two frozen C/A/S arrays, the stated seed rule, one common rational shift, and the four requested partitions. It does not establish a bound for other numerator arrays, other partitions, or separately analyzed divider-error correlations.", "",
                  "## Artifacts and reproduction", "",
                  "Source: `research/fusion/refit_root11_half_partition_chem.py`. It imports the unchanged `refit_root11_half_correction_chem.py` and `screen_root11_half_numerator.py` helpers.", "",
                  "Machine-readable receipt: `research/fusion/search/chem_root11_half_partition_summary.json`. Each case contains an exact `command_argv`, with the shared environment recorded at the top level.", "",
                  "Per-case reports use `research/fusion/search/chem_root11_half_partition_{even,free}_r{root_bits}_h{h_bits}.json`; adjacent model JSON files contain the correction truth table and care set, and adjacent `_source.py` snapshots preserve the wrapper source.", "",
                  "Regenerate this summary after reproducing the listed case commands:", "", "```bash",
                  "PYTHONPATH=/workspace/scratch/394c5ff892d3/recovered/candidate32/runtime_deps OPENBLAS_NUM_THREADS=1 /usr/bin/python3.13 research/fusion/record_root11_half_partitions_chem.py",
                  "```", ""])
    (base / "CHEM_ROOT11_HALF_PARTITION_SCREEN.md").write_text("\n".join(lines))
    print(json.dumps(dict(status=status, cases=len(rows), report=str(out),
                          best_margin=max(row["minimum_Uprime_margin"] for row in rows)), indent=2))


if __name__ == "__main__":
    main()
