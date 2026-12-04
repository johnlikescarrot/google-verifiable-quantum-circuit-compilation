#!/usr/bin/env python3
"""Recompute synthesis prices for the numeric margin and rotation options.

Prices use the verifier's score model and are conditional on unchanged
Toffoli count/Q unless an explicit gate delta is stated. A hypothetical
40-rotation row is explicitly not a feasible fit unless its LP says so.
"""
from pathlib import Path
import json
import math

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
Q = 62
T_FIXED = 1.0
N_ROT_BASE = 41
T_PER_ROT_SLOPE = 0.56
T_PER_ROT_OFFSET = 5.3


def price(margin_q64, rotations, mean_toffoli, extra_toffoli=0, qubits=Q):
    margin_turns = margin_q64 / (1 << 64)
    eps = math.pi * margin_turns / rotations
    t_per_rotation = T_PER_ROT_SLOPE * math.log2(1 / eps) + T_PER_ROT_OFFSET
    t_count = T_FIXED + rotations * t_per_rotation
    c = mean_toffoli + extra_toffoli + t_count / 4
    return {
        "margin_q64": int(margin_q64),
        "margin_turns": margin_turns,
        "rotation_count": rotations,
        "epsilon": eps,
        "T_per_rotation": t_per_rotation,
        "total_T": t_count,
        "mean_toffoli": mean_toffoli + extra_toffoli,
        "Q": qubits,
        "C": c,
        "score": qubits * c,
    }


def main():
    base13 = json.loads((WORK / "bundle/inv_13b5bf7a/verify_lead-oz-200m.json").read_text())
    base1c = json.loads((WORK / "bundle/inv_1c5b1ee2/verify_lead-1c-200m.json").read_text())
    candidate = json.loads((HERE / "best_numeric_candidate_exact_check.json").read_text())
    baseline_margin = 58_597_850
    best_margin = int(candidate["min_margin_q64"])
    mean1c = float(base1c["toffoli_count"])
    rows = {
        "current_1c5b1ee2_baseline": price(baseline_margin, 41, mean1c),
        "12_word_refit_same_gates": price(best_margin, 41, mean1c),
        "12_word_refit_plus_26_CCX_lookup_recompile": price(best_margin, 41, mean1c, 26),
        "12_word_refit_plus_290_CCX_selector_patch_Q62": price(best_margin, 41, mean1c, 290),
        "12_word_refit_plus_290_CCX_selector_patch_Q68": price(best_margin, 41, mean1c, 290, 68),
        "40_rot_baseline_margin_hypothetical": price(baseline_margin, 40, mean1c),
        "40_rot_refit_margin_hypothetical": price(best_margin, 40, mean1c),
        "40_rot_baseline_margin_plus_26_CCX_hypothetical": price(baseline_margin, 40, mean1c, 26),
        "assigned_13b5bf7a_refit_same_gates": price(best_margin, 41, float(base13["toffoli_count"])),
    }
    result = {
        "evidence": "estimate: exact evaluation of the stated verifier synthesis formula; does not establish that any infeasible or unbuilt design exists",
        "formula": "epsilon = pi * margin_turns / n_rot; T_per_rotation = 0.56*log2(1/epsilon)+5.3; total_T=1+n_rot*T_per_rotation; C=mean_toffoli+total_T/4; score=Q*C",
        "doubling_margin_saving_C_at_41_rotations": T_PER_ROT_SLOPE * N_ROT_BASE / 4,
        "doubling_margin_saving_score_at_Q62": Q * T_PER_ROT_SLOPE * N_ROT_BASE / 4,
        "candidate_margin_q64": best_margin,
        "baseline_margin_q64": baseline_margin,
        "prices": rows,
        "limitations": [
            "The 40-rotation prices are hypothetical: current fixed-table fits and both earlier targeted coefficient co-fits were infeasible.",
            "The +26 CCX lookup price is a local exact-module delta, not a full coefficient-edited KMB.",
            "The 290-CCX selector topology assumes six borrowable scratch qubits at Q62; the Q68 row prices explicit allocation.",
            "Arithmetic partial-product truncation has no exact target-specific width generator; its gate savings are not inferred here."
        ]
    }
    out = HERE / "price_margin_cashout.json"
    out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"output": str(out), "prices": rows}, indent=2))


if __name__ == "__main__":
    main()
