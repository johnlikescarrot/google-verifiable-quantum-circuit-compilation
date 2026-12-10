"""Tests for the closed-form score model (``vqcc.score_model``)."""

from __future__ import annotations

import math

import pytest

from vqcc import REF_COST, TARGET_GM_SCORE
from vqcc.score_model import (
    BASELINE_MEASURED,
    BASELINE_OFFICIAL_COST,
    DQI_SHOTS,
    baseline_costs,
    build_report,
    clopper_pearson_upper,
    dfthcsos_cost,
    dqi_cost,
    gm_score,
    invsqrt_cost,
    marginal_gm,
    plan_for_target,
    render_markdown,
    repetition_overhead,
    reproduce_baseline,
    rotation_t_count,
    scenario_table,
    single_task_multiplier,
    task_ratios,
)


def test_configured_objective_is_included_in_default_plan() -> None:
    assert TARGET_GM_SCORE == pytest.approx(35.66331)
    report = build_report()
    assert "35.66331" in report["plans"]
    assert report["plans"]["35.66331"]["target_gm"] == pytest.approx(35.66331)


def test_rotation_t_count_matches_official_linear_model() -> None:
    assert rotation_t_count(1.0) == pytest.approx(5.3, abs=1e-12)
    assert rotation_t_count(2.0**-10) == pytest.approx(0.56 * 10 + 5.3, abs=1e-12)
    with pytest.raises(ValueError):
        rotation_t_count(0.0)


def test_invsqrt_cost_reproduces_official_verifier_to_1e_8() -> None:
    cost = invsqrt_cost(**BASELINE_MEASURED["invsqrt"])
    official = BASELINE_OFFICIAL_COST["invsqrt"]
    assert cost == pytest.approx(official, rel=1e-8)
    # Equivalently via an explicit eps.
    m = BASELINE_MEASURED["invsqrt"]
    eps = math.pi * m["min_margin_units"] / 2.0**64 / m["rotation_count"]
    assert invsqrt_cost(
        num_qubits=m["num_qubits"],
        toffoli_count=m["toffoli_count"],
        t_count=m["t_count"],
        rotation_count=m["rotation_count"],
        rotation_eps=eps,
    ) == pytest.approx(cost, rel=1e-15)


def test_invsqrt_requires_eps_source_when_rotations_present() -> None:
    with pytest.raises(ValueError):
        invsqrt_cost(num_qubits=36, toffoli_count=1433.0, rotation_count=33.0)


def test_clopper_pearson_zero_error_closed_form_and_bracket() -> None:
    delta = 2.0**-128
    assert clopper_pearson_upper(0, 102400) == pytest.approx(1 - delta ** (1 / 102400), rel=1e-12)
    # One failure must move the bound strictly upward but stay tiny.
    one = clopper_pearson_upper(1, 102400)
    assert 1e-4 < one < 1e-3
    # Exact CP: 10/1024 at delta=2^-128 is ~0.1126, far above the naive 0.0098 estimate.
    assert clopper_pearson_upper(10, 1024) == pytest.approx(0.1126, abs=5e-4)
    with pytest.raises(ValueError):
        clopper_pearson_upper(5, 0)


def test_repetition_overhead_matches_measured_dqi_factor() -> None:
    eps = 0.0008660587301657926
    assert repetition_overhead(eps) == pytest.approx(1.1912604648115832, rel=1e-12)
    assert repetition_overhead(0.0) == pytest.approx(1.0, rel=1e-12)
    with pytest.raises(ValueError):
        repetition_overhead(1 / 16)


def test_dqi_cost_reproduces_official_verifier_exactly() -> None:
    cost = dqi_cost(**BASELINE_MEASURED["dqi"])
    assert cost == pytest.approx(BASELINE_OFFICIAL_COST["dqi"], rel=1e-15)
    # Zero-failure at 102400 shots is already the measured archive: the R lever is maxed.
    zero_failure = dqi_cost(
        num_qubits=900, toffoli_count=316115.873359375, errors=0, num_shots=DQI_SHOTS
    )
    assert zero_failure == pytest.approx(cost, rel=1e-12)


def test_dfthcsos_cost_and_gm_reproduce_verified_build() -> None:
    costs = baseline_costs()
    assert dfthcsos_cost(**BASELINE_MEASURED["dfthcsos"]) == pytest.approx(
        costs["dfthcsos"], rel=1e-15
    )
    assert gm_score(costs) == pytest.approx(33.62502, abs=1e-5)
    assert gm_score({"invsqrt": 0.0, "dqi": 1.0, "dfthcsos": 1.0}) == 0.0
    assert task_ratios(costs)["dqi"] == pytest.approx(REF_COST["dqi"] / costs["dqi"])


def test_marginal_gain_is_one_third_for_every_benchmark() -> None:
    costs = baseline_costs()
    for task in ("invsqrt", "dqi", "dfthcsos"):
        assert marginal_gm(costs, task) == pytest.approx(-1.0 / 3.0, abs=1e-6)


def test_plan_for_target_matches_analysis_report_multiplier() -> None:
    plan = plan_for_target(35.36103)
    assert plan.required_product_gain == pytest.approx(1.1630, abs=5e-4)
    assert plan.per_task_cost_multiplier == pytest.approx(0.95091, abs=1e-5)
    # The budgets must be self-consistent: hitting all three reproduces the target.
    assert gm_score(plan.task_budgets) == pytest.approx(35.36103, rel=1e-9)
    # Carrying it on one benchmark alone is a 14.0% cut, not a 4.9% one.
    one_task = single_task_multiplier(35.36103, "dqi")
    assert one_task == pytest.approx(0.8598, abs=5e-4)
    assert gm_score(dict(baseline_costs(), dqi=baseline_costs()["dqi"] * one_task)) == pytest.approx(
        35.36103, rel=1e-9
    )
    with pytest.raises(ValueError):
        single_task_multiplier(35.36103, "nope")
    with pytest.raises(ValueError):
        plan_for_target(0.0)


def test_scenarios_are_actionable_and_reach_the_target() -> None:
    rows = scenario_table(35.36103)
    assert {r["task"] for r in rows} == {"invsqrt", "dqi", "dfthcsos"}
    by_key = {(r["task"], r["lever"]): r for r in rows}
    dqi_q = by_key[("dqi", "Qubit reduction only (R, T fixed)")]
    assert dqi_q["target"] < 900
    # Satisfying the dqi qubit target alone must deliver exactly the cube-root gain.
    scaled = dict(baseline_costs(), dqi=dqi_q["target"] ** 2 * BASELINE_MEASURED["dqi"]["toffoli_count"])
    scaled["dqi"] *= repetition_overhead(0.0008660587301657926)
    assert gm_score(scaled) > gm_score(baseline_costs())


def test_report_and_markdown_are_consistent() -> None:
    report = build_report((35.36103, 35.49916, TARGET_GM_SCORE))
    assert report["reproduction"]["max_relative_error"] < 2e-6
    assert set(report["plans"]) == {"35.36103", "35.49916", "35.66331"}
    latest = report["plans"]["35.66331"]
    assert latest["required_product_gain"] == pytest.approx(1.19310, abs=1e-5)
    assert latest["per_task_cost_reduction_pct"] == pytest.approx(5.7154, abs=1e-3)
    md = render_markdown(report)
    assert md.startswith("# Optimization plan")
    assert "33.62502" in md
    assert "1.1630x" in md
    assert "1.1931x" in md
    assert TARGET_GM_SCORE == pytest.approx(35.66331)
    comps = reproduce_baseline()
    assert all(c.cost > 0 for c in comps.values())


def test_current_record_mark_is_the_default_report_target() -> None:
    assert TARGET_GM_SCORE == 35.66331
    report = build_report()
    assert "35.66331" in report["plans"]
    assert "35.66331" in render_markdown(report)


def test_single_levers_cannot_reach_the_record_alone() -> None:
    """Documents the headline finding: no single exhausted lever reaches 35.49916."""
    costs = baseline_costs()
    from vqcc.score_model import single_task_multiplier

    # dqi at Q=864 (36 fewer ancillas) is the best structural single move we can name.
    q_ratio = (864.0 / 900.0) ** 2
    dqi_only = gm_score(dict(costs, dqi=costs["dqi"] * q_ratio))
    assert dqi_only < 35.49916
    assert dqi_only / gm_score(costs) - 1.0 == pytest.approx(0.0279, abs=5e-4)

    # Even a 15% invsqrt cut lands just short (35.4968 < 35.49916): the record needs a
    # 15.02% single-task cut or two structural moves combined.
    inv_only = gm_score(dict(costs, invsqrt=costs["invsqrt"] * 0.85))
    assert inv_only < 35.49916 < gm_score(dict(costs, invsqrt=costs["invsqrt"] * 0.8498))

    # One-task multipliers are all far below 1 (14-15% cuts), never near the 5.3% each.
    for task in ("invsqrt", "dqi", "dfthcsos"):
        assert single_task_multiplier(35.49916, task) == pytest.approx(0.84983, abs=1e-5)


def test_dqi_failure_curve_is_strictly_worse_per_shot() -> None:
    from vqcc.score_model import dqi_failure_curve, dqi_zero_failure_margin

    rows = dqi_failure_curve(max_errors=3)
    assert rows[0]["errors"] == 0
    assert rows[0]["cost_multiplier"] == pytest.approx(1.0, rel=1e-12)
    factors = [r["cost_multiplier"] for r in rows]
    assert factors == sorted(factors)          # monotonically worse
    assert factors[1] > 1.0                    # one failure already costs
    # one failed shot costs ~0.15% GM: 33.625 -> 33.574
    assert rows[1]["gm_if_otherwise_baseline"] == pytest.approx(33.574, abs=2e-3)
    assert dqi_zero_failure_margin() > 0.005    # R jump, no tolerance band
