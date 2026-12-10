"""Tests for the corrected `dfthcsos` loader-layout frontier."""

from __future__ import annotations

import pytest

from vqcc import loader_frontier as lf


def test_calibration_reproduces_the_official_measurement() -> None:
    report = lf.calibration()
    assert report["matches"] is True
    assert report["layout"]["T_total"] == 12870
    assert report["layout"]["Q_total"] == 405
    assert report["layout"]["T_times_Q"] == 5212350


def test_frontier_prices_brot_monotonically() -> None:
    rows = lf.frontier(brot_values=(7, 6, 5, 4))
    assert [row["brot"] for row in rows] == [4, 5, 6, 7]  # sorted by cost
    costs = [row["cost"] for row in rows]
    assert costs == sorted(costs)
    shipped = next(row for row in rows if row["brot"] == 7)
    # the shipped layout must reproduce the measured frontier cost + GM
    assert shipped["cost"] == pytest.approx(lf.FRONTIER_COSTS["dfthcsos"], rel=1e-5)
    assert shipped["gm_if_only"] == pytest.approx(lf.gm(lf.FRONTIER_COSTS), abs=1e-4)
    # Coarser words are worth real GM, but never enough on their own for the active target.
    assert 34.0 < rows[0]["gm_if_only"] < 35.66331


def test_reachability_is_honest_about_what_clears_the_target() -> None:
    report = lf.reachability()
    assert report["cost_reduction_needed_pct"] == pytest.approx(16.185, abs=0.01)
    # No single lever reaches the active 35.66331 target (that is the whole finding).
    assert not any(row["clears_target"] for row in report["single_levers"])
    clearing = [row for row in report["combinations"] if row["clears_target"]]
    assert clearing, "at least one pair of levers must close the gap on paper"
    for row in clearing:
        assert row["gm"] > 35.66331


def test_render_markdown_contains_the_price_table() -> None:
    report = lf.reachability()
    report["calibration"] = lf.calibration()
    report["price_table"] = lf.frontier()
    text = lf.render_markdown(report)
    assert "calibration reproduces the official frontier: `True`" in text
    assert "| 7 | 5 | 12870 | 405 |" in text
    assert "arithmetic on the official cost model" in text
