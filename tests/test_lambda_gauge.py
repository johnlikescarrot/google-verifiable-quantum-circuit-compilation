"""Unit tests for vqcc.lambda_gauge (pure algebra; no kickmix, no FCIDUMP)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from vqcc import REF_COST
from vqcc import lambda_gauge as lg


def test_frontier_gm_reproduces_the_measured_archive():
    gm = lg.gm_score(lg.FRONTIER_COSTS)
    assert gm == pytest.approx(33.62502, abs=2e-5)


def test_required_product_multiplier_matches_the_gap_arithmetic():
    report = lg.build_report(35.60678)
    assert report["required_cost_product_multiplier"] == pytest.approx(1.18744, abs=5e-5)


def test_lambda_split_sums_to_the_measured_one_norm():
    report = lg.build_report()
    split = report["lambda_split"]
    assert split["lambda_h1"] + split["lambda_h2"] == pytest.approx(282.424, abs=1e-3)
    assert split["Lambda_above_floor_x"] == pytest.approx(282.424 / 49.0, rel=1e-4)


def test_lambda_eff_matches_the_official_formula():
    assert lg.lambda_eff_at(282.42488304144194, 3.914898) == pytest.approx(46.8615, abs=1e-3)
    assert math.isnan(lg.lambda_eff_at(1.0, 3.914898))  # outside the domain


def test_collapse_upper_bound_is_short_of_the_record():
    """Zeroing lambda_h2 alone cannot reach 35.60678 — the module must say so."""
    report = lg.build_report(35.60678)
    collapse = report["collapse_only"]
    assert collapse["gm"] == pytest.approx(35.30031, abs=1e-4)
    assert collapse["beats_target"] is False
    assert collapse["shortfall_gm"] > 0.3


def test_required_lambda_h1_is_a_monotone_inverse():
    need = lg.required_lambda_h1(35.60678)
    assert 120.0 < need < 140.0
    at_need = lg.gm_for_lambda_split(need, lg.FRONTIER_LAMBDA_H2)
    assert at_need == pytest.approx(35.60678, abs=1e-4)
    assert lg.gm_for_lambda_split(need + 1.0, lg.FRONTIER_LAMBDA_H2) < 35.60678


def test_lever_table_marks_the_target_only_below_the_requirement():
    rows = lg.lambda_lever_table([200.0, 140.0, 120.0])
    assert [r["beats_target"] for r in rows] == [False, False, True]
    assert rows[0]["dfthcsos_cost"] > rows[-1]["dfthcsos_cost"]


def _toy_problem(seed: int = 0, n: int = 4, R: int = 2, B: int = 3, C: int = 2):
    """A tiny, self-consistent DF-THC problem (no FCIDUMP, no kickmix)."""
    rng = np.random.default_rng(seed)
    u = np.linalg.qr(rng.normal(size=(n, n)))[0]
    u_rows = np.vstack([u, rng.normal(size=(R * B, n))])
    oei = rng.normal(size=(n, n)) * 0.1
    tei = rng.normal(size=(n, n, n, n)) * 0.01
    tei = 0.5 * (tei + tei.transpose(2, 3, 0, 1))
    s = np.eye(n)
    w = rng.normal(size=(R, B, C)) * 0.1
    return dict(
        u_rows=u_rows, w=w, oei=oei, tei=tei, s_overlap=s,
        electrons=2, beta_1=0.1, ecore=-1.0, energy_upper=-10.0,
    )


def test_rotate_orbitals_transforms_2_and_4_index_tensors():
    rng = np.random.default_rng(0)
    n = 4
    o = lg._rotation(n, 0, 1, 0.3)
    tei = rng.normal(size=(n, n, n, n))
    tei = 0.5 * (tei + tei.transpose(2, 3, 0, 1))
    rot = lg.rotate_orbitals(tei, 4, o)
    assert rot.shape == tei.shape
    # an orthogonal rotation preserves the Frobenius norm
    assert np.linalg.norm(rot) == pytest.approx(np.linalg.norm(tei), rel=1e-10)
    assert lg.rotate_orbitals(np.eye(n), 2, o).shape == (n, n)


def test_rotation_is_orthogonal_so_the_spectrum_is_invariant():
    o = lg._rotation(5, 1, 3, 0.37)
    assert np.allclose(o @ o.T, np.eye(5), atol=1e-12)
    assert np.linalg.det(o) == pytest.approx(1.0)


def test_error2_moves_under_the_orbital_gauge():
    """The probe must actually measure the gauge: theta = 0 and theta != 0 must differ."""
    problem = _toy_problem()
    rows = lg.error2_under_orbital_rotation(thetas=(0.0, 0.2), **problem)
    assert [r["theta_rad"] for r in rows] == [0.0, 0.2]
    assert all(math.isfinite(r["error_2"]) for r in rows)
    assert rows[0]["error_2"] != rows[1]["error_2"]
    assert all(r["spectrum_invariant"] for r in rows)


def test_spectrum_metrics_are_exactly_invariant_under_the_gauge():
    """The whole point: an orthogonal re-gauge cannot move Lambda or E_gap."""
    from vqcc.optimizers.dfthcsos_opt import DFTHCModel

    problem = _toy_problem(seed=2)
    n = problem["u_rows"].shape[1]
    measured = []
    for theta in (0.0, 0.05, -0.05, 0.2):
        o = lg._rotation(n, 0, 1, theta)
        model = DFTHCModel(
            u_all=problem["u_rows"],
            w_shape=problem["w"].shape,
            S=lg.rotate_orbitals(problem["s_overlap"], 2, o),
            beta_1=problem["beta_1"],
            oei=lg.rotate_orbitals(problem["oei"], 2, o),
            tei=lg.rotate_orbitals(problem["tei"], 4, o),
            electrons=problem["electrons"],
            ecore=problem["ecore"],
            energy_upper=problem["energy_upper"],
        )
        ev = model.evaluate(
            problem["w"], np.zeros((problem["w"].shape[0], problem["w"].shape[2]))
        )
        measured.append((ev["Lambda"], ev["E_gap"]))
    base = measured[0]
    for lam, gap in measured[1:]:
        assert lam == pytest.approx(base[0], rel=1e-12)
        assert gap == pytest.approx(base[1], rel=1e-12)


def test_max_safe_rotation_reports_a_budget():
    problem = _toy_problem(seed=3)
    out = lg.max_safe_rotation(**problem, step=0.05, limit=0.3)
    assert 0.0 <= out["max_safe_theta_rad"] <= 0.3
    assert out["error_2_gate"] == 0.020
    assert out["spectrum_invariant"] is True


def test_report_renders_and_states_the_claim_boundary():
    md = lg.render_markdown(lg.build_report(35.60678))
    assert "# Where `Lambda` lives" in md
    assert "35.60678" in md
    assert "not a score claim" in md
