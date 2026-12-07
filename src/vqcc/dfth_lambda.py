"""`dfthcsos` one-norm algebra: the exact ``lambda_h2`` bound, the collapse and its limits.

Everything here mirrors ``verifiers/dfthcsos/scoreinfra/dfthc_math.py`` and is
stated as a theorem-then-test pair, because two tempting "levers" in this metric
turn out not to exist and it matters to know which is which.

Definitions (official)::

    e_x        = |w_x| + |W_x + sum_b w_bx|                per x = (rho, c)
    lambda_h2  = 1/4 sum_x e_x^2
    Lambda     = lambda_h1 + lambda_h2
    E_SOS      = K + 1/2 sum_x W_x^2 - lambda_h2
                 with K = E_core - eta*beta_1 - (lambda_h1 - sum_j lambda_j)  (fixed)
    E_gap      = E_upper - E_SOS
    lambda_eff = sqrt(E_gap (2 Lambda - E_gap)),  accepted iff 0 < E_gap <= 2 Lambda
                                         and Lambda > 49.0 and E_gap > 3.914898

Theorem 1 (collapse). Because ``w_B = W + sum_b w_b`` is a free additive offset,
``min_W lambda_h2 = 1/4 sum_x |w_x|^2`` is attained at ``W = -sum_b w_b``.
``lambda_h2`` can therefore always be reduced to its floor without touching any
circuit, but the same choice changes ``E_SOS`` through ``1/2 sum W^2 - lambda_h2``.

Theorem 2 (no free l1 gain). Writing ``X_x = sum_b w_bx u_b u_b^T`` (the only
place ``w`` and ``u`` enter ``error_2``), the pair ``(U, w)`` and ``(P U, P w)``
for a permutation ``P`` of the ``b`` index give identical ``X``; and if the rows
of ``U`` are orthonormal then ``G^T diag(w') G = diag(w)`` forces ``w'`` to be a
permutation of ``w``. So the gauge freedom preserves ``|w_x|``: there is no
exact way to reduce ``|w_x|`` at fixed ``X`` by rotating, only by *re-factorising*
``U`` itself (which is `dfthcsos_opt.refactorize_dfthcsos_compact`, not this module).

Theorem 3 (the metric's domain edge). Along a collapse of size ``d``,
``Lambda(d) = Lambda - d`` and ``E_gap(d) = E_gap + d``, so::

    lambda_eff(d)^2 = (E_gap + d) (2 Lambda - E_gap - 3d)

a downward parabola that vanishes at ``d = (2 Lambda - E_gap)/3`` — the boundary
``E_gap = 2 Lambda`` of the accepted domain. The verifier has **no floor on
``lambda_eff``**, so this path can make ``lambda_eff`` arbitrarily small while the
submission still passes every gate. That is a scoring loophole rather than a
cheaper circuit, so :func:`collapse_headroom` reports the interior minimum and the
domain-edge value separately and never silently recommends the edge.

All functions are pure numpy over ``(w, W)`` and never need the reference
integrals or kickmix.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

FLOOR_LAMBDA = 49.0
FLOOR_E_GAP = 3.914898


# ---------------------------------------------------------------------------
# Scalar quantities from the official metric
# ---------------------------------------------------------------------------


def lambda_h2(w: np.ndarray, W: np.ndarray) -> float:
    """``1/4 sum_x (|w_x|_1 + |W_x + sum_b w_bx|)^2`` (official formula)."""
    w = np.asarray(w, dtype=np.float64)
    W = np.asarray(W, dtype=np.float64)
    w_b = W + w.sum(axis=1)
    return float(0.25 * np.sum((np.linalg.norm(w, ord=1, axis=1) + np.abs(w_b)) ** 2))


def per_column_terms(w: np.ndarray, W: np.ndarray) -> dict[str, np.ndarray]:
    """Per-``(rho, c)`` breakdown: ``l1_x``, ``l2_x``, ``w_Bx`` and ``e_x``."""
    w = np.asarray(w, dtype=np.float64)
    W = np.asarray(W, dtype=np.float64)
    return {
        "l1": np.linalg.norm(w, ord=1, axis=1),
        "l2": np.linalg.norm(w, ord=2, axis=1),
        "w_b": W + w.sum(axis=1),
        "e": np.linalg.norm(w, ord=1, axis=1) + np.abs(W + w.sum(axis=1)),
    }


def lambda_h2_floor(w: np.ndarray) -> float:
    """Theorem 1: ``min_W lambda_h2 = 1/4 sum_x |w_x|_1^2``."""
    w = np.asarray(w, dtype=np.float64)
    return float(0.25 * np.sum(np.linalg.norm(w, ord=1, axis=1) ** 2))


def lambda_h2_l2_bound(w: np.ndarray) -> float:
    """``1/4 sum_x |w_x|_2^2 <= lambda_h2`` for every ``W`` (since ``|v|_1 >= |v|_2``)."""
    w = np.asarray(w, dtype=np.float64)
    return float(0.25 * np.sum(np.linalg.norm(w, ord=2, axis=1) ** 2))


def lambda_eff(Lambda: float, E_gap: float) -> float:
    """``sqrt(E_gap (2*Lambda - E_gap))``; NaN outside ``0 < E_gap < 2 Lambda``.

    ``lambda_eff`` is the length of ``(Lambda, Lambda - E_gap)``, so it *falls* as
    ``Lambda`` grows at fixed ``E_gap``, and it falls to zero as ``E_gap -> 2 Lambda``.
    """
    if not (0.0 < E_gap < 2.0 * Lambda):
        return float("nan")
    return float(math.sqrt(E_gap * (2.0 * Lambda - E_gap)))


MIN_LAMBDA_EFF_AT_FLOORS = lambda_eff(FLOOR_LAMBDA, FLOOR_E_GAP)


# ---------------------------------------------------------------------------
# The collapse
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CollapseResult:
    """A one-norm-collapsed factorisation ``W' = -sum_b w_b + delta``."""

    w: np.ndarray
    W: np.ndarray
    lambda_h2_before: float
    lambda_h2_after: float
    lambda_h2_floor: float
    delta_norm: float
    sum_W_sq_before: float
    sum_W_sq_after: float

    @property
    def gain(self) -> float:
        return (
            self.lambda_h2_before / self.lambda_h2_after
            if self.lambda_h2_after > 0
            else float("inf")
        )

    @property
    def e_sos_shift(self) -> float:
        """``E_SOS' - E_SOS``: ``+1/2 (sum W'^2 - sum W^2) - (lambda_h2' - lambda_h2)``."""
        return 0.5 * (self.sum_W_sq_after - self.sum_W_sq_before) - (
            self.lambda_h2_after - self.lambda_h2_before
        )


def collapse_W(
    w: np.ndarray,
    W: np.ndarray,
    *,
    delta: np.ndarray | None = None,
    delta_norm: float = 0.0,
    seed: int = 0,
) -> CollapseResult:
    """Return ``(w, W')`` with ``W' = -sum_b w_b + delta``.

    ``delta = 0`` attains the exact floor :func:`lambda_h2_floor`; a non-zero
    ``delta`` of norm ``delta_norm`` keeps a residual one-norm which is what
    controls how far ``E_SOS`` moves (see :attr:`CollapseResult.e_sos_shift`).
    """
    w = np.asarray(w, dtype=np.float64)
    W = np.asarray(W, dtype=np.float64)
    if w.ndim != 3 or W.ndim != 2:
        raise ValueError("w must be (R, B, C) and W must be (R, C)")
    if w.shape[0] != W.shape[0] or w.shape[2] != W.shape[1]:
        raise ValueError("w and W disagree on (R, C)")
    if delta is None:
        if delta_norm > 0:
            rng = np.random.default_rng(seed)
            direction = rng.standard_normal(W.shape)
            norm = float(np.linalg.norm(direction))
            delta = direction * (float(delta_norm) / norm) if norm > 0 else np.zeros_like(W)
        else:
            delta = np.zeros_like(W)
    else:
        delta = np.asarray(delta, dtype=np.float64)
        if delta.shape != W.shape:
            raise ValueError(f"delta must have shape {W.shape}, got {delta.shape}")
    W_new = -w.sum(axis=1) + delta
    return CollapseResult(
        w=w,
        W=W_new,
        lambda_h2_before=lambda_h2(w, W),
        lambda_h2_after=lambda_h2(w, W_new),
        lambda_h2_floor=lambda_h2_floor(w),
        delta_norm=float(np.linalg.norm(delta)),
        sum_W_sq_before=float(np.sum(W**2)),
        sum_W_sq_after=float(np.sum(W_new**2)),
    )


def gauge_permutation(
    u: np.ndarray, w: np.ndarray, perm: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Theorem 2's only exact freedom: the same permutation of the ``b`` index."""
    u = np.asarray(u, dtype=np.float64)
    w = np.asarray(w, dtype=np.float64)
    if u.shape[:2] != w.shape[:2]:
        raise ValueError("u and w must agree on (R, B)")
    perm = np.asarray(perm, dtype=np.int64)
    if sorted(perm.tolist()) != list(range(u.shape[1])):
        raise ValueError("perm must be a permutation of range(B)")
    return u[:, perm], w[:, perm]


# ---------------------------------------------------------------------------
# Headroom along the collapse path
# ---------------------------------------------------------------------------


def collapse_lambda_eff(Lambda: float, E_gap: float, d: float) -> float:
    """``lambda_eff`` after a collapse of size ``d`` (Theorem 3)."""
    return lambda_eff(Lambda - d, E_gap + d)


def collapse_headroom(
    *,
    Lambda: float,
    E_gap: float,
    lambda_h2_value: float,
    samples: int = 20001,
) -> dict[str, float]:
    """Scan ``d in [0, lambda_h2]`` for the best in-domain ``lambda_eff``.

    Exact path: ``Lambda(d) = Lambda - d``, ``E_gap(d) = E_gap + d``. The squared
    multiplier is the downward parabola ``(E_gap + d)(2 Lambda - E_gap - 3d)``, so
    ``lambda_eff`` rises to a peak at ``d = (2 Lambda - E_gap)/6`` and then falls,
    reaching zero at the domain edge ``d = (2 Lambda - E_gap)/3``.

    Returns the base value, the peak, the interior minimum within
    ``[0, min(lambda_h2, edge)]`` and the value at the domain edge (NaN when the
    available ``lambda_h2`` cannot reach it). ``interior_gain`` is the honest,
    non-degenerate multiplier; ``domain_edge_gain`` is the loophole and is
    reported only for transparency.
    """
    base = lambda_eff(Lambda, E_gap)
    d_max = float(lambda_h2_value)
    edge_d = max(0.0, (2.0 * Lambda - E_gap) / 3.0)

    peak_d = min(d_max, max(0.0, (2.0 * Lambda - E_gap) / 6.0))
    peak_val = collapse_lambda_eff(Lambda, E_gap, peak_d)

    lo = min(d_max, edge_d)
    best_d, best_val = 0.0, base
    for i in range(samples):
        d = lo * i / (samples - 1)
        val = collapse_lambda_eff(Lambda, E_gap, d)
        if not math.isnan(val) and val < best_val:
            best_d, best_val = d, val
    edge_val = (
        collapse_lambda_eff(Lambda, E_gap, edge_d * (1.0 - 1e-9))
        if edge_d <= d_max and edge_d > 0
        else float("nan")
    )
    return {
        "lambda_eff_base": base,
        "Lambda": float(Lambda),
        "E_gap": float(E_gap),
        "lambda_h2": d_max,
        "domain_edge_collapse": edge_d,
        "collapse_at_peak": peak_d,
        "lambda_eff_at_peak": peak_val,
        "collapse_at_interior_min": best_d,
        "lambda_eff_interior_min": best_val,
        "interior_gain": (base / best_val) if best_val > 0 else float("nan"),
        "lambda_eff_at_domain_edge": edge_val,
        "domain_edge_gain": (base / edge_val) if edge_val and not math.isnan(edge_val) else float("nan"),
        "min_lambda_eff_at_floors": MIN_LAMBDA_EFF_AT_FLOORS,
    }


__all__ = [
    "CollapseResult",
    "FLOOR_E_GAP",
    "FLOOR_LAMBDA",
    "MIN_LAMBDA_EFF_AT_FLOORS",
    "collapse_W",
    "collapse_headroom",
    "collapse_lambda_eff",
    "gauge_permutation",
    "lambda_eff",
    "lambda_h2",
    "lambda_h2_floor",
    "lambda_h2_l2_bound",
    "per_column_terms",
]
