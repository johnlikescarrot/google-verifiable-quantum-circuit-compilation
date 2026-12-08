"""Unit tests for `vqcc.frontier_probe` (pure algebra; no competition binaries)."""

from __future__ import annotations

import math

import pytest

from vqcc import REF_COST
from vqcc.frontier_probe import (
    E_GAP_FLOOR,
    INCUMBENT_RATIOS,
    lambda_eff_gradients,
    required_gap_for,
    required_lambda_for,
    targets_for_gm,
)

FRONTIER_LAMBDA_EFF = 46.861527858019585


def test_lambda_eff_gradients_match_finite_differences():
    lam, gap = 282.42488304144194, E_GAP_FLOOR
    g = lambda_eff_gradients(lam, gap)
    h = 1e-6
    num_l = (
        math.sqrt(gap * (2.0 * (lam + h) - gap)) - math.sqrt(gap * (2.0 * (lam - h) - gap))
    ) / (2 * h)
    num_e = (
        math.sqrt((gap + h) * (2.0 * lam - gap - h))
        - math.sqrt((gap - h) * (2.0 * lam - gap + h))
    ) / (2 * h)
    assert g["dL"] == pytest.approx(num_l, rel=1e-6)
    assert g["dE"] == pytest.approx(num_e, rel=1e-6)


def test_lambda_eff_is_maximised_in_gap_at_gap_equals_lambda():
    lam = 100.0
    at_half = math.sqrt(0.5 * lam * (2 * lam - 0.5 * lam))
    at_lam = math.sqrt(lam * (2 * lam - lam))
    assert at_lam > at_half
    assert lambda_eff_gradients(lam, lam)["dE"] == pytest.approx(0.0)


def test_frontier_lambda_is_far_above_its_floor():
    """The frontier archive cannot sit at `Lambda ~ 49`: that would contradict `lambda_eff`.

    `lambda_eff = sqrt(E_gap (2 Lambda - E_gap))` with `E_gap` at its `3.914898`
    floor forces `Lambda ~ 282.4`. Any document claiming `Lambda ~ 49` alongside
    `lambda_eff ~ 46.86` is internally inconsistent.
    """
    lam = required_lambda_for(FRONTIER_LAMBDA_EFF, E_GAP_FLOOR)
    assert lam == pytest.approx(282.42488304144194, rel=1e-9)
    assert lam > 5.0 * 49.0
    # and the pair really reproduces the reported score factor
    assert math.sqrt(E_GAP_FLOOR * (2.0 * lam - E_GAP_FLOOR)) == pytest.approx(
        FRONTIER_LAMBDA_EFF, rel=1e-12
    )
    # a floor-sitting Lambda would be nowhere near the frontier cost factor
    assert math.sqrt(E_GAP_FLOOR * (2.0 * 49.0 - E_GAP_FLOOR)) == pytest.approx(
        19.192, abs=1e-3
    )


def test_required_lambda_for_round_trips():
    for target in (10.0, 30.0, 46.8615, 60.0):
        lam = required_lambda_for(target, E_GAP_FLOOR)
        assert math.sqrt(E_GAP_FLOOR * (2.0 * lam - E_GAP_FLOOR)) == pytest.approx(
            target, rel=1e-12
        )


def test_required_gap_roots_round_trip():
    lam, target = 282.42488304144194, 30.0
    roots = required_gap_for(target, lam)
    assert roots is not None
    for root in roots:
        assert 0.0 < root < 2.0 * lam
        assert math.sqrt(root * (2.0 * lam - root)) == pytest.approx(target, rel=1e-12)
    # target above the maximum of lambda_eff has no solution
    assert required_gap_for(lam * 1.01, lam) is None


def test_targets_for_gm_reproduce_the_incumbent_score():
    t = targets_for_gm(35.60678)
    assert t["current_gm"] == pytest.approx(33.625009865, abs=1e-6)
    assert t["required_product_gain"] == pytest.approx(1.1874377, rel=1e-5)
    # a single benchmark carrying the whole gain needs this much more ratio
    assert t["single_benchmark_ratio_needed"]["dfthcsos"] == pytest.approx(
        INCUMBENT_RATIOS["dfthcsos"] * t["required_product_gain"], rel=1e-12
    )


def test_record_needs_lambda_under_201():
    """With `E_gap` floored, `lambda_eff` scales as `sqrt(Lambda)`.

    Carrying the whole 35.60678 gain on `dfthcsos` therefore needs
    `Lambda` to fall from ~282.4 to below ~200.3 (-29%), while the acceptance
    floor is only 49.0 -- i.e. `Lambda`, not `E_gap`, is the live constraint.
    """
    targets = targets_for_gm(35.60678)
    needed_ratio = targets["single_benchmark_ratio_needed"]["dfthcsos"]
    incumbent_cost = REF_COST["dfthcsos"] / INCUMBENT_RATIOS["dfthcsos"]
    current_lambda_eff = 46.861527858019585
    loader_cost = incumbent_cost / current_lambda_eff
    needed_lambda_eff = (REF_COST["dfthcsos"] / needed_ratio) / loader_cost
    needed_lambda = required_lambda_for(needed_lambda_eff, E_GAP_FLOOR)
    assert needed_lambda_eff == pytest.approx(39.46, abs=0.02)
    assert needed_lambda == pytest.approx(200.87, abs=0.05)
    assert needed_lambda < 282.42488304144194
