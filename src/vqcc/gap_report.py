"""Gap analysis: what a verified archive is still missing for the record score.

Reads an ``artifacts/verification_summary.json`` (or a release copy) and reports,
per benchmark, the *physical* change required to close the gap to a target GM:
qubits to delete, Toffoli-equivalents to remove, or rotations to drop.

This is the actionable companion to :mod:`vqcc.score_model`: the model says how
much cost has to move, this module says which knob is cheapest to turn.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from vqcc import REF_COST, TARGET_GM_SCORE
from vqcc.score_model import (
    DQI_SHOTS,
    T_PER_TOFFOLI,
    _rotation_teq,
    clopper_pearson_upper,
    gm_score,
    plan_for_target,
    repetition_overhead,
    rotation_t_count,
)

_TASKS = ("invsqrt", "dqi", "dfthcsos")


@dataclass(frozen=True)
class TaskGap:
    """Per-benchmark shortfall against a target score."""

    task: str
    cost: float
    ratio: float
    required_multiplier: float
    cost_delta: float
    primary_lever: str
    primary_units: float
    alternatives: tuple[str, ...]

    def as_dict(self) -> dict[str, Any]:
        return {
            "task": self.task,
            "cost": self.cost,
            "ratio": self.ratio,
            "required_cost_multiplier": self.required_multiplier,
            "required_cost_delta": self.cost_delta,
            "primary_lever": self.primary_lever,
            "primary_lever_units": self.primary_units,
            "alternatives": list(self.alternatives),
        }


def _costs_from_summary(summary: Mapping[str, Any], salt: str | None = None) -> dict[str, float]:
    """Extract ``{task: cost}`` for one salt from a verification summary."""
    default = summary.get("default_salt") or {}
    if salt is None and all(
        isinstance(default.get(task), Mapping) and default[task].get("cost") for task in _TASKS
    ):
        return {task: float(default[task]["cost"]) for task in _TASKS}

    per_salt = summary.get("per_salt") or {}
    keys = [salt] if salt is not None else list(per_salt)
    for key in keys:
        entry = per_salt.get(key) or {}
        costs: dict[str, float] = {}
        for task in _TASKS:
            value = entry.get(f"{task}_cost")
            if value is None:
                costs = {}
                break
            costs[task] = float(value)
        if len(costs) == len(_TASKS) and all(v > 0 for v in costs.values()):
            return costs

    # Last resort: scan every salt and keep the worst (minimum) cost per task.
    worst: dict[str, float] = {}
    for entry in per_salt.values():
        for task in _TASKS:
            value = entry.get(f"{task}_cost")
            if value:
                worst[task] = min(worst.get(task, float("inf")), float(value))
    if len(worst) == len(_TASKS):
        return worst
    raise ValueError("verification summary does not contain per-task costs for all three benchmarks")


def _task_measured(summary: Mapping[str, Any], task: str, salt: str | None = None) -> dict[str, Any]:
    """Best available measured detail (qubits, toffoli, margins) for one task."""
    default = summary.get("default_salt") or {}
    entry = default.get(task) if isinstance(default.get(task), Mapping) else {}
    if salt is not None:
        for candidate in (summary.get("salt_details") or {}).values():
            if isinstance(candidate, Mapping) and isinstance(candidate.get(task), Mapping):
                entry = candidate[task]
                break
    return dict(entry or {})


def analyse(
    summary: Mapping[str, Any],
    *,
    target_gm: float,
    salt: str | None = None,
) -> dict[str, Any]:
    """Compute the per-benchmark gap to ``target_gm``."""
    costs = _costs_from_summary(summary, salt)
    current_gm = gm_score(costs)
    plan = plan_for_target(target_gm, costs)
    mult = plan.per_task_cost_multiplier
    gaps: list[TaskGap] = []

    # Peak-workspace metrics recorded by the DQI stream optimizer (when present):
    # the exact live-ancilla floor for the circuit's current gate order.
    _dqi_metrics = ((summary.get("optimizer_diagnostics") or {}).get("dqi") or {}).get("metrics") or {}
    workspace_peak = (
        _dqi_metrics
        if isinstance(_dqi_metrics, Mapping) and _dqi_metrics.get("peak_live_ancillas") is not None
        else None
    )

    for task in _TASKS:
        cost = costs[task]
        measured = _task_measured(summary, task, salt)
        cost_delta = cost * mult - cost
        if task == "invsqrt":
            q = float(measured.get("num_qubits") or 36)
            tof = float(measured.get("toffoli_count") or 0.0)
            t_count = float(measured.get("t_count") or 0.0)
            n_rot = float(measured.get("rotation_count") or 0.0)
            teq = tof + t_count / T_PER_TOFFOLI
            if n_rot > 0:
                eps = measured.get("rotation_eps")
                if eps is None and measured.get("min_margin_units"):
                    eps = math.pi * float(measured["min_margin_units"]) / 2.0**64 / n_rot
                if eps:
                    teq += n_rot * rotation_t_count(float(eps)) / T_PER_TOFFOLI
            primary = "toffoli_equivalents"
            units = abs(cost_delta) / q
            alts = (
                f"drop {abs(cost_delta) / cost * q:.2f} qubits (cost is linear in Q; now {q:.0f})",
                f"drop {units:.1f} Toffoli-equivalents of {teq:.1f} "
                f"(= {n_rot:.0f} rotations removed and/or CCX)",
            )
        elif task == "dqi":
            q = float(measured.get("num_qubits") or 0.0)
            tof = float(measured.get("toffoli_count") or 0.0)
            eps_plus = measured.get("effective_error_rate")
            r_now = repetition_overhead(float(eps_plus)) if eps_plus else None
            r_floor = repetition_overhead(clopper_pearson_upper(0, DQI_SHOTS))
            primary = "qubits"
            units = q * (mult**0.5 - 1.0) if q else 0.0
            alts = []
            if q:
                alts.append(
                    f"Q {q:.0f} -> {q * mult**0.5:.2f} satisfies the whole dqi share alone "
                    "(cost is quadratic in Q)"
                )
                alts.append(
                    f"T {tof:.0f} -> {tof * mult:.0f} Toffoli (linear; needs a cheaper decoder)"
                )
            if r_now is not None:
                alts.append(
                    f"R {r_now:.5f} -> {r_now * mult:.5f} is impossible: the zero-failure floor is "
                    f"{r_floor:.5f}"
                )
            if workspace_peak:
                peak = int(workspace_peak["peak_live_ancillas"])
                floor = int(workspace_peak.get("protected_syndrome_qubits") or 0) + peak
                alts.append(
                    f"workspace peak = {peak} live ancillas at line "
                    f"{workspace_peak['peak_live_at_line']} under the current gate order: "
                    f"Q cannot fall below {floor} (protected + peak) without re-scheduling "
                    f"gates, only renumbering — longest span "
                    f"{workspace_peak.get('ancilla_interval_span_max')} lines across "
                    f"{workspace_peak.get('ancilla_generations')} generations"
                )
        else:
            lam = measured.get("lambda_eff")
            lam_s = f"{float(lam):.5f}" if lam else "?"
            e1 = measured.get("error_1")
            e2 = measured.get("error_2")
            primary = "lambda_eff_times_toffoli"
            units = abs(cost_delta) / float(lam) if lam else 0.0
            alts = (
                f"lambda_eff {lam_s} -> "
                + (f"{float(lam) * mult:.5f}" if lam else "?")
                + f" with T*Q fixed (error_1={e1}, error_2={e2} leave no headroom)",
                f"loader T*Q must fall by {abs(cost_delta) / cost * 100:.2f}% "
                "(fewer CCX per angle word, same words)",
            )
        gaps.append(
            TaskGap(
                task=task,
                cost=cost,
                ratio=float(REF_COST[task]) / cost,
                required_multiplier=mult,
                cost_delta=cost_delta,
                primary_lever=primary,
                primary_units=units,
                alternatives=tuple(alts),
            )
        )

    return {
        "target_gm": target_gm,
        "current_gm": current_gm,
        "gap": target_gm - current_gm,
        "required_product_gain": plan.required_product_gain,
        "per_task_cost_multiplier": mult,
        "per_task_cost_reduction_pct": 100.0 * plan.per_task_cost_reduction,
        "costs": costs,
        "ratios": {t: float(REF_COST[t]) / costs[t] for t in _TASKS},
        "tasks": [g.as_dict() for g in gaps],
        "all_salts_pass": bool(summary.get("all_salts_pass", False)),
        "submission_zip_sha256": summary.get("submission_zip_sha256"),
        "worst_salt_gm_score": summary.get("worst_salt_gm_score"),
        "dqi_workspace_peak": dict(workspace_peak) if workspace_peak else None,
    }


def render_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# Gap analysis",
        "",
        f"- Current GM: **`{report['current_gm']:.5f}`**  →  target **`{report['target_gm']:.5f}`** "
        f"(gap `{report['gap']:+.5f}`)",
        f"- Product of costs must shrink **`{report['required_product_gain']:.4f}x`** "
        f"(i.e. `{report['per_task_cost_reduction_pct']:.2f}%` on each benchmark)",
        f"- All salts pass: `{report['all_salts_pass']}` · "
        f"worst-salt GM `{report['worst_salt_gm_score']}` · "
        f"zip `{str(report.get('submission_zip_sha256'))[:12]}`",
    ]
    ws = report.get("dqi_workspace_peak")
    if ws:
        lines.append(
            f"- DQI workspace: peak live ancillas **`{ws['peak_live_ancillas']}`** at line "
            f"`{ws['peak_live_at_line']}` (protected `{ws.get('protected_syndrome_qubits')}`, "
            f"`{ws.get('ancilla_generations')}` generations, longest span "
            f"`{ws.get('ancilla_interval_span_max')}` lines)"
        )
    lines += [
        "",
        "| Benchmark | Cost | Ratio | Cost budget | Must remove | Primary lever |",
        "| :--- | ---: | ---: | ---: | ---: | :--- |",
    ]
    for row in report["tasks"]:
        lines.append(
            f"| `{row['task']}` | `{row['cost']:,.3f}` | `{row['ratio']:.4f}` | "
            f"`{row['cost'] * row['required_cost_multiplier']:,.3f}` | "
            f"`{abs(row['required_cost_delta']):,.1f}` | {row['primary_lever']} |"
        )
    lines += ["", "## Cheapest way to reach each budget", ""]
    for row in report["tasks"]:
        lines.append(f"### `{row['task']}`")
        for alt in row["alternatives"]:
            lines.append(f"- {alt}")
        lines.append("")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Report the per-task gap to a target VQCC score")
    ap.add_argument("--summary", default="artifacts/verification_summary.json")
    ap.add_argument("--target", type=float, default=TARGET_GM_SCORE)
    ap.add_argument("--salt", default=None, help="salt key to analyse (default: default salt)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(list(argv) if argv is not None else None)

    summary = json.loads(Path(args.summary).read_text(encoding="utf-8"))
    report = analyse(summary, target_gm=args.target, salt=args.salt)
    text = json.dumps(report, indent=2) if args.json else render_markdown(report)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if report["current_gm"] >= args.target else 1


if __name__ == "__main__":
    raise SystemExit(main())
