"""Tests for the dfthcsos one-norm algebra (collapse, gauge limit, headroom)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from vqcc import dfth_lambda as dl


def _toy(R: int = 3, B: int = 8, N: int = 8, C: int = 3, seed: int = 0):
    rng = np.random.default_rng(seed)
    u = rng.standard_normal((R, B, N))
    w = rng.standard_normal((R, B, C)) * 0.1
    W = rng.standard_normal((R, C))
    return u, w, W


def test_lambda_h2_matches_official_formula() -> None:
    rng = np.random.default_rng(7)
    w = rng.standard_normal((4, 9, 5))
    W = rng.standard_normal((4, 5))
    l1 = np.abs(w).sum(axis=1)
    w_b = W + w.sum(axis=1)
    expected = 0.25 * float(np.sum((l1 + np.abs(w_b)) ** 2))
    assert dl.lambda_h2(w, W) == pytest.approx(expected)


def test_collapse_attains_the_exact_floor() -> None:
    _, w, W = _toy()
    res = dl.collapse_W(w, W, delta=np.zeros_like(W))
    floor = dl.lambda_h2_floor(w)
    assert res.lambda_h2_after == pytest.approx(floor)
    assert res.lambda_h2_before > floor
    assert np.allclose(dl.per_column_terms(res.w, res.W)["w_b"], 0.0, atol=1e-12)


def test_collapse_is_the_minimum_over_random_W() -> None:
    """No W can beat the collapse (Theorem 1)."""
    rng = np.random.default_rng(3)
    _, w, W = _toy()
    floor = dl.lambda_h2_floor(w)
    best = min(dl.lambda_h2(w, W + rng.standard_normal(W.shape) * s) for s in (0.1, 1, 10, 100))
    assert floor <= best + 1e-12


def test_l2_bound_is_below_lambda_h2() -> None:
    """``1/4 sum |w|_2^2 <= lambda_h2`` for any W: the l1 ball cannot be emptied by gauge."""
    rng = np.random.default_rng(4)
    _, w, W = _toy()
    bound = dl.lambda_h2_l2_bound(w)
    for _ in range(5):
        Wr = rng.standard_normal(W.shape) * 0.5
        assert bound <= dl.lambda_h2(w, Wr) + 1e-12


def test_delta_controls_residual_one_norm() -> None:
    _, w, W = _toy()
    small = dl.collapse_W(w, W, delta_norm=0.01, seed=1)
    large = dl.collapse_W(w, W, delta_norm=1.0, seed=1)
    assert small.lambda_h2_after < large.lambda_h2_after
    assert small.delta_norm == pytest.approx(0.01)
    assert large.delta_norm == pytest.approx(1.0)
    assert large.lambda_h2_after >= dl.lambda_h2_floor(w)


def test_collapse_rejects_bad_shapes() -> None:
    _, w, W = _toy()
    with pytest.raises(ValueError):
        dl.collapse_W(w, W, delta=np.zeros((2, 2)))
    with pytest.raises(ValueError):
        dl.collapse_W(w[0], W)


def test_e_sos_shift_accounting() -> None:
    """``E_SOS' - E_SOS = 1/2(sum W'^2 - sum W^2) - (lambda_h2' - lambda_h2)``."""
    _, w, W = _toy()
    res = dl.collapse_W(w, W, delta_norm=0.3, seed=2)
    expected = 0.5 * (float(np.sum(res.W**2)) - float(np.sum(W**2))) - (
        res.lambda_h2_after - res.lambda_h2_before
    )
    assert res.e_sos_shift == pytest.approx(expected)


def test_gauge_permutation_preserves_x() -> None:
    u, w, _ = _toy(R=2, B=6, N=6, C=2, seed=5)
    perm = np.array([3, 0, 5, 1, 4, 2])
    u2, w2 = dl.gauge_permutation(u, w, perm)

    def x_of(uu, ww, col=0):
        nn = np.linalg.norm(uu, axis=2)
        out = 0.0
        for t in range(uu.shape[0]):
            for b in range(uu.shape[1]):
                out = out + ww[t, b, col] * np.outer(uu[t, b], uu[t, b]) / nn[t, b] ** 2
        return out

    assert np.allclose(x_of(u, w), x_of(u2, w2), atol=1e-12)
    # the multiset of each column is untouched, so no gauge can improve the one-norm
    assert np.allclose(np.sort(w2, axis=1), np.sort(w, axis=1))
    assert np.allclose(np.linalg.norm(w2, ord=1, axis=1), np.linalg.norm(w, ord=1, axis=1))


def test_gauge_permutation_rejects_non_permutation() -> None:
    u, w, _ = _toy(B=4)
    with pytest.raises(ValueError):
        dl.gauge_permutation(u, w, np.array([0, 1, 1, 2]))


def test_lambda_eff_formula_and_domain() -> None:
    assert dl.lambda_eff(49.0, 3.914898) == pytest.approx(
        math.sqrt(3.914898 * (2 * 49.0 - 3.914898))
    )
    assert math.isnan(dl.lambda_eff(10.0, 25.0))
    assert math.isnan(dl.lambda_eff(10.0, 0.0))
    assert dl.lambda_eff(50.0, 99.0) < dl.lambda_eff(50.0, 50.0)


def test_min_lambda_eff_at_floors() -> None:
    assert dl.MIN_LAMBDA_EFF_AT_FLOORS == pytest.approx(19.19201859236271, abs=1e-12)


def test_collapse_path_is_a_downward_parabola() -> None:
    """``lambda_eff(d)^2 = (E_gap + d)(2L - E_gap - 3d)``; zero at the domain edge."""
    L, G = 245.05, 4.5222
    edge = (2 * L - G) / 3
    for d in (0.0, 1.0, 10.0, 50.0):
        assert dl.collapse_lambda_eff(L, G, d) ** 2 == pytest.approx((G + d) * (2 * L - G - 3 * d))
    assert dl.collapse_lambda_eff(L, G, edge * (1 - 1e-9)) < 0.05
    # the peak sits at a sixth of the edge
    peak = (2 * L - G) / 6
    assert dl.collapse_lambda_eff(L, G, peak) > dl.collapse_lambda_eff(L, G, 0.0)


def test_collapse_headroom_directions() -> None:
    out = dl.collapse_headroom(Lambda=245.05, E_gap=4.5222, lambda_h2_value=196.0)
    assert out["lambda_eff_at_peak"] > out["lambda_eff_base"]
    assert out["lambda_eff_interior_min"] < out["lambda_eff_base"] / 10
    assert out["interior_gain"] > 10.0
    assert out["collapse_at_interior_min"] <= out["domain_edge_collapse"]
    assert out["min_lambda_eff_at_floors"] == pytest.approx(dl.MIN_LAMBDA_EFF_AT_FLOORS)


def test_collapse_headroom_reports_domain_edge_loophole() -> None:
    out = dl.collapse_headroom(Lambda=245.05, E_gap=4.5222, lambda_h2_value=196.0)
    assert out["lambda_eff_at_domain_edge"] < 0.05
    assert out["domain_edge_collapse"] == pytest.approx((2 * 245.05 - 4.5222) / 3, rel=1e-6)


def test_collapse_headroom_with_small_budget() -> None:
    out = dl.collapse_headroom(Lambda=60.0, E_gap=5.0, lambda_h2_value=1.0)
    assert math.isfinite(out["lambda_eff_interior_min"])
    assert math.isnan(out["lambda_eff_at_domain_edge"])
    assert out["lambda_eff_at_peak"] > out["lambda_eff_base"]
