"""Tests for :mod:`vqcc.evidence` (measured-evidence ledger).

The ledger exists to stop the repository from making claims that no
``verification_summary.json`` supports, so the tests pin exactly that property:
unmeasured stays ``null``, measured costs are reproduced to the last digit, and
the lever budget is derived from the measured baseline rather than a constant.
"""

from __future__ import annotations

import json
import math

import pytest

from vqcc import REF_COST
from vqcc.evidence import (
    TASKS,
    best_per_task,
    build_ledger,
    extract_observations,
    gm_from_costs,
    lever_budget,
    render_markdown,
)
from vqcc.score_model import dqi_cost, invsqrt_cost, dfthcsos_cost, gm_score


def _task_block(task: str, cost: float, **fields) -> dict:
    block = {"task": task, "status": "PASS", "cost": cost, "ratio": REF_COST[task] / cost}
    block.update(fields)
    return block


def _summary(**per_salt) -> dict:
    return {
        "generated_at_utc": "2026-12-08T00:00:00Z",
        "salts_tested": list(per_salt),
        "salt_details": per_salt,
        "all_salts_pass": True,
        "worst_salt_gm_score": 0.0,
    }


def test_extract_observations_reads_every_salt_and_task() -> None:
    summary = _summary(
        **{
            "": {
                "invsqrt": _task_block("invsqrt", 60127.0, num_qubits=36, toffoli_count=1433.0),
                "dqi": _task_block("dqi", 3.05e11, num_qubits=900, toffoli_count=316115.0),
                "dfthcsos": _task_block("dfthcsos", 2.44e8, num_qubits=405),
            },
            "private-1": {
                "invsqrt": _task_block("invsqrt", 60128.0, num_qubits=36),
                "dqi": _task_block("dqi", 3.06e11, num_qubits=900),
                "dfthcsos": _task_block("dfthcsos", 2.45e8, num_qubits=405),
            },
        }
    )
    obs = extract_observations(summary, source="unit")
    assert len(obs) == 6
    assert {o.salt for o in obs} == {"", "private-1"}
    assert all(o.ok for o in obs)
    best = best_per_task(obs)
    assert best["invsqrt"].cost == 60127.0
    assert best["dqi"].cost == 3.05e11
    assert best["invsqrt"].fields["num_qubits"] == 36


def test_failed_task_is_never_selected_as_best() -> None:
    summary = _summary(
        **{
            "": {
                "invsqrt": _task_block("invsqrt", 100.0),
                "dqi": {"task": "dqi", "status": "FAIL", "cost": None, "error": "boom"},
                "dfthcsos": _task_block("dfthcsos", 2.0e8),
            }
        }
    )
    ledger = build_ledger([("unit", summary)], target=35.49916)
    assert ledger["chosen"]["dqi"] is None
    assert any("dqi" in m for m in ledger["missing"])
    assert ledger["ledger"]["all_tasks_measured"] is False
    assert ledger["ledger"]["measured_gm"] is None


def test_measured_gm_matches_score_model() -> None:
    costs = {
        "invsqrt": invsqrt_cost(
            num_qubits=36, toffoli_count=1433.2505200833618, t_count=4.499895876616269,
            rotation_count=33.0, min_margin_units=58803290,
        ),
        "dqi": dqi_cost(num_qubits=900, toffoli_count=316115.873359375, errors=0),
        "dfthcsos": dfthcsos_cost(lambda_eff=46.861527858019585, t_total=12870.0, q_total=405.0),
    }
    assert gm_from_costs(costs) == pytest.approx(gm_score(costs), rel=1e-12)
    ledger = build_ledger(
        [
            (
                "unit",
                _summary(
                    **{
                        "": {
                            "invsqrt": _task_block("invsqrt", costs["invsqrt"]),
                            "dqi": _task_block("dqi", costs["dqi"]),
                            "dfthcsos": _task_block("dfthcsos", costs["dfthcsos"]),
                        }
                    }
                ),
            )
        ],
        target=35.49916,
    )
    assert ledger["ledger"]["measured_gm"] == pytest.approx(gm_score(costs), rel=1e-12)


def test_lever_budget_is_derived_from_measured_baseline() -> None:
    # A baseline that is 2x better than the archived one needs a much smaller lever.
    costs = {
        "invsqrt": 60127.786384860774 / 2.0,
        "dqi": 305026837208.251 / 2.0,
        "dfthcsos": 244258991.93 / 2.0,
    }
    budget = lever_budget(costs, target=35.49916)
    assert budget["measured_gm"] == pytest.approx(33.62502 * 2.0, rel=1e-4)
    assert budget["per_task_cost_multiplier"] == pytest.approx(
        (33.62502 * 2.0) / 35.49916, rel=1e-6
    )
    # The single-task cut is three times the log-space work of an even split.
    assert budget["single_task_multiplier"] == pytest.approx(
        (budget["per_task_cost_multiplier"]) ** 3, rel=1e-12
    )
    for row in budget["rows"]:
        assert row["single_task_cost_target"] == pytest.approx(
            row["measured_cost"] * budget["single_task_multiplier"], rel=1e-12
        )


def test_render_markdown_reports_nulls_instead_of_estimates() -> None:
    ledger = build_ledger([], target=35.49916)
    md = render_markdown(ledger)
    assert "# Measured evidence ledger" in md
    assert "null" in md
    for task in TASKS:
        assert f"`{task}`" in md
    json.dumps(ledger)  # must stay JSON-serialisable


def test_cost_spread_counts_distinct_draws() -> None:
    summary = _summary(
        **{
            "": {
                "invsqrt": _task_block("invsqrt", 60127.0),
                "dqi": _task_block("dqi", 3.0500e11),
                "dfthcsos": _task_block("dfthcsos", 2.44e8),
            },
            "s1": {
                "invsqrt": _task_block("invsqrt", 60127.0),
                "dqi": _task_block("dqi", 3.0501e11),
                "dfthcsos": _task_block("dfthcsos", 2.44e8),
            },
            "s2": {
                "invsqrt": _task_block("invsqrt", 60127.0),
                "dqi": _task_block("dqi", 3.0501e11),
                "dfthcsos": _task_block("dfthcsos", 2.44e8),
            },
        }
    )
    ledger = build_ledger([("unit", summary)], target=35.49916)
    assert ledger["cost_spread"]["invsqrt"]["distinct"] == 1
    assert ledger["cost_spread"]["dqi"]["distinct"] == 2
    assert ledger["cost_spread"]["dqi"]["min"] == 3.05e11
    assert math.isclose(ledger["cost_spread"]["dqi"]["max"], 3.0501e11, rel_tol=1e-12)


def test_regression_detection_flags_a_10x_worse_published_archive() -> None:
    """One candidate release shipped the 3.36e9 dfthcsos baseline, not the frontier.

    The ledger must surface such a published regression instead of silently
    letting a later "best archive" selection reuse it.
    """
    good = _summary(
        **{
            "": {
                "invsqrt": _task_block("invsqrt", 60127.7),
                "dqi": _task_block("dqi", 3.05027e11),
                "dfthcsos": _task_block("dfthcsos", 2.44259e8),
            }
        }
    )
    bad = _summary(
        **{
            "": {
                "invsqrt": _task_block("invsqrt", 60127.7),
                "dqi": _task_block("dqi", 3.05027e11),
                "dfthcsos": _task_block("dfthcsos", 3.30661e9),
            }
        }
    )
    ledger = build_ledger([("release:good", good), ("release:bad", bad)], target=35.49916)
    regs = {r["task"]: r for r in ledger["regressions"]}
    assert set(regs) == {"dfthcsos"}
    assert regs["dfthcsos"]["ratio"] == pytest.approx(3.30661e9 / 2.44259e8, rel=1e-6)
    assert regs["dfthcsos"]["worst_source"] == "release:bad"
    # The best archive still wins the ledger, and its GM is the frontier one.
    assert ledger["chosen"]["dfthcsos"]["cost"] == 2.44259e8
    md = render_markdown(ledger)
    assert "Measured regressions" in md


def test_manifest_provenance_does_not_repeat_the_declared_filter() -> None:
    from vqcc.evidence import manifest_provenance

    prov = manifest_provenance("analysis/top10_manifest.json")
    if not prov.get("present"):
        pytest.skip("manifest not checked out")
    # The client cannot pass excludeNonAccessedDatasources to the kernels API, so the
    # ledger must never assert the filter was applied.
    assert prov["claimed_score_is_heuristic"] is True
    assert "excludeNonAccessedDatasources" in prov["note"]
