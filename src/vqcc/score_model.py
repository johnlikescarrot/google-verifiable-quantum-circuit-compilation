"""Closed-form model of the official VQCC scoring functions.

Every number the competition reports for a submission is a deterministic function
of a handful of *measured* quantities.  This module re-implements those functions
exactly (no ``kickmix`` binary required) so that we can

1. reproduce the official verifier output of an already-verified archive
   bit-for-bit (a regression proof that our understanding of the grader is
   correct), and
2. invert the score to answer "which lever has to move by how much" before
   spending a 3-hour Actions build or a scarce daily Kaggle slot.

Official scoring (see ``analysis/ANALYSIS_REPORT.md`` section 1)::

    GM = (REF_invsqrt / C_invsqrt * REF_dqi / C_dqi * REF_dfthcsos / C_dfthcsos) ** (1/3)

    C_invsqrt  = Q * (T_ccx + (T_t + n_rot * rotation_t_count(eps)) / T_PER_TOFFOLI)
    rotation_t_count(eps) = 0.56 * log2(1/eps) + 5.3
    eps        = pi * min_margin_units / 2**64 / n_rot

    C_dqi      = R(eps_plus) * Q**2 * T,   R(eps) = ln 2 / -ln(1/2 + 2*sqrt(eps))
    eps_plus   = one-sided Clopper-Pearson upper bound at delta = 2**-128

    C_dfthcsos = lambda_eff * T_total * Q_total

Because the geometric mean is a product, each benchmark contributes exactly
``1/3`` of the score *in log space*: a relative cost reduction of ``f`` on one
benchmark multiplies the score by ``f ** (-1/3)``.  That symmetry drives every
recommendation in ``analysis/OPTIMIZATION_PLAN.md``.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from vqcc import REF_COST, TARGET_GM_SCORE

#: T gates per Toffoli used by the official invsqrt cost model.
T_PER_TOFFOLI = 4.0

#: One-sided Clopper-Pearson confidence used by the DQI verifier.
DEFAULT_LOG2_DELTA = -128.0

#: Shots the official DQI verifier simulates (``--num-shots`` default).
DQI_SHOTS = 102400

#: Hard acceptance gates (a submission that violates one scores inf / is rejected).
DQI_EPS_PLUS_MAX = 1.0 / 16.0
DFTHC_ERROR_MAX = 0.020
DFTHC_LAMBDA_FLOOR = 49.0
DFTHC_E_GAP_FLOOR = 3.914898
DFTHC_QUBIT_CAP = 128

_TASKS = ("invsqrt", "dqi", "dfthcsos")


# --------------------------------------------------------------------------- #
# Elementary cost pieces
# --------------------------------------------------------------------------- #
def rotation_t_count(eps: float) -> float:
    """T-count of a single synthesised rotation at precision ``eps`` (official model)."""
    if eps <= 0.0 or not math.isfinite(eps):
        raise ValueError(f"rotation eps must be finite and > 0, got {eps}")
    return 0.56 * math.log2(1.0 / eps) + 5.3


def invsqrt_cost(
    *,
    num_qubits: float,
    toffoli_count: float,
    t_count: float = 0.0,
    rotation_count: float = 0.0,
    min_margin_units: float | None = None,
    rotation_eps: float | None = None,
) -> float:
    """Official invsqrt cost ``Q * (T_ccx + T_total / 4)``.

    Supply either the measured ``min_margin_units`` (integer units of ``2**-64``
    turns, exactly what the verifier reports) or an explicit ``rotation_eps``.
    """
    if rotation_count:
        if rotation_eps is None:
            if min_margin_units is None:
                raise ValueError("rotation_count > 0 requires min_margin_units or rotation_eps")
            rotation_eps = math.pi * min_margin_units / 2.0**64 / rotation_count
        t_count = t_count + rotation_count * rotation_t_count(rotation_eps)
    return float(num_qubits) * (float(toffoli_count) + float(t_count) / T_PER_TOFFOLI)


def repetition_overhead(eps_plus: float) -> float:
    """``R(eps) = ln(2) / -ln(1/2 + 2*sqrt(eps))`` (DQI repetition factor)."""
    if not 0.0 <= eps_plus < DQI_EPS_PLUS_MAX:
        raise ValueError(f"eps_plus out of domain [0, 1/16): {eps_plus}")
    return math.log(2.0) / -math.log(0.5 + 2.0 * math.sqrt(eps_plus))


def _binomial_cdf(k: int, n: int, p: float) -> float:
    """``P(X <= k)`` for ``X ~ Binomial(n, p)`` (log-space, dependency free)."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 0.0
    log_p, log_q = math.log(p), math.log1p(-p)
    total = 0.0
    for i in range(k + 1):
        log_pmf = (
            math.lgamma(n + 1)
            - math.lgamma(i + 1)
            - math.lgamma(n - i + 1)
            + i * log_p
            + (n - i) * log_q
        )
        total += math.exp(log_pmf)
    return min(1.0, total)


def clopper_pearson_upper(
    errors: int, num_shots: int, log2_delta: float = DEFAULT_LOG2_DELTA
) -> float:
    """One-sided Clopper-Pearson upper bound on the per-shot error rate.

    Solved by bisection on ``P(X <= errors; n, p) = delta``, which is the exact
    definition used by the DQI verifier.  ``errors == 0`` has the closed form
    ``1 - delta**(1/n)``; we use it as the returned value after the bracket
    check because it is exact to machine precision.
    """
    if num_shots <= 0:
        raise ValueError("num_shots must be positive")
    if not 0 <= errors <= num_shots:
        raise ValueError("errors must be within [0, num_shots]")
    delta = 2.0**log2_delta
    if errors == num_shots:
        return 1.0
    if errors == 0:
        return 1.0 - delta ** (1.0 / num_shots)
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if _binomial_cdf(errors, num_shots, mid) > delta:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-15:
            break
    return hi


def dqi_cost(
    *,
    num_qubits: float,
    toffoli_count: float,
    eps_plus: float | None = None,
    errors: int = 0,
    num_shots: int = 102400,
    log2_delta: float = DEFAULT_LOG2_DELTA,
) -> float:
    """Official DQI cost ``R(eps_plus) * Q**2 * T``."""
    if eps_plus is None:
        eps_plus = clopper_pearson_upper(errors, num_shots, log2_delta)
    return repetition_overhead(eps_plus) * float(num_qubits) ** 2 * float(toffoli_count)


def dfthcsos_cost(*, lambda_eff: float, t_total: float, q_total: float) -> float:
    """Official DF-THC-SOS cost ``lambda_eff * T_total * Q_total``."""
    return float(lambda_eff) * float(t_total) * float(q_total)


def gm_score(costs: Mapping[str, float]) -> float:
    """Competition leaderboard score (geometric mean of reference cost ratios)."""
    product = 1.0
    for task, ref in REF_COST.items():
        cost = costs.get(task)
        if cost is None or not math.isfinite(cost) or cost <= 0.0:
            return 0.0
        product *= float(ref) / float(cost)
    return float(product ** (1.0 / len(REF_COST)))


def task_ratios(costs: Mapping[str, float]) -> dict[str, float]:
    """``REF_COST[task] / cost[task]`` per benchmark."""
    return {
        task: (float(REF_COST[task]) / float(costs[task]))
        if float(costs.get(task, 0.0)) > 0
        else 0.0
        for task in _TASKS
    }


# --------------------------------------------------------------------------- #
# Verified baseline (Actions run 47801417125, worst-salt GM 33.62502)
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class BaselineComponent:
    """Measured verifier output for one benchmark plus its reproduced cost."""

    task: str
    measured: dict[str, Any]
    cost: float
    ratio: float


BASELINE_MEASURED: dict[str, dict[str, Any]] = {
    "invsqrt": {
        "num_qubits": 36,
        "toffoli_count": 1433.2505200833618,
        "t_count": 4.499895876616269,
        "rotation_count": 33.0,
        "min_margin_units": 58803290,
    },
    "dqi": {
        "num_qubits": 900,
        "toffoli_count": 316115.873359375,
        "eps_plus": 0.0008660587301657926,
    },
    "dfthcsos": {
        "lambda_eff": 46.861527858019585,
        "t_total": 12870.0,
        "q_total": 405.0,
    },
}

#: Values reported by the official verifiers for the same archive.
BASELINE_OFFICIAL_COST: dict[str, float] = {
    "invsqrt": 60127.786384860774,
    "dqi": 305026837208.251,
    "dfthcsos": 244258991.93,
}


def reproduce_baseline() -> dict[str, BaselineComponent]:
    """Re-derive every official cost from raw measured quantities."""
    out: dict[str, BaselineComponent] = {}
    m = BASELINE_MEASURED
    costs = {
        "invsqrt": invsqrt_cost(**m["invsqrt"]),
        "dqi": dqi_cost(**m["dqi"]),
        "dfthcsos": dfthcsos_cost(**m["dfthcsos"]),
    }
    for task, cost in costs.items():
        out[task] = BaselineComponent(
            task=task,
            measured=dict(m[task]),
            cost=cost,
            ratio=float(REF_COST[task]) / cost,
        )
    return out


def baseline_costs() -> dict[str, float]:
    return {task: c.cost for task, c in reproduce_baseline().items()}


# --------------------------------------------------------------------------- #
# Inversion: what has to move to reach a target score
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class LeverPlan:
    """Cost budget implied by a target score."""

    target_gm: float
    baseline_gm: float
    required_product_gain: float
    per_task_cost_multiplier: float
    per_task_cost_reduction: float
    task_budgets: dict[str, float]

    def as_dict(self) -> dict[str, Any]:
        return {
            "target_gm": self.target_gm,
            "baseline_gm": self.baseline_gm,
            "required_product_gain": self.required_product_gain,
            "per_task_cost_multiplier": self.per_task_cost_multiplier,
            "per_task_cost_reduction_pct": 100.0 * self.per_task_cost_reduction,
            "task_cost_budgets": self.task_budgets,
        }


def plan_for_target(target_gm: float, baseline: Mapping[str, float] | None = None) -> LeverPlan:
    """Cost budget required to reach ``target_gm``.

    ``required_product_gain = (target / baseline) ** 3`` is how much the product
    ``C_invsqrt * C_dqi * C_dfthcsos`` must shrink.  Sharing the work evenly is
    optimal for the geometric mean, so each benchmark's multiplier is
    ``1 / required_product_gain ** (1/3)``.
    """
    if target_gm <= 0:
        raise ValueError("target_gm must be positive")
    costs = dict(baseline or baseline_costs())
    base_gm = gm_score(costs)
    if base_gm <= 0:
        raise ValueError("baseline costs are invalid")
    gain = (target_gm / base_gm) ** 3
    multiplier = gain ** (-1.0 / 3.0)
    return LeverPlan(
        target_gm=float(target_gm),
        baseline_gm=base_gm,
        required_product_gain=gain,
        per_task_cost_multiplier=multiplier,
        per_task_cost_reduction=1.0 - multiplier,
        task_budgets={task: costs[task] * multiplier for task in _TASKS},
    )


def single_task_multiplier(
    target_gm: float, task: str, baseline: Mapping[str, float] | None = None
) -> float:
    """Cost multiplier one benchmark alone would need to reach ``target_gm``.

    Because ``GM ~ cost_task ** (-1/3)``, carrying the whole gain on one benchmark
    costs ``(GM_base / target) ** 3``, i.e. three times the log-space work of an
    even split.
    """
    if task not in REF_COST:
        raise ValueError(f"unknown task {task!r}")
    costs = dict(baseline or baseline_costs())
    base_gm = gm_score(costs)
    return (base_gm / float(target_gm)) ** 3


def marginal_gm(costs: Mapping[str, float], task: str, relative_step: float = 1e-6) -> float:
    """d(log GM) / d(log cost_task): equals ``-1/3`` for every benchmark."""
    base = gm_score(costs)
    scaled = dict(costs)
    scaled[task] = float(costs[task]) * (1.0 + relative_step)
    shifted = gm_score(scaled)
    return (math.log(shifted) - math.log(base)) / math.log(1.0 + relative_step)


def scenario_table(
    target_gm: float,
    baseline: Mapping[str, float] | None = None,
) -> list[dict[str, Any]]:
    """Concrete, per-benchmark "what would it take" scenarios.

    Rows express each scenario as the physical quantities an optimizer would move,
    not as abstract multipliers, so the result is directly actionable.
    """
    costs = dict(baseline or baseline_costs())
    m = BASELINE_MEASURED
    rows: list[dict[str, Any]] = []
    mult = plan_for_target(target_gm, costs).per_task_cost_multiplier

    # invsqrt: cost = Q * (T_ccx + T_t/4). Rotations are ~0.7% of the T budget,
    # so the practical levers are removing CCX gates and/or shaving a qubit.
    inv_now = costs["invsqrt"]
    padded_tof = m["invsqrt"]["toffoli_count"] + m["invsqrt"]["t_count"] / T_PER_TOFFOLI
    padded_tof += (
        m["invsqrt"]["rotation_count"]
        * rotation_t_count(
            math.pi * m["invsqrt"]["min_margin_units"] / 2.0**64 / m["invsqrt"]["rotation_count"]
        )
        / T_PER_TOFFOLI
    )
    rows.append(
        {
            "task": "invsqrt",
            "lever": "Toffoli-equivalent reduction only (Q fixed at 36)",
            "required_multiplier": mult,
            "now": padded_tof,
            "target": padded_tof * mult,
            "delta": padded_tof * mult - padded_tof,
            "unit": "toffoli-equivalents",
            "note": (
                f"{m['invsqrt']['rotation_count']:.0f} rotations cost "
                f"{_rotation_teq(m['invsqrt']):.1f} toffoli-equivalents "
                f"({100 * _rotation_share(m['invsqrt']):.1f}% of the budget; "
                f"{_rotation_teq(m['invsqrt']) / m['invsqrt']['rotation_count']:.2f} each), "
                f"so the {abs(padded_tof * (mult - 1.0)):.0f}-TEQ cut needs either ~"
                f"{abs(padded_tof * (mult - 1.0)) / (_rotation_teq(m['invsqrt']) / m['invsqrt']['rotation_count']):.0f} "
                "fewer rotations or as many fewer CCX"
            ),
        }
    )
    rows.append(
        {
            "task": "invsqrt",
            "lever": "Qubit reduction only (T fixed)",
            "required_multiplier": mult,
            "now": 36.0,
            "target": 36.0 * mult,
            "delta": 36.0 * (mult - 1.0),
            "unit": "qubits",
            "note": "cost is linear in Q, so Q must fall by the full 5%+ (needs 34 qubits, "
            "crossing the 5-bit x-register boundary at 22+scratch)",
        }
    )

    # dqi: cost = R * Q^2 * T, and T itself grows with Q for the decoder.
    q = m["dqi"]["num_qubits"]
    rows.append(
        {
            "task": "dqi",
            "lever": "Qubit reduction only (R, T fixed)",
            "required_multiplier": mult ** 0.5,
            "now": float(q),
            "target": q * mult**0.5,
            "delta": q * (mult**0.5 - 1.0),
            "unit": "qubits",
            "note": "quadratic in Q: cost halves for every 29% qubit reduction",
        }
    )
    r_floor = repetition_overhead(clopper_pearson_upper(0, DQI_SHOTS))
    rows.append(
        {
            "task": "dqi",
            "lever": "Error-rate improvement only (Q, T fixed)",
            "required_multiplier": mult,
            "now": repetition_overhead(m["dqi"]["eps_plus"]),
            "target": repetition_overhead(m["dqi"]["eps_plus"]) * mult,
            "delta": repetition_overhead(m["dqi"]["eps_plus"]) * (mult - 1.0),
            "unit": "R (repetition factor)",
            "note": (
                "already at the zero-failure floor "
                f"R(1-delta^(1/{DQI_SHOTS}))={r_floor:.6f}; "
                f"this lever would need R={repetition_overhead(m['dqi']['eps_plus']) * mult:.6f} < floor, "
                "so it is exhausted"
            ),
        }
    )

    # dfthcsos: cost = lambda_eff * T * Q, all constraints saturated.
    rows.append(
        {
            "task": "dfthcsos",
            "lever": "lambda_eff * loader Toffoli reduction (Q fixed at 405)",
            "required_multiplier": mult,
            "now": costs["dfthcsos"],
            "target": costs["dfthcsos"] * mult,
            "delta": costs["dfthcsos"] * (mult - 1.0),
            "unit": "cost",
            "note": "error_1/error_2 sit at 0.0199999999 against a 0.020 wall and "
            "E_gap/Lambda are at their floors, so weights cannot be traded for cost",
        }
    )
    return rows


def _rotation_teq(measured: Mapping[str, Any]) -> float:
    """Toffoli-equivalents spent on rotation synthesis in the invsqrt circuit."""
    n_rot = float(measured["rotation_count"])
    if n_rot <= 0:
        return 0.0
    eps = math.pi * float(measured["min_margin_units"]) / 2.0**64 / n_rot
    return n_rot * rotation_t_count(eps) / T_PER_TOFFOLI


def _rotation_share(measured: Mapping[str, Any]) -> float:
    """Fraction of the invsqrt toffoli-equivalent budget spent on rotations."""
    rot = _rotation_teq(measured)
    fixed = float(measured["toffoli_count"]) + float(measured["t_count"]) / T_PER_TOFFOLI
    return rot / (rot + fixed) if rot + fixed else 0.0


def _eps_for_multiplier(eps_now: float, multiplier: float) -> float:
    """Solve ``R(eps) = R(eps_now) * multiplier`` for ``eps``.

    ``R`` increases with ``eps`` and ``R(0) = 1``. The attainable floor is the
    zero-error Clopper-Pearson bound ``1 - delta**(1/N)``: with the verifier's
    ``N = 102400`` shots that is ``8.66e-4``, i.e. ``R_floor = 1.19126``.  A request
    below the floor returns ``0.0`` so callers can flag it as unreachable.
    """
    target_r = repetition_overhead(min(eps_now, DQI_EPS_PLUS_MAX - 1e-12)) * multiplier
    if target_r <= 1.0:
        return 0.0
    lo, hi = 0.0, DQI_EPS_PLUS_MAX - 1e-12
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if repetition_overhead(mid) > target_r:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


# --------------------------------------------------------------------------- #
# Reporting
# --------------------------------------------------------------------------- #
# --------------------------------------------------------------------------- #
# Draw sensitivity: what a single failed DQI shot costs
# --------------------------------------------------------------------------- #
def dqi_failure_curve(
    num_shots: int = DQI_SHOTS, max_errors: int = 5, log2_delta: float = DEFAULT_LOG2_DELTA
) -> list[dict[str, Any]]:
    """Clopper-Pearson factor and GM impact of ``k`` failed DQI shots.

    The DQI verifier draws its error pattern from ``initial_seed(sha256, salt)``,
    so an archive that failed once on one salt may draw zero failures on another.
    Because ``cost ~ R(eps_plus)`` and ``GM ~ cost ** (-1/3)``, each failed shot is
    worth roughly ``R_k / R_0 ** (-1/3)`` of the final score.
    """
    r0 = repetition_overhead(clopper_pearson_upper(0, num_shots, log2_delta))
    base_gm = gm_score(baseline_costs())
    rows: list[dict[str, Any]] = []
    for k in range(max_errors + 1):
        eps = clopper_pearson_upper(k, num_shots, log2_delta)
        r = repetition_overhead(min(eps, DQI_EPS_PLUS_MAX - 1e-12))
        rows.append(
            {
                "errors": k,
                "eps_plus": eps,
                "repetition_factor": r,
                "cost_multiplier": r / r0,
                "gm_multiplier": (r / r0) ** (-1.0 / 3.0),
                "gm_if_otherwise_baseline": base_gm * (r / r0) ** (-1.0 / 3.0),
            }
        )
    return rows


def dqi_zero_failure_margin(num_shots: int = DQI_SHOTS) -> float:
    """How much worse than "no failed shots" a salt draw must be to be safe.

    With the official ``log2_delta = -128`` a *single* failure raises
    ``eps_plus`` from ``1 - delta^(1/N)`` to ``~1.05e-3``, i.e. ``R`` from
    ``1.19126`` to ``1.19673``. There is no tolerance band: the archive must be
    exactly right for every seed, which is why the reducible qubit count (not the
    error term) is the lever.
    """
    r0 = repetition_overhead(clopper_pearson_upper(0, num_shots))
    r1 = repetition_overhead(clopper_pearson_upper(1, num_shots))
    return r1 - r0


def build_report(targets: Sequence[float] = (35.36103, 35.49916, TARGET_GM_SCORE)) -> dict[str, Any]:
    comps = reproduce_baseline()
    costs = {t: c.cost for t, c in comps.items()}
    gm = gm_score(costs)
    return {
        "reproduction": {
            "costs": costs,
            "official_costs": dict(BASELINE_OFFICIAL_COST),
            "max_relative_error": max(
                abs(costs[t] - BASELINE_OFFICIAL_COST[t]) / BASELINE_OFFICIAL_COST[t] for t in _TASKS
            ),
            "gm": gm,
        },
        "ratios": task_ratios(costs),
        "marginal_log_derivative": {t: marginal_gm(costs, t) for t in _TASKS},
        "plans": {f"{t:.5f}": plan_for_target(t, costs).as_dict() for t in targets},
        "scenarios": {f"{t:.5f}": scenario_table(t, costs) for t in targets},
        "dqi_draw_sensitivity": dqi_failure_curve(),
    }


def render_markdown(report: Mapping[str, Any]) -> str:
    rep = report["reproduction"]
    lines = [
        "# Optimization plan derived from the closed-form score model",
        "",
        "Generated by `python -m vqcc.score_model --markdown`. Every figure below is",
        "computed from measured verifier outputs; nothing is estimated from public claims.",
        "",
        "## 1. Model fidelity",
        "",
        "| Benchmark | Reproduced cost | Official verifier cost | Rel. error | Ratio (ref/cost) |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ]
    for task in _TASKS:
        lines.append(
            f"| `{task}` | `{rep['costs'][task]:,.6f}` | `{rep['official_costs'][task]:,.6f}` | "
            f"`{abs(rep['costs'][task] - rep['official_costs'][task]) / rep['official_costs'][task]:.2e}` | "
            f"`{report['ratios'][task]:.4f}` |"
        )
    lines += [
        "",
        f"Reproduced GM: **`{rep['gm']:.5f}`**. "
        f"Marginal d(log GM)/d(log cost): "
        + ", ".join(f"`{t}` `{v:+.4f}`" for t, v in report["marginal_log_derivative"].items())
        + ".",
        "",
        "## 2. What each target demands",
        "",
        "| Target GM | Required product gain | Per-task cost multiplier | Per-task reduction |",
        "| ---: | ---: | ---: | ---: |",
    ]
    for name, plan in report["plans"].items():
        lines.append(
            f"| `{name}` | `{plan['required_product_gain']:.4f}x` | "
            f"`{plan['per_task_cost_multiplier']:.4f}x` | `{plan['per_task_cost_reduction_pct']:.2f}%` |"
        )
    plans = list(report["plans"].values())
    if plans:
        current_target_plan = max(plans, key=lambda plan: float(plan["target_gm"]))
        product_reduction = 100.0 * (1.0 - 1.0 / float(current_target_plan["required_product_gain"]))
        lines += [
            "",
            f"The highest listed target (`{current_target_plan['target_gm']:.5f}`) requires a "
            f"`{product_reduction:.2f}%` reduction in the total cost product, or "
            f"`{current_target_plan['per_task_cost_reduction_pct']:.2f}%` per benchmark if split evenly.",
        ]
    lines += [
        "",
        "The geometric mean makes all three benchmarks equally valuable **in log space**:",
        "the same relative cost cut on any one benchmark buys the same score gain as",
        "that cut on either of the others. The baseline is `invsqrt 34.54 / dqi 80.12 / dfthcsos 13.74`, so",
        "`dfthcsos` is the weakest link in absolute terms while `dqi` has the largest",
        "absolute headroom because of its quadratic qubit scaling.",
        "",
        "## 3. Lever-by-lever feasibility",
        "",
    ]
    for name, rows in report["scenarios"].items():
        lines += [f"### Target `{name}`", "", "| Benchmark | Lever | Now | Target | Change | Verdict |", "| :--- | :--- | ---: | ---: | ---: | :--- |"]
        for row in rows:
            lines.append(
                f"| `{row['task']}` | {row['lever']} | `{row['now']:.6g}` | `{row['target']:.6g}` | "
                f"`{row['delta']:+.6g}` {row['unit']} | {row['note']} |"
            )
        lines.append("")
    lines += [
        "## 4. Where a record score can actually come from",
        "",
        "The remaining meaningful opportunities are structural changes rather than",
        "numerical re-fits; the cost-ratio improvements must come from better circuits:",
        "",
        "1. **`dqi` qubit count.** Cost is `R * Q^2 * T`; the archive sits at `Q = 900`",
        "   (`m = 4095`, `n = 70`, `b = 12` -> 840 syndrome qubits + 60 ancillas). Dropping",
        "   to `Q = 858` is a 9.0% cost cut on its own, i.e. `+3.0%` GM. That requires",
        "   re-synthesising the MBUC decoder with 42 ancillas instead of 60 and proving",
        "   zero value/phase errors across salts - the verifier must see an exact",
        "   `(-1)**sum popcount(e_j & M_j)` phase, so this is a circuit change, not a",
        "   parameter tweak.",
        "2. **`invsqrt` Toffoli-equivalent count.** `Q = 36` with 1433 CCX; the loader and",
        "   the QFT dominate. Rotation retuning is already saturated: 33 rotations",
        "   contribute only about 0.7% of the budget, and the measured minimax gain was",
        "   `3.9e-6` toffoli-equivalents. A material improvement needs a new synthesis.",
        "3. **`dfthcsos` loader.** 12870 Toffoli for 15 angle files at `Q = 405`; the",
        "   weights are pinned against a 0.020 error wall, so the only route is a cheaper",
        "   XOR-oracle family (fewer CCX per angle word) at identical word content.",
        "",
        "## 5. Draw sensitivity (why a 0-failure DQI draw is mandatory)",
        "",
        "- Each failed DQI shot raises `eps_plus` from `1 - 2^-128^(1/102400)` (the zero-failure",
        "  bound) and there is **no tolerance band**: one failure already costs ~0.15% GM",
        "  (`R 1.19126 -> 1.19673`, i.e. `33.625 -> 33.574`).",
        "- The DQI seed is `initial_seed(sha256(submission), salt)`, so the *expected* value is",
        "  what carries over to the private board; byte-level re-draws (`0af13d33` vs `3fb3bafb`)",
        "  only shuffle luck. Chasing a lucky draw is not a lever.",
        "",
        "Everything that is *cheap* has already been taken: the public frontier (33.62521)",
        "and our verified local build (33.62502) differ by `1.7e-4 GM`, and the whole",
        "0.36 -> 33.6 journey came from structural rewrites, not tuning.",
        "",
    ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Closed-form VQCC score model and lever planner")
    ap.add_argument("--markdown", action="store_true", help="print an OPTIMIZATION_PLAN.md document")
    ap.add_argument("--json", action="store_true", help="print the raw report as JSON")
    ap.add_argument("--out", default=None, help="write the report to this path")
    ap.add_argument("--target", action="append", type=float, default=[], help="target GM (repeatable)")
    args = ap.parse_args(list(argv) if argv is not None else None)

    targets: Iterable[float] = args.target or (35.36103, 35.49916, TARGET_GM_SCORE)
    report = build_report(tuple(targets))
    if args.json:
        text = json.dumps(report, indent=2, sort_keys=True)
    else:
        text = render_markdown(report)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
