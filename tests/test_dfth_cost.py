"""Tests for the verifier-exact `dfthcsos` cost model."""

from __future__ import annotations

import math

import pytest

from vqcc import dfth_cost as dc


def test_qr_qi_match_reference_values() -> None:
    # Cross-checked against the official costs_prepare.SpinFreeData_V1 (see
    # test_heuristic_costs_match_official_module) for the two shapes that matter.
    assert dc.qr(1, 1) == (0, 1)
    assert dc.qi(1) == (0, 1)
    k, cost = dc.qi(69)
    assert k == 3 and cost == 16


def test_baseline_shape_matches_published_geometry() -> None:
    """The sample submission's shape (65, 60, 60, brot=16) is the published 93237/730."""
    model = dc.SpinFreeCosts(R=65, B=60, C=60, beta=16)
    assert model.outer_state_prep() == 846
    assert model.inner_state_prep() == 9461
    assert model.givens_rotations() == 4650
    assert model.heuristic_toffoli() == 14957
    pers, temp = model.heuristic_qubits()
    # official costs_prepare: outer (46, 370) + inner (44, 1087)
    assert (pers, temp) == (90, 1087)


def test_frontier_shape_reproduces_measured_heuristic_costs() -> None:
    """(9, 127, 45, brot=7) is the public frontier; 6422 heuristic Toffolis."""
    model = dc.SpinFreeCosts(R=9, B=127, C=45, beta=7)
    assert model.outer_state_prep() == 335
    assert model.inner_state_prep() == 4137
    assert model.givens_rotations() == 1950
    assert model.heuristic_toffoli() == 6422
    pers, temp = model.heuristic_qubits()
    assert (pers, temp) == (83, 287)


def test_word_registers_padding() -> None:
    assert dc.word_registers(7) == (11, 2)
    assert dc.word_registers(5) == (15, 0)
    assert dc.word_registers(16) == (5, 5)
    with pytest.raises(ValueError):
        dc.word_registers(0)


def test_total_costs_frontier_reproduces_T_total_and_Q_total() -> None:
    info = dc.total_costs(R=9, B=127, C=45, brot=7, angle_toffoli_per_pass=3224.0)
    # T_total = 2*3224 + 6422 = 12870 (repo measurement), Q_total with the cap is 83+77+max(287,41) = 447
    assert info["T_total"] == 12870
    assert info["persistent_qubits"] == 83 + 11 * 7
    assert info["Q_total"] == 447


def test_total_costs_uses_measured_angle_qubits_when_given() -> None:
    info = dc.total_costs(
        R=9, B=127, C=45, brot=7, angle_toffoli_per_pass=3224.0, angle_qubits=128
    )
    assert info["temporary_qubits"] == max(287, 128 - 10 - 77)
    info_small = dc.total_costs(
        R=9, B=127, C=45, brot=7, angle_toffoli_per_pass=3224.0, angle_qubits=100
    )
    assert info_small["Q_total"] <= info["Q_total"]


def test_score_ratio() -> None:
    out = dc.score(lambda_eff=46.86, T_total=12870, Q_total=405)
    assert out["ratio"] == pytest.approx(dc.REF_COST_DFTHCSOS / out["cost"])
    assert out["ratio"] == pytest.approx(13.74, abs=0.05)


def test_search_returns_sorted_feasible_candidates() -> None:
    rows = dc.search_configs(
        rank_r=[8, 9, 10],
        bases_b=list(range(110, 130)),
        ensemble_c=[36, 40, 44, 45, 50],
        brot_values=[5, 6, 7],
        top=10,
    )
    assert rows
    products = [row["T_times_Q"] for row in rows]
    assert products == sorted(products)
    for row in rows:
        assert dc.N_ORBITALS + row["R"] * row["B"] <= 2**10
        # Q_total is the *block-encoding* width (persistent + shared workspace) and
        # legitimately exceeds 128; only the ANGLE family is capped.
        assert row["Q_total"] > 0
        # J is the loader width (angle columns per ANGLE circuit), so the family
        # needs ceil(75 / J) circuits and each must fit the 128-qubit cap.
        assert row["J"] >= 1
        assert dc.math.ceil(dc.ANGLE_CIRCUITS_REQUIRED / row["J"]) >= 1
        assert 10 + row["J"] * row["brot"] + 4 <= dc.QUBIT_CAP


def test_smaller_brot_trades_word_registers_for_givens() -> None:
    """brot is a genuine knob: fewer Toffolis in the rotations, more word registers."""
    hi = dc.total_costs(R=9, B=127, C=45, brot=7, angle_toffoli_per_pass=3224.0)
    lo = dc.total_costs(R=9, B=127, C=45, brot=5, angle_toffoli_per_pass=3224.0)
    # brot=5 halves the Givens work (2*(N-1)*(2*5-1)) but needs 15 word registers
    # instead of 11 and costs 282 inner Toffolis, so the trade must be explicit.
    assert lo["T_total"] < hi["T_total"]
    assert lo["J"] > hi["J"]
    assert hi["T_total"] > 0 and lo["T_total"] > 0


def test_math_consistency_of_hand_computed_sum() -> None:
    model = dc.SpinFreeCosts(R=9, B=127, C=45, beta=7)
    assert (
        model.heuristic_toffoli()
        == model.outer_state_prep() + model.inner_state_prep() + model.givens_rotations()
    )
    assert model.givens_rotations() == 2 * (76 - 1) * (2 * 7 - 1)
    assert math.isfinite(model.heuristic_toffoli())


# --------------------------------------------------------------------------- #
# Loader-layout calibration (2026-12-09)
# --------------------------------------------------------------------------- #
def test_frontier_calibration_reproduces_the_official_measurement() -> None:
    """Feeding the shipped loader geometry must reproduce 12870 * 405 exactly.

    ``Q_total = 405`` (not ``447``) because the ANGLE workspace
    ``128 - 10 - 5*7 = 83`` is smaller than the inner state-prep temporary
    ``287``.  A model that derives ``J`` from ``brot`` instead of from the loader
    layout reports ``447`` here, which is a +10.4 % error on ``Q_total``.
    """
    info = dc.frontier_layout_from_measurement()
    assert info["J"] == 5
    assert info["T_total"] == 12870
    assert info["Q_total"] == dc.FRONTIER_MEASURED["Q_total"]
    assert info["T_times_Q"] == dc.FRONTIER_MEASURED["T_times_Q"]
    for key in ("T_total", "Q_total", "T_times_Q"):
        assert float(info[key]) == pytest.approx(float(dc.FRONTIER_MEASURED[key]))


def test_word_registers_uses_batch_size_when_supplied() -> None:
    assert dc.word_registers(7, batch_size=5) == (5, 5 * 7 - 75)
    assert dc.word_registers(4, batch_size=5) == (5, 20 - 75)
    # legacy derivation is retained only when the layout is unknown
    assert dc.word_registers(7) == (11, 2)
    with pytest.raises(ValueError):
        dc.word_registers(7, batch_size=0)


def test_loader_sweep_prices_brot_and_J_independently() -> None:
    rows = dc.loader_sweep(
        brot_values=(7, 6, 5, 4),
        batch_sizes=(3, 5),
        angle_toffoli_per_pass=3224.0,
    )
    assert rows
    products = [row["T_times_Q"] for row in rows]
    assert products == sorted(products)
    by_key = {(row["brot"], row["J"]): row for row in rows}
    # J moves Q_total by exactly brot qubits per column, with T_total fixed
    for brot in (7, 6, 5, 4):
        small, large = by_key[(brot, 3)], by_key[(brot, 5)]
        assert small["T_total"] == large["T_total"]
        assert large["Q_total"] - small["Q_total"] == 2 * brot
    # the incumbent layout is its own +0 % reference
    assert by_key[(7, 5)]["ratio_vs_frontier"] == pytest.approx(1.0)
    # coarser words cut the Givens term, so they are cheaper at fixed J
    assert by_key[(4, 5)]["T_total"] < by_key[(7, 5)]["T_total"]
    assert by_key[(4, 5)]["ratio_vs_frontier"] < 1.0


def test_search_configs_threads_batch_size() -> None:
    rows = dc.search_configs(
        rank_r=[9],
        bases_b=[60],
        ensemble_c=[45],
        brot_values=[7],
        batch_sizes=[5],
        top=4,
    )
    assert rows and all(row["J"] == 5 for row in rows)
