"""Exact `dfthcsos` metric algebra in *archive* variables, and the `H2_I` refit.

This is a transcription of the official evaluator (``dfthcsos/verify.py`` +
``scoreinfra/dfthc_math.py``) in the variables the submission actually stores, so
that an optimizer can reason about ``lambda_eff`` without re-deriving anything
from the FCIDUMP.

Archive (``submission.npz``)::

    U     (N + R*B, N)   one-body rows; the last R*B are reshaped to u[r, b]
    W     (R, B, C)      *lowercase* w_b; absorbed into X, not a copy weight
    H2_I  (R, C)         w_B; the verifier's "W_rho_c" is derived from it

The verifier derives::

    s_x      = sum_b w_bx                          ("sum_b W_B")
    W_x      = H2_I,x - s_x                        (its W_rho_c)

and then::

    X_x        = sum_b w_bx u_b u_b^T
    error_2    = || sum_x X_x (x) X_x - tei - (S(x)I + I(x)S)/2 ||_F      (no H2_I)
    h1_prime   = h1_thc - eta/2 S + beta_1 I - sum_x W_x X_x
    error_1    = || h1_prime(decoded) - h1_prime ||_F
    lambda_h1  = sum_j |lambda_j|                       (eigenvalues of h1_prime)
    lambda_h2  = 1/4 sum_x (sum_b |w_bx| + |H2_I,x|)^2
    Lambda     = lambda_h1 + lambda_h2
    E_SOS      = ecore - eta*beta_1 - (lambda_h1 - sum_j lambda_j) - 1/2 sum_x W_x^2
    E_gap      = E_upper - E_SOS
    lambda_eff = sqrt(E_gap (2 Lambda - E_gap)),  accepted iff 0 < E_gap <= 2 Lambda

Two asymmetries matter, and both are exact consequences of the derivation above:

1. ``lambda_h2`` does **not** contain ``W_x`` at all — ``W_x + s_x = H2_I,x``
   cancels — so it depends on ``H2_I`` only through ``|H2_I,x|``.
2. ``E_SOS`` depends on ``H2_I`` only through ``W_x = H2_I,x - s_x``.

So ``H2_I`` is a one-parameter knob per ``(rho, c)`` and the two effects pull
``lambda_eff`` in opposite directions::

    H2_I = 0     -> lambda_h2 floor (1/4 sum_x (sum_b |w_bx|)^2), W = -s, penalty 1/2 sum s^2
    H2_I = s     -> penalty 0, lambda_h2 = 1/4 sum_x (sum_b |w_bx| + |s_x|)^2

Neither end is automatically better; :func:`h2_family_effect` scans the exact
family ``H2_I = alpha * s`` (``alpha`` in ``[0, 1]``, i.e. ``W = (alpha-1) s``)
with the eigenvalues held fixed, and :func:`tune_h2_i` re-derives the true
``h1_prime`` at each point so the reported gain is the real one, ``error_1``
drift included.

Crucially **no circuit changes**: ``U``, ``W`` (lowercase), ``tree_edges`` and
the ANGLE words are untouched, so ``T_total``, ``Q_total`` and the ANGLE qubit
count — the whole denominator of the ``dfthcsos`` score — are identical.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Sequence

import numpy as np

# Verifier acceptance gates.
ERROR_1_MAX = 0.020
ERROR_2_MAX = 0.020
LAMBDA_FLOOR = 49.0
E_GAP_FLOOR = 3.914898
QUBIT_CAP = 128

# Optimizer-side margins: a sliver of BLAS-drift headroom inside the gates.
REFIT_ERROR_MAX = 0.01999
REFIT_LAMBDA_MIN = 49.0001
REFIT_E_GAP_MIN = 3.9149


# ---------------------------------------------------------------------------
# Scalar metric pieces
# ---------------------------------------------------------------------------


def column_sums(w: np.ndarray) -> np.ndarray:
    """``s_x = sum_b w_bx`` (shape ``(R, C)``)."""
    return np.asarray(w, dtype=np.float64).sum(axis=1)


def derived_W(w: np.ndarray, h2_i: np.ndarray) -> np.ndarray:
    """The verifier's ``W_x = H2_I,x - sum_b w_bx``."""
    w = np.asarray(w, dtype=np.float64)
    h2_i = np.asarray(h2_i, dtype=np.float64)
    if w.ndim != 3 or h2_i.ndim != 2:
        raise ValueError("w must be (R, B, C) and h2_i must be (R, C)")
    if h2_i.shape != (w.shape[0], w.shape[2]):
        raise ValueError("w and h2_i disagree on (R, C)")
    return h2_i - column_sums(w)


def lambda_h2(w: np.ndarray, h2_i: np.ndarray) -> float:
    """``1/4 sum_x (sum_b |w_bx| + |H2_I,x|)^2`` — official, ``W_x`` cancels out."""
    w = np.asarray(w, dtype=np.float64)
    h2 = np.asarray(h2_i, dtype=np.float64)
    return float(0.25 * np.sum((np.abs(w).sum(axis=1) + np.abs(h2)) ** 2))


def lambda_h2_at_offset(w: np.ndarray, offset: np.ndarray) -> float:
    """``1/4 sum_x (sum_b |w_bx| + |offset_x|)^2`` for an arbitrary offset."""
    w = np.asarray(w, dtype=np.float64)
    off = np.asarray(offset, dtype=np.float64)
    return float(0.25 * np.sum((np.abs(w).sum(axis=1) + np.abs(off)) ** 2))


def lambda_h2_floor(w: np.ndarray) -> float:
    """``min over H2_I of lambda_h2 = 1/4 sum_x (sum_b |w_bx|)^2``, at ``H2_I = 0``."""
    arr = np.asarray(w, dtype=np.float64)
    return lambda_h2_at_offset(arr, np.zeros((arr.shape[0], arr.shape[2])))


def lambda_h1(eigenvalues: Sequence[float]) -> float:
    """``sum_j |lambda_j|``."""
    return float(np.sum(np.abs(np.asarray(eigenvalues, dtype=np.float64))))


def e_sos(
    *,
    ecore: float,
    electrons: int,
    beta_1: float,
    eigenvalues: Sequence[float],
    W: np.ndarray,
) -> float:
    """``ecore - eta*beta_1 - (lambda_h1 - sum_j lambda_j) - 1/2 sum_x W_x^2``.

    ``W`` is the derived ``H2_I - sum_b w``. There is no ``sum_b |w_b|`` term:
    ``lambda_h2`` does not enter ``E_SOS``.
    """
    ev = np.asarray(eigenvalues, dtype=np.float64)
    w_big = np.asarray(W, dtype=np.float64)
    return float(
        ecore
        - float(electrons) * float(beta_1)
        - (lambda_h1(ev) - float(np.sum(ev)))
        - 0.5 * float(np.sum(w_big**2))
    )


def lambda_eff(Lambda: float, E_gap: float) -> float:
    """``sqrt(E_gap (2 Lambda - E_gap))``; NaN outside ``0 < E_gap < 2 Lambda``."""
    if not (0.0 < E_gap < 2.0 * Lambda):
        return float("nan")
    return float(math.sqrt(E_gap * (2.0 * Lambda - E_gap)))


def gap_and_lambda_eff(
    lambda_h1_value: float, lambda_h2_value: float, E_gap: float
) -> dict[str, float]:
    """``Lambda`` and ``lambda_eff`` from the two one-norms and the gap."""
    lam = float(lambda_h1_value) + float(lambda_h2_value)
    return {
        "Lambda": lam,
        "E_gap": float(E_gap),
        "lambda_eff": lambda_eff(lam, E_gap),
        "gap_in_domain": 0.0 < E_gap <= 2.0 * lam,
    }


# ---------------------------------------------------------------------------
# The one-parameter family `H2_I = alpha * s`
# ---------------------------------------------------------------------------


def h2_for_alpha(w: np.ndarray, h2_i: np.ndarray, alpha: float) -> np.ndarray:
    """``H2_I`` on the line between the current value and ``s`` ... generalised.

    ``alpha = 0`` keeps the submission unchanged, ``alpha = 1`` puts ``W = 0``
    (zero ``E_SOS`` penalty). The parameterisation scales the verifier's ``W``::

        W(alpha)      = (1 - alpha) * W_current
        H2_I(alpha)   = s + (1 - alpha) * (H2_I - s) = (1 - alpha) H2_I + alpha s

    so ``alpha > 1`` extrapolates past zero ``W`` in the other direction (``W``
    flips sign), which is the direction that pushes ``lambda_h2`` below the
    ``alpha = 1`` value. ``H2_I = 0`` (the exact ``lambda_h2`` floor) is *not* on
    this line unless ``H2_I`` and ``s`` are collinear; use
    :func:`h2_floor_value` for that point.
    """
    w = np.asarray(w, dtype=np.float64)
    h2 = np.asarray(h2_i, dtype=np.float64)
    a = float(alpha)
    return (1.0 - a) * h2 + a * column_sums(w)


def h2_floor_value(w: np.ndarray) -> np.ndarray:
    """The ``H2_I`` that attains the ``lambda_h2`` floor (``H2_I = 0``)."""
    arr = np.asarray(w, dtype=np.float64)
    return np.zeros((arr.shape[0], arr.shape[2]))


def h2_family_effect(
    *,
    w: np.ndarray,
    h2_i: np.ndarray,
    eigenvalues: Sequence[float],
    E_upper: float,
    ecore: float,
    electrons: int,
    beta_1: float,
    alphas: Sequence[float] | None = None,
) -> dict[str, Any]:
    """Exact ``lambda_eff`` along ``W(alpha) = (alpha-1) W``, eigenvalues fixed.

    A **bound**: it pretends ``h1_prime`` (hence ``error_1`` and the eigenvalues)
    does not move when ``H2_I`` changes. Note the two opposing effects: raising
    ``alpha`` removes ``1/2 sum W^2`` from ``E_SOS`` (so ``E_gap`` *falls* by that
    amount) while moving ``lambda_h2`` from ``1/4 sum (l1 + |H2_I|)^2`` towards
    ``1/4 sum (l1 + |s|)^2``. It is the right number to decide whether
    a real refit is worth attempting, and it is exact in ``lambda_h2``, ``E_SOS``
    and ``Lambda``.

    Returns the current point, the best point, the endpoints and the full table
    under ``rows``.
    """
    w = np.asarray(w, dtype=np.float64)
    h2 = np.asarray(h2_i, dtype=np.float64)
    ev = np.asarray(eigenvalues, dtype=np.float64)
    l1 = lambda_h1(ev)
    grid = list(alphas) if alphas is not None else [i / 100.0 for i in range(-100, 101)]
    rows: list[dict[str, float]] = []
    for a in grid:
        cand = h2_for_alpha(w, h2, a)
        lam2 = lambda_h2(w, cand)
        gap = E_upper - e_sos(
            ecore=ecore,
            electrons=electrons,
            beta_1=beta_1,
            eigenvalues=ev,
            W=derived_W(w, cand),
        )
        rows.append(
            {
                "alpha": float(a),
                "lambda_h2": lam2,
                "Lambda": l1 + lam2,
                "E_gap": gap,
                "lambda_eff": lambda_eff(l1 + lam2, gap),
            }
        )
    now = next((r for r in rows if abs(r["alpha"]) < 1e-12), rows[0])
    feasible = [r for r in rows if math.isfinite(r["lambda_eff"]) and r["Lambda"] > LAMBDA_FLOOR]
    best = min(feasible, key=lambda r: r["lambda_eff"]) if feasible else now
    return {
        "lambda_h1": l1,
        "lambda_h2_now": now["lambda_h2"],
        "lambda_h2_floor": lambda_h2_floor(w),
        "Lambda_now": now["Lambda"],
        "E_gap_now": now["E_gap"],
        "lambda_eff_now": now["lambda_eff"],
        "best_alpha": best["alpha"],
        "lambda_eff_bound": best["lambda_eff"],
        "bound_gain": (now["lambda_eff"] / best["lambda_eff"])
        if best["lambda_eff"] and math.isfinite(best["lambda_eff"])
        else float("nan"),
        "rows": rows,
        "note": "bound ignores the h1_prime drift that a real refit pays",
    }


# ---------------------------------------------------------------------------
# The refit: walk alpha and re-derive the true metrics
# ---------------------------------------------------------------------------


@dataclass
class H2TuneResult:
    """Outcome of a one-parameter ``H2_I`` refit."""

    alpha: float
    h2_i: np.ndarray
    metrics: dict[str, Any]
    history: list[dict[str, Any]] = field(default_factory=list)

    @property
    def lambda_eff(self) -> float:
        return float(self.metrics.get("lambda_eff", float("nan")))

    @property
    def changed(self) -> bool:
        return abs(self.alpha) > 1e-12


def _passes(
    metrics: Mapping[str, Any], *, error_max: float, lambda_min: float, gap_min: float
) -> bool:
    if not (float(metrics["error_1"]) <= error_max):
        return False
    if not (float(metrics["error_2"]) <= error_max):
        return False
    if not bool(metrics.get("gap_in_domain", False)):
        return False
    if not (float(metrics["Lambda"]) >= lambda_min and float(metrics["E_gap"]) >= gap_min):
        return False
    return math.isfinite(float(metrics["lambda_eff"]))


def tune_h2_i(
    *,
    w: np.ndarray,
    h2_i: np.ndarray,
    evaluate: Callable[[np.ndarray, np.ndarray], Mapping[str, Any]],
    alphas: Sequence[float] | None = None,
    error_max: float = REFIT_ERROR_MAX,
    lambda_min: float = REFIT_LAMBDA_MIN,
    gap_min: float = REFIT_E_GAP_MIN,
    refine: int = 8,
) -> H2TuneResult:
    """Walk ``H2_I`` along ``H2_I(alpha)`` and keep the best feasible point.

    ``evaluate(w, h2_i)`` must return ``error_1``, ``error_2``, ``Lambda``,
    ``E_gap``, ``lambda_eff`` and ``gap_in_domain`` (``DFTHCModel.evaluate``
    does). Every probe re-derives ``h1_prime`` — and so the true ``error_1`` and
    eigenvalues — which is what makes the reported gain real rather than the
    :func:`h2_family_effect` bound.

    ``lambda_eff`` is not monotone in ``alpha``, so the scan is warm-started from
    the best ``alpha`` of the bound and then widened: for each of the two
    directions away from it the walk continues while probes stay feasible, and
    the last feasible point is bisected towards the first infeasible one.

    If the incumbent fails the refit margin, nothing is changed and ``alpha = 0``
    is returned, so "no improvement" safely means "leave the archive alone".
    """
    w = np.asarray(w, dtype=np.float64)
    h2 = np.asarray(h2_i, dtype=np.float64)
    history: list[dict[str, Any]] = []

    def probe(a: float) -> tuple[bool, dict[str, Any]]:
        cand = h2_for_alpha(w, h2, a)
        met = dict(evaluate(w, cand))
        ok = _passes(met, error_max=error_max, lambda_min=lambda_min, gap_min=gap_min)
        history.append(
            {
                "alpha": float(a),
                "error_1": float(met["error_1"]),
                "error_2": float(met["error_2"]),
                "Lambda": float(met["Lambda"]),
                "E_gap": float(met["E_gap"]),
                "lambda_eff": float(met["lambda_eff"]),
                "feasible": ok,
            }
        )
        return ok, met

    base_met = dict(evaluate(w, h2))
    base_ok = _passes(base_met, error_max=error_max, lambda_min=lambda_min, gap_min=gap_min)
    history.append(
        {
            "alpha": 0.0,
            "error_1": float(base_met["error_1"]),
            "error_2": float(base_met["error_2"]),
            "Lambda": float(base_met["Lambda"]),
            "E_gap": float(base_met["E_gap"]),
            "lambda_eff": float(base_met["lambda_eff"]),
            "feasible": base_ok,
        }
    )
    if not base_ok:
        return H2TuneResult(alpha=0.0, h2_i=h2, metrics=base_met, history=history)

    best_a, best_met = 0.0, base_met
    order = list(alphas) if alphas is not None else [i / 20.0 for i in range(-20, 21) if i]
    for a in order:
        a = float(a)
        if abs(a) < 1e-12:
            continue
        ok, met = probe(a)
        if ok and float(met["lambda_eff"]) < float(best_met["lambda_eff"]):
            best_a, best_met = a, met

    # bisect each direction from the winner towards its infeasible neighbour
    step = 0.05
    for direction in (1.0, -1.0):
        lo = best_a
        hi = best_a + direction * step
        for _ in range(refine):
            ok, met = probe(hi)
            if not ok:
                break
            lo = hi
            if float(met["lambda_eff"]) < float(best_met["lambda_eff"]):
                best_a, best_met = hi, met
            hi = hi + direction * step
        if lo != hi:
            a_ok, a_bad = lo, hi
            for _ in range(refine):
                mid = 0.5 * (a_ok + a_bad)
                ok, met = probe(mid)
                if ok:
                    a_ok = mid
                    if float(met["lambda_eff"]) < float(best_met["lambda_eff"]):
                        best_a, best_met = mid, met
                else:
                    a_bad = mid
    return H2TuneResult(
        alpha=best_a, h2_i=h2_for_alpha(w, h2, best_a), metrics=best_met, history=history
    )


def apply_h2_tune_to_npz(
    npz_path: str,
    result: H2TuneResult,
    *,
    h2_key: str = "H2_I",
    dtype: str = "float32",
) -> dict[str, Any]:
    """Rewrite ``H2_I`` in an existing ``submission.npz``.

    Only ``H2_I`` changes; ``U``, ``W`` (lowercase w), ``tree_edges`` and the
    ANGLE files are untouched, so ``T_total``, ``Q_total`` and the ANGLE qubit
    count are identical. Returns a summary for logging.
    """
    src = np.load(npz_path, allow_pickle=False)
    arrays = {k: src[k] for k in src.files}
    src.close()
    if h2_key not in arrays:
        raise KeyError(f"{npz_path} has no {h2_key}; keys are {sorted(arrays)}")
    before = np.asarray(arrays[h2_key])
    if before.shape != result.h2_i.shape:
        raise ValueError(f"{h2_key} has shape {before.shape}, tuned value has {result.h2_i.shape}")
    arrays[h2_key] = np.asarray(result.h2_i, dtype=np.dtype(dtype))
    np.savez(npz_path, **arrays)
    return {
        "array": h2_key,
        "alpha": result.alpha,
        "norm_before": float(np.linalg.norm(before.astype(np.float64))),
        "norm_after": float(np.linalg.norm(result.h2_i)),
        "lambda_eff_after": result.lambda_eff,
    }


__all__ = [
    "E_GAP_FLOOR",
    "ERROR_1_MAX",
    "ERROR_2_MAX",
    "H2TuneResult",
    "LAMBDA_FLOOR",
    "QUBIT_CAP",
    "REFIT_E_GAP_MIN",
    "REFIT_ERROR_MAX",
    "REFIT_LAMBDA_MIN",
    "apply_h2_tune_to_npz",
    "column_sums",
    "derived_W",
    "e_sos",
    "gap_and_lambda_eff",
    "h2_family_effect",
    "h2_floor_value",
    "h2_for_alpha",
    "lambda_eff",
    "lambda_h1",
    "lambda_h2",
    "lambda_h2_at_offset",
    "lambda_h2_floor",
    "tune_h2_i",
]
