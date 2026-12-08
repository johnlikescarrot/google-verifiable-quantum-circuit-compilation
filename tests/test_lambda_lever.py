"""Tests for `vqcc.lambda_lever` (pure algebra/numerics; no competition binaries)."""

from __future__ import annotations

import math

import pytest

from vqcc.frontier_probe import E_GAP_FLOOR, required_lambda_for
from vqcc.lambda_lever import (
    FRONTIER_LAMBDA,
    FRONTIER_LAMBDA_EFF,
    LAMBDA_FLOOR,
    ceiling_from_lambda_only,
    error2_sensitivity,
    record_needs,
    verdict,
)


def test_frontier_lambda_is_consistent_with_measured_score_factor():
    assert FRONTIER_LAMBDA == pytest.approx(282.42488304144194, rel=1e-9)
    assert math.sqrt(E_GAP_FLOOR * (2 * FRONTIER_LAMBDA - E_GAP_FLOOR)) == pytest.approx(
        FRONTIER_LAMBDA_EFF, rel=1e-12
    )
    # the archive could not be sitting on the Lambda floor
    assert FRONTIER_LAMBDA > 5.0 * LAMBDA_FLOOR


def test_record_needs_a_28_9_percent_lambda_cut():
    info = record_needs(35.60678)
    assert info["needed_lambda"] == pytest.approx(200.869, abs=0.01)
    assert info["needed_lambda_reduction_pct"] == pytest.approx(28.85, abs=0.05)
    assert info["headroom_factor"] == pytest.approx(282.42488304144194 / 49.0, rel=1e-12)
    # the cut is smaller than the formal headroom, i.e. the lever is sufficient
    assert info["needed_lambda_reduction_pct"] < 100.0 * (1.0 - 49.0 / FRONTIER_LAMBDA)


def test_lambda_only_ceiling_would_comfortably_beat_the_record():
    ceiling = ceiling_from_lambda_only(35.60678)
    assert ceiling["lambda_eff_at_floor"] == pytest.approx(19.192, abs=1e-3)
    assert ceiling["gm_at_floor"] == pytest.approx(45.2787, abs=1e-3)
    assert ceiling["record_reachable_on_this_benchmark_alone"] is True
    # sanity: the ratio gain is exactly current/floor
    assert ceiling["dfthcsos_ratio_gain"] == pytest.approx(
        FRONTIER_LAMBDA_EFF / ceiling["lambda_eff_at_floor"], rel=1e-12
    )


def test_error2_sensitivity_is_far_above_the_available_headroom():
    sens = error2_sensitivity(trials=12, seed=3)
    assert sens["gate_headroom_relative"] == pytest.approx(5e-9, rel=0.2)
    # sign flips move the residual by whole percent, i.e. 7 orders of magnitude more
    assert sens["sign_flip_relative_change_median"] > 0.05
    assert sens["sign_flip_relative_change_median"] > 1e6 * sens["gate_headroom_relative"]


def test_verdict_is_internally_consistent():
    report = verdict(35.60678)
    assert report["lambda_arithmetic"]["needed_lambda"] < report["lambda_arithmetic"]["frontier_lambda"]
    assert report["record_needs_full_headroom"] is False
    assert "re-solve" in report["conclusion"] or "synthesis" in report["conclusion"]
