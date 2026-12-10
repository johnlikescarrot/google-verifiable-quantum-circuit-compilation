"""`dfthcsos` loader-layout frontier: what `(brot, J)` is worth, exactly.

The competition prices `dfthcsos` as ``lambda_eff * T_total * Q_total`` where, per
``verifiers/dfthcsos/scoreinfra/costs_prepare.py``::

    T_total = angles_toffoli + outer_prep + inner_prep + 2 (N-1) (2 brot - 1)
    Q_total = outer_persistent + inner_persistent + J*brot
              + max(outer_temp, inner_temp, angles_temp)

Two of those terms are pure loader geometry, and they are *independent* knobs:

* ``brot`` — the rotation-word width.  It sets the Givens term
  ``2 (N-1) (2 brot - 1)``, the persistent word width ``J*brot``, and the
  inner-state-prep QROM branch (``brot (N-1)``).
* ``J`` — the number of angle columns per ANGLE circuit (the "batch size").  It
  moves only the persistent word registers.

The repository previously conflated them by deriving ``J = ceil(75 / brot)``, which
inflated ``Q_total`` for every small ``brot`` (447 instead of the measured 405 at
``brot = 7``).  This module exists so the corrected arithmetic is reproducible and
auditable without the competition bundle:

* :func:`calibration` proves the model reproduces the official measurement.
* :func:`frontier` prices the ``(brot, J)`` plane at the incumbent's `lambda_eff`.
* :func:`gm_if_only` translates a `dfthcsos` cost into the whole-competition GM.

Nothing here claims a passing archive: the accuracy gates (`error_1`, `error_2`,
`E_gap`, `Lambda`) live in ``submission.npz`` and can only be decided by the
official verifier.  A row is a *price*, and the loader must still be synthesised.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Sequence

from vqcc import REF_COST, TARGET_GM_SCORE
from vqcc.dfth_cost import (
    FRONTIER_MEASURED,
    REF_COST_DFTHCSOS,
    frontier_layout_from_measurement,
    loader_sweep,
)

#: The measured frontier portfolio (`analysis/PER_TASK_BREAKDOWN.md`).
FRONTIER_COSTS: dict[str, float] = {
    "invsqrt": 60127.786384860774,
    "dqi": 305026837208.251,
    "dfthcsos": 244258787.43249878,
}

#: `lambda_eff` of the shipped frontier factorization.
FRONTIER_LAMBDA_EFF = 46.861527858019585


def gm(costs: dict[str, float]) -> float:
    """Competition geometric mean of ``REF_COST / cost``."""
    product = 1.0
    for task, ref in REF_COST.items():
        cost = float(costs[task])
        if cost <= 0:
            return 0.0
        product *= float(ref) / cost
    return float(product ** (1.0 / 3.0))


def calibration() -> dict[str, Any]:
    """Prove the cost model reproduces the official ``12870 x 405`` measurement."""
    info = frontier_layout_from_measurement()
    checks = {
        "T_total": (float(info["T_total"]), float(FRONTIER_MEASURED["T_total"])),
        "Q_total": (float(info["Q_total"]), float(FRONTIER_MEASURED["Q_total"])),
        "T_times_Q": (float(info["T_times_Q"]), float(FRONTIER_MEASURED["T_times_Q"])),
    }
    return {
        "layout": info,
        "expected": {k: v[1] for k, v in checks.items()},
        "matches": all(abs(a - b) < 1e-9 for a, b in checks.values()),
    }


def frontier(
    *,
    lambda_eff: float = FRONTIER_LAMBDA_EFF,
    brot_values: Sequence[int] = (7, 6, 5, 4),
    batch_sizes: Sequence[int] = (5,),
    angle_toffoli_per_pass: float = 3224.0,
) -> list[dict[str, Any]]:
    """Price every ``(brot, J)`` layout and translate it into a GM if only it moved."""
    rows = loader_sweep(
        brot_values=brot_values,
        batch_sizes=batch_sizes,
        angle_toffoli_per_pass=angle_toffoli_per_pass,
    )
    out: list[dict[str, Any]] = []
    base_gm = gm(FRONTIER_COSTS)
    for row in rows:
        cost = float(lambda_eff) * float(row["T_total"]) * float(row["Q_total"])
        port = dict(FRONTIER_COSTS, dfthcsos=cost)
        out.append(
            {
                "brot": row["brot"],
                "J": row["J"],
                "T_total": row["T_total"],
                "Q_total": row["Q_total"],
                "cost": cost,
                "ratio": REF_COST_DFTHCSOS / cost,
                "gm_if_only": gm(port),
                "gm_gain_pct": 100.0 * (gm(port) / base_gm - 1.0),
                "cost_vs_frontier_pct": 100.0 * (row["ratio_vs_frontier"] - 1.0),
            }
        )
    out.sort(key=lambda r: r["cost"])
    return out


def reachability(target: float = TARGET_GM_SCORE) -> dict[str, Any]:
    """Which single-task moves close the gap, and which need a partner.

    Uses ``dqi = R Q^2 T`` (``R`` pinned at the zero-failure Clopper-Pearson floor)
    and the calibrated `dfthcsos` prices.  A row is arithmetic only: each also needs
    a verifier pass on the real archive.
    """
    base = gm(FRONTIER_COSTS)
    need = (target / base) ** 3
    dqi = FRONTIER_COSTS["dqi"]
    rows: list[dict[str, Any]] = []
    for q in (900, 890, 880, 864, 850, 840):
        cost = dqi * (q / 900.0) ** 2
        rows.append(
            {
                "lever": f"dqi Q 900->{q}",
                "dqi_cost": cost,
                "gm": gm(dict(FRONTIER_COSTS, dqi=cost)),
            }
        )
    for row in frontier(brot_values=(7, 6, 5, 4)):
        rows.append(
            {
                "lever": f"dfthcsos brot 7->{row['brot']}",
                "dfthcsos_cost": row["cost"],
                "gm": row["gm_if_only"],
            }
        )
    for row in rows:
        row["clears_target"] = row["gm"] > target
    combos = []
    for q in (900, 864, 840):
        for brot_row in frontier(brot_values=(6, 5, 4)):
            port = dict(
                FRONTIER_COSTS,
                dqi=dqi * (q / 900.0) ** 2,
                dfthcsos=brot_row["cost"],
            )
            value = gm(port)
            combos.append(
                {
                    "lever": f"dqi Q->{q} + brot 7->{brot_row['brot']}",
                    "gm": value,
                    "clears_target": value > target,
                }
            )
    return {
        "current_gm": base,
        "target": target,
        "cost_product_multiplier_needed": need,
        "cost_reduction_needed_pct": 100.0 * (1.0 - 1.0 / need),
        "single_levers": rows,
        "combinations": combos,
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# `dfthcsos` loader-layout frontier",
        "",
        f"- calibration reproduces the official frontier: `{report['calibration']['matches']}`",
        f"- current GM: `{report['current_gm']:.6f}` → target `{report['target']}`",
        f"- cost product must fall `x{report['cost_product_multiplier_needed']:.5f}` "
        f"(`{report['cost_reduction_needed_pct']:.3f}%`)",
        "",
        "| brot | J | T_total | Q_total | cost | ratio | GM if only this | Δ GM |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in report["price_table"]:
        lines.append(
            f"| {row['brot']} | {row['J']} | {row['T_total']:.0f} | {row['Q_total']:.0f} | "
            f"`{row['cost']:.6g}` | {row['ratio']:.3f} | {row['gm_if_only']:.4f} | "
            f"{row['gm_gain_pct']:+.2f}% |"
        )
    lines += [
        "",
        "## Single levers against the target",
        "",
        "| lever | GM | clears? |",
        "| :-- | --: | :-- |",
    ]
    for row in report["single_levers"]:
        lines.append(f"| {row['lever']} | {row['gm']:.4f} | {row['clears_target']} |")
    lines += ["", "## Combinations", "", "| lever | GM | clears? |", "| :-- | --: | :-- |"]
    for row in report["combinations"]:
        lines.append(f"| {row['lever']} | {row['gm']:.4f} | {row['clears_target']} |")
    lines += [
        "",
        "Every row is **arithmetic on the official cost model**, not a verified archive.",
        "Each candidate must still pass `error_1, error_2 < 0.020`, `Lambda > 49.0` and",
        "`E_gap > 3.914898` under the official verifier before it may be submitted.",
    ]
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=float, default=TARGET_GM_SCORE)
    parser.add_argument("--out-json", type=Path, default=Path("analysis/LOADER_FRONTIER.json"))
    parser.add_argument("--out-md", type=Path, default=Path("analysis/LOADER_FRONTIER.md"))
    args = parser.parse_args(argv)

    report = reachability(args.target)
    report["calibration"] = calibration()
    report["price_table"] = frontier()
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.out_md.write_text(render_markdown(report), encoding="utf-8")
    print(
        f"calibration ok={report['calibration']['matches']} "
        f"current_gm={report['current_gm']:.6f} target={report['target']}"
    )
    for row in report["price_table"]:
        print(
            f"  brot={row['brot']} J={row['J']} T={row['T_total']:.0f} Q={row['Q_total']:.0f} "
            f"cost={row['cost']:.6g} gm_if_only={row['gm_if_only']:.4f}"
        )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
