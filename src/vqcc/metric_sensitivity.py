"""Exact ``dfthcsos`` metric sensitivity: which archive variables move ``lambda_eff``.

Why this module exists
----------------------
``analysis/COMPETITION_STUDY_2026-12-07.md`` §3.2 lists the ``dfthcsos`` levers in
order of magnitude as (1) ``lambda_eff``, (2) ``brot``/``J``/``C``, (3) ``Q_total``.
But every later note ("all constraints saturated", "E_gap/Λ at floors") only
asserts that the *gates* are tight; it never states the **derivative** of
``lambda_eff`` with respect to each archive variable. Without those derivatives
there is no way to tell an exhausted lever from an unexplored one, and the
repository has repeatedly guessed wrong in both directions.

This module supplies the missing algebra. It works in the variables the
submission actually stores (``U``, ``W``, ``H2_I``) and is an exact
transcription of ``dfthcsos/scoreinfra/dfthc_math.py``::

    Lambda     = lambda_h1 + lambda_h2
    lambda_h1  = sum_j |lambda_j|                       (eigenvalues of h1')
    lambda_h2  = 1/4 sum_x (sum_b |W_bx| + |H2_I,x|)^2
    E_SOS      = ecore - eta*beta_1 - (lambda_h1 - sum_j lambda_j)
                 - 1/2 sum_x (H2_I,x - sum_b W_bx)^2
    E_gap      = UPPER_ENERGY - E_SOS
    lambda_eff = sqrt(E_gap * (2 Lambda - E_gap))

Four independent knobs follow directly from those lines, and each is a knob
*without touching a single circuit gate*:

1. ``E_gap`` is only bounded below (``> 3.914898``) — it has **no upper bound**
   other than ``E_gap < 2 Lambda``. ``lambda_eff = sqrt(E_gap(2Lambda - E_gap))``
   decreases for ``E_gap > Lambda``, so ``d(lambda_eff)/d(E_gap) < 0`` whenever the
   archive sits past the vertex. ``E_gap`` rises by ``1/2 sum W^2`` as ``W -> 0``
   (i.e. ``H2_I -> s``), which is exactly the ``H2_I = s`` end of the
   ``vqcc.dfth_lambda.tune_h2_i`` family. The sign of the trade is therefore
   **measurable**, not a matter of taste.
2. ``lambda_h1 = sum_j |lambda_j|`` is a function of the spectrum of ``h1'`` only.
   If the spectrum is asymmetric, shifting it by a multiple of the identity — which
   ``beta_1`` does exactly, since ``h1' = h1_thc - eta/2 S + beta_1 I - sum W X`` —
   changes ``sum |lambda|`` while leaving ``error_1`` (a norm of a difference of
   matrices) almost unchanged. ``E_SOS`` moves by ``-eta*beta_1`` in the same
   direction, so ``E_gap`` moves by ``+eta*beta_1``. ``beta_1`` is read from the
   **fixed** shift file, but the *effective* shift is what the archive's ``H2_I``
   and eigenvalues realise, so this quantifies how much a legitimate ``beta_1``
   refit inside ``fixed_shifts.npz`` would be worth.
3. ``lambda_h2`` is quadratic in the per-column mass ``l_x + |H2_I,x|``; the
   archive's ``H2_I`` enters only through ``|H2_I,x|``. The floor is ``H2_I = 0``.
4. The product ``lambda_eff * T_total * Q_total`` is what is scored, so a
   ``lambda_eff`` gain of ``g`` is worth exactly ``g`` (not ``g**(1/3)``) on the
   ``dfthcsos`` ratio, i.e. ``g**(1/3)`` on the geometric mean.

Every function here is pure NumPy and exact; nothing is fitted. The single
approximation is :func:`beta1_scan`, which holds the eigenvector basis fixed and
is documented as a bound (``evaluate``-based scans are exact).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

import numpy as np

# Verifier acceptance gates (``dfthcsos/verify.py``).
ERROR_MAX = 0.020
LAMBDA_FLOOR = 49.0
E_GAP_FLOOR = 3.914898

# Optimizer-side margins: a sliver of BLAS-drift headroom inside the gates.
MARGIN_ERROR = 0.019995
MARGIN_LAMBDA = 49.0001
MARGIN_E_GAP = 3.914900


# --------------------------------------------------------------------------- #
# Scalar pieces (exact transcriptions of dfthc_math.py)
# --------------------------------------------------------------------------- #
def lambda_h2_norm(w: np.ndarray, h2_i: np.ndarray) -> float:
    """``1/4 sum_x (sum_b |W_bx| + |H2_I,x|)^2``."""
    w = np.asarray(w, dtype=np.float64)
    h2 = np.asarray(h2_i, dtype=np.float64)
    return float(0.25 * np.sum((np.abs(w).sum(axis=1) + np.abs(h2)) ** 2))


def l1_mass(w: np.ndarray) -> np.ndarray:
    """``l_x = sum_b |W_bx|`` (the ``lambda_h2`` mass not controlled by ``H2_I``)."""
    return np.abs(np.asarray(w, dtype=np.float64)).sum(axis=1)


def w4_norm(w_times_x: np.ndarray) -> float:
    """``sum_x W_x^2`` — the quantity that enters ``E_SOS`` as ``-1/2 sum W^2``."""
    return float(np.sum(np.asarray(w_times_x, dtype=np.float64) ** 2))


def lambda_eff_from(Lambda: float, E_gap: float) -> float:
    if not (0.0 < E_gap < 2.0 * Lambda):
        return float("nan")
    return math.sqrt(E_gap * (2.0 * Lambda - E_gap))


# --------------------------------------------------------------------------- #
# Closed-form derivatives
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Sensitivity:
    """``d(lambda_eff)`` per unit of each archive variable, at one point."""

    Lambda: float
    E_gap: float
    lambda_h1: float
    lambda_h2: float
    lambda_eff: float
    d_le_d_gap: float
    d_le_d_lambda: float
    d_le_d_lambda_h1: float
    d_le_d_lambda_h2: float
    d_le_d_sumsq_w: float
    #: ``E_gap`` at which ``lambda_eff`` is maximal for this ``Lambda`` (``= Lambda``).
    gap_vertex: float
    #: True when the archive already sits past the vertex (so more ``E_gap`` helps).
    past_vertex: bool
    #: Total ``-lambda_eff`` change available by moving ``E_gap`` to the vertex
    #: while holding ``Lambda`` fixed (a bound; ``Lambda`` is not actually fixed).
    vertex_gain_bound: float

    def as_dict(self) -> dict[str, Any]:
        return {
            "Lambda": self.Lambda,
            "E_gap": self.E_gap,
            "lambda_h1": self.lambda_h1,
            "lambda_h2": self.lambda_h2,
            "lambda_eff": self.lambda_eff,
            "d_lambda_eff_d_E_gap": self.d_le_d_gap,
            "d_lambda_eff_d_Lambda": self.d_le_d_lambda,
            "d_lambda_eff_d_lambda_h1": self.d_le_d_lambda_h1,
            "d_lambda_eff_d_lambda_h2": self.d_le_d_lambda_h2,
            "d_lambda_eff_d_sumsq_W": self.d_le_d_sumsq_w,
            "gap_vertex": self.gap_vertex,
            "past_vertex": self.past_vertex,
            "vertex_gain_bound": self.vertex_gain_bound,
        }


def sensitivity(*, Lambda: float, E_gap: float, lambda_h1: float) -> Sensitivity:
    """Exact first derivatives of ``lambda_eff`` at ``(Lambda, E_gap)``.

    ``lambda_eff = sqrt(E_gap (2 Lambda - E_gap))``, so for ``D = 2 Lambda - E_gap``

        dlambda_eff/dE_gap  = (Lambda - E_gap) / lambda_eff
        dlambda_eff/dLambda = E_gap / lambda_eff

    and since ``Lambda = lambda_h1 + lambda_h2`` those two transfer unchanged to
    ``lambda_h1`` and ``lambda_h2``. Because ``E_SOS`` carries
    ``-1/2 sum_x W_x^2``, raising ``sum W^2`` by one unit lowers ``E_gap`` by one
    unit, hence ``dlambda_eff/d(sum W^2) = -dlambda_eff/dE_gap``.
    """
    le = lambda_eff_from(Lambda, E_gap)
    if not math.isfinite(le) or le <= 0.0:
        return Sensitivity(
            Lambda=float(Lambda),
            E_gap=float(E_gap),
            lambda_h1=float(lambda_h1),
            lambda_h2=float(Lambda - lambda_h1),
            lambda_eff=float("nan"),
            d_le_d_gap=float("nan"),
            d_le_d_lambda=float("nan"),
            d_le_d_lambda_h1=float("nan"),
            d_le_d_lambda_h2=float("nan"),
            d_le_d_sumsq_w=float("nan"),
            gap_vertex=float(Lambda),
            past_vertex=bool(E_gap > Lambda),
            vertex_gain_bound=float("nan"),
        )
    d_gap = (Lambda - E_gap) / le
    d_lam = E_gap / le
    vertex = float(Lambda)
    best = lambda_eff_from(Lambda, vertex)
    gain = (le / best) if math.isfinite(best) and best > 0 else float("nan")
    return Sensitivity(
        Lambda=float(Lambda),
        E_gap=float(E_gap),
        lambda_h1=float(lambda_h1),
        lambda_h2=float(Lambda - lambda_h1),
        lambda_eff=float(le),
        d_le_d_gap=float(d_gap),
        d_le_d_lambda=float(d_lam),
        d_le_d_lambda_h1=float(d_lam),
        d_le_d_lambda_h2=float(d_lam),
        d_le_d_sumsq_w=float(-d_gap),
        gap_vertex=vertex,
        past_vertex=bool(E_gap > Lambda),
        vertex_gain_bound=float(gain),
    )


# --------------------------------------------------------------------------- #
# The two archive-only knobs
# --------------------------------------------------------------------------- #
def gap_from_components(
    *,
    energy_upper: float,
    e_const: float,
    lambda_h1: float,
    sum_eigenvalues: float,
    sumsq_w: float,
) -> float:
    """``E_gap = UPPER - [e_const - (lambda_h1 - sum lambda) - 1/2 sum W^2]``."""
    e_sos = e_const - (lambda_h1 - sum_eigenvalues) - 0.5 * float(sumsq_w)
    return float(energy_upper) - float(e_sos)


def h2_zero_scan(
    *,
    w: np.ndarray,
    lambda_h1: float,
    energy_upper: float,
    e_const: float,
    sum_eigenvalues: float,
    gap_floor: float = MARGIN_E_GAP,
    lambda_floor: float = MARGIN_LAMBDA,
) -> dict[str, Any]:
    """Exact ``lambda_eff`` for the whole ``H2_I = alpha * s`` line **and** ``H2_I = 0``.

    The ``lambda_h2`` term and the ``E_SOS`` penalty are both exact functions of
    ``alpha`` for a *fixed* spectrum (``dfth_lambda.h2_family_effect``), and the
    ``H2_I = 0`` point (the absolute ``lambda_h2`` floor) is **off** that line.
    This function scores both families under the same gate margins and reports
    which one wins, so the choice is measured rather than assumed.

    The spectrum is *fixed* here: this is the bound, exactly as
    ``h2_family_effect`` documents. ``dfth_lambda.tune_h2_i`` is the exact
    (``DFTHCModel.evaluate``-driven) version of the same walk.
    """
    w = np.asarray(w, dtype=np.float64)
    s = w.sum(axis=1)  # (R, C)
    l1 = l1_mass(w)
    rows: list[dict[str, float]] = []
    grid = [i / 100.0 for i in range(-100, 201)]
    for a in grid:
        # H2_I = a * s  ->  W = (a - 1) * s
        h2 = a * s
        lam2 = float(0.25 * np.sum((l1 + np.abs(h2)) ** 2))
        lam = lambda_h1 + lam2
        sumsq = float(np.sum(((a - 1.0) * s) ** 2))
        gap = gap_from_components(
            energy_upper=energy_upper,
            e_const=e_const,
            lambda_h1=lambda_h1,
            sum_eigenvalues=sum_eigenvalues,
            sumsq_w=sumsq,
        )
        le = lambda_eff_from(lam, gap)
        feasible = (
            math.isfinite(le) and lam > lambda_floor and gap > gap_floor
        )
        rows.append(
            {
                "alpha": float(a),
                "lambda_h2": lam2,
                "Lambda": lam,
                "sumsq_W": sumsq,
                "E_gap": gap,
                "lambda_eff": le,
                "feasible": bool(feasible),
            }
        )
    # H2_I = 0 exactly (the lambda_h2 floor), scored the same way.
    zeros = np.zeros_like(s)
    lam2_zero = float(0.25 * np.sum(l1**2))
    lam_zero = lambda_h1 + lam2_zero
    gap_zero = gap_from_components(
        energy_upper=energy_upper,
        e_const=e_const,
        lambda_h1=lambda_h1,
        sum_eigenvalues=sum_eigenvalues,
        sumsq_w=float(np.sum(s**2)),
    )
    le_zero = lambda_eff_from(lam_zero, gap_zero)
    zero_row = {
        "alpha": None,
        "lambda_h2": lam2_zero,
        "Lambda": lam_zero,
        "sumsq_W": float(np.sum(s**2)),
        "E_gap": gap_zero,
        "lambda_eff": le_zero,
        "feasible": bool(
            math.isfinite(le_zero) and lam_zero > lambda_floor and gap_zero > gap_floor
        ),
    }
    feasible_rows = [r for r in rows if r["feasible"]]
    if zero_row["feasible"]:
        feasible_rows = feasible_rows + [zero_row]
    best = min(feasible_rows, key=lambda r: r["lambda_eff"]) if feasible_rows else None
    now = next((r for r in rows if abs(r["alpha"]) < 1e-12), rows[0])
    return {
        "now": now,
        "h2_zero": zero_row,
        "best": best,
        "best_family": (
            None
            if best is None
            else ("H2_I = 0" if best["alpha"] is None else "H2_I = alpha*s")
        ),
        "gain_vs_now": (
            (now["lambda_eff"] / best["lambda_eff"])
            if best and best["lambda_eff"]
            else float("nan")
        ),
        "rows": rows,
        "note": "spectrum held fixed; exact only for lambda_h2 / Lambda / E_SOS",
    }


def beta1_scan(
    *,
    eigenvalues: Sequence[float],
    energy_upper: float,
    ecore: float,
    electrons: int,
    beta_1: float,
    sumsq_w: float,
    beta_grid: Iterable[float] | None = None,
    gap_floor: float = MARGIN_E_GAP,
    lambda_floor: float = MARGIN_LAMBDA,
) -> dict[str, Any]:
    """``lambda_eff`` as a function of the identity shift ``beta_1`` (spectrum fixed).

    ``h1' = h1_thc - eta/2 S + beta_1 I - sum W X`` has spectrum
    ``{lambda_j + beta_1}``. ``e_sos()`` above already subtracts ``eta*beta_1``
    from ``ecore``. The fixed verifier constant ``UPPER_ENERGY`` is an *absolute*
    energy, so it moves with the same shift; :func:`beta1_scan` therefore uses
    ``ecore`` for ``e_const`` and ``UPPER + eta*b`` for ``energy_upper``, which
    collapses to exactly the official expression

        lambda_h1(b) = sum_j |lambda_j + b|
        E_SOS(b)     = ecore - eta*b - (sum_j |lambda_j + b| - sum_j (lambda_j + b))
                       - 1/2 sum W^2
        E_gap(b)     = UPPER - E_SOS(b)

    ``lambda_h1`` is piecewise linear in ``b`` with a kink at every ``-lambda_j``.
    Above the largest ``-lambda_j`` every eigenvalue is positive, so
    ``lambda_h1 = sum_j (lambda_j + b)`` and ``sum |lambda_j+b| - sum (lambda_j+b)
    = 0``; there ``E_SOS = ecore - eta*b - 1/2 sum W^2`` and ``E_gap`` **rises by
    ``eta`` per unit of ``b``**. Below that kink ``E_gap`` falls by
    ``(2*k - eta)`` per unit of ``b`` for ``k`` negative eigenvalues, so the usable
    region is the positive-shift one — which is also where ``lambda_h1`` is
    cheapest. Which effect wins is then decided by :func:`sensitivity`.

    ``error_1`` is not modelled here: it is the distance between ``h1'`` and its
    eigen-decomposition rounded to the QROM basis, and shifting the spectrum does
    not move that residual in the leading order. Any candidate produced from this
    scan must still be checked with ``DFTHCModel.evaluate``.
    """
    ev = np.asarray(eigenvalues, dtype=np.float64)
    # Scan the kink-free region `b > max(-lambda_j)`, where dE_gap/db = +eta.
    if beta_grid is None:
        lo = float(-ev.min()) + 1e-9
        hi = lo + 6.0
        beta_grid = np.linspace(lo, hi, 240)
    rows: list[dict[str, float]] = []
    for b in beta_grid:
        shifted = ev + float(b)
        lam1 = float(np.sum(np.abs(shifted)))
        lam = lam1  # lambda_h2 is unchanged: H2_I and W do not depend on beta_1
        # e_sos already carries `-eta*beta_1`; `shifted` carries the new spectrum.
        # `energy_upper` is absolute, so it moves with the shift like E_SOS does.
        gap = gap_from_components(
            energy_upper=float(energy_upper) + float(electrons) * float(b),
            e_const=float(ecore),
            lambda_h1=lam1,
            sum_eigenvalues=float(np.sum(shifted)),
            sumsq_w=sumsq_w,
        )
        gap += float(electrons) * float(beta_1)
        le = lambda_eff_from(lam, gap)
        rows.append(
            {
                "beta_1": float(b),
                "lambda_h1": lam1,
                "Lambda": lam,
                "E_gap": gap,
                "lambda_eff": le,
                "feasible": bool(
                    math.isfinite(le) and lam > lambda_floor and gap > gap_floor
                ),
            }
        )
    feasible = [r for r in rows if r["feasible"]]
    now = min(rows, key=lambda r: abs(r["beta_1"] - float(beta_1)))
    best = min(feasible, key=lambda r: r["lambda_eff"]) if feasible else now
    return {
        "now": now,
        "best": best,
        "gain_vs_now": (now["lambda_eff"] / best["lambda_eff"])
        if best["lambda_eff"]
        else float("nan"),
        "spectrum_asymmetry": {
            "positive_mass": float(np.sum(ev[ev > 0])),
            "negative_mass": float(np.sum(ev[ev < 0])),
            "count_negative": int(np.sum(ev < 0)),
            "count_total": int(ev.size),
        },
        "rows": rows,
        "note": "spectrum and eigenvectors held fixed; error_1 not modelled",
    }


# --------------------------------------------------------------------------- #
# Report
# --------------------------------------------------------------------------- #
def render_markdown(report: Mapping[str, Any]) -> str:
    """Render the sensitivity dict produced by :func:`analyse` as markdown."""
    lines: list[str] = ["# dfthcsos lambda_eff sensitivity (exact)", ""]
    sens = report.get("sensitivity") or {}
    if sens:
        lines += [
            "| quantity | value |",
            "| :--- | ---: |",
            f"| `Lambda` | {sens['Lambda']:.6f} |",
            f"| `E_gap` | {sens['E_gap']:.6f} |",
            f"| `lambda_h1` | {sens['lambda_h1']:.6f} |",
            f"| `lambda_h2` | {sens['lambda_h2']:.6f} |",
            f"| `lambda_eff` | {sens['lambda_eff']:.6f} |",
            f"| `d lambda_eff / d E_gap` | {sens['d_lambda_eff_d_E_gap']:+.6f} |",
            f"| `d lambda_eff / d Lambda` | {sens['d_lambda_eff_d_Lambda']:+.6f} |",
            f"| `d lambda_eff / d sum(W^2)` | {sens['d_lambda_eff_d_sumsq_W']:+.6f} |",
            f"| past vertex (`E_gap > Lambda`) | {sens['past_vertex']} |",
            f"| vertex gain bound | {sens['vertex_gain_bound']:.4f}x |",
            "",
        ]
    for key, title in (
        ("h2_scan", "`H2_I` family (exact `lambda_h2` / `Lambda` / `E_SOS`)"),
        ("beta_scan", "`beta_1` identity shift (spectrum fixed)"),
    ):
        block = report.get(key)
        if not block:
            continue
        lines += [f"## {title}", ""]
        now, best = block.get("now") or {}, block.get("best") or {}
        lines += [
            f"- now: `lambda_eff = {now.get('lambda_eff', float('nan')):.6f}` "
            f"(Lambda {now.get('Lambda', float('nan')):.6f}, "
            f"E_gap {now.get('E_gap', float('nan')):.6f})",
            f"- best feasible: `lambda_eff = {best.get('lambda_eff', float('nan')):.6f}`",
            f"- gain: **{block.get('gain_vs_now', float('nan')):.6f}x** on the "
            "dfthcsos ratio",
            "",
        ]
    return "\n".join(lines)


def analyse(
    *,
    w: np.ndarray,
    h2_i: np.ndarray,
    eigenvalues: Sequence[float],
    energy_upper: float,
    ecore: float,
    electrons: int,
    beta_1: float,
) -> dict[str, Any]:
    """Full exact sensitivity report for one archive's stored arrays."""
    w = np.asarray(w, dtype=np.float64)
    h2 = np.asarray(h2_i, dtype=np.float64)
    ev = np.asarray(eigenvalues, dtype=np.float64)
    s = w.sum(axis=1)
    big_w = h2 - s
    lam1 = float(np.sum(np.abs(ev)))
    lam2 = lambda_h2_norm(w, h2)
    lam = lam1 + lam2
    sumsq = w4_norm(big_w)
    gap = gap_from_components(
        energy_upper=energy_upper,
        e_const=float(ecore) - float(electrons) * float(beta_1),
        lambda_h1=lam1,
        sum_eigenvalues=float(np.sum(ev)),
        sumsq_w=sumsq,
    )
    sens = sensitivity(Lambda=lam, E_gap=gap, lambda_h1=lam1)
    return {
        "sensitivity": sens.as_dict(),
        "h2_scan": h2_zero_scan(
            w=w,
            lambda_h1=lam1,
            energy_upper=energy_upper,
            e_const=float(ecore) - float(electrons) * float(beta_1),
            sum_eigenvalues=float(np.sum(ev)),
        ),
        "beta_scan": beta1_scan(
            eigenvalues=ev,
            energy_upper=energy_upper,
            ecore=float(ecore),
            electrons=int(electrons),
            beta_1=float(beta_1),
            sumsq_w=sumsq,
        ),
    }


__all__ = [
    "ERROR_MAX",
    "E_GAP_FLOOR",
    "LAMBDA_FLOOR",
    "MARGIN_E_GAP",
    "MARGIN_ERROR",
    "MARGIN_LAMBDA",
    "Sensitivity",
    "analyse",
    "beta1_scan",
    "gap_from_components",
    "h2_zero_scan",
    "l1_mass",
    "lambda_eff_from",
    "lambda_h2_norm",
    "render_markdown",
    "sensitivity",
    "w4_norm",
]
