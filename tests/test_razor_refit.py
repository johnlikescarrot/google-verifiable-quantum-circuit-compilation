"""Unit tests for vqcc.razor_refit (directions + gate screening; no FCIDUMP)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from vqcc import razor_refit as rr


def _toy_model(seed: int = 0, n: int = 4, R: int = 2, B: int = 3, C: int = 2):
    """A tiny DF-THC model whose metrics respond to W (no bundle needed)."""
    from vqcc.optimizers.dfthcsos_opt import DFTHCModel

    rng = np.random.default_rng(seed)
    u = np.linalg.qr(rng.normal(size=(n, n)))[0]
    u_all = np.vstack([u, rng.normal(size=(R * B, n))])
    oei = rng.normal(size=(n, n)) * 0.1
    tei = rng.normal(size=(n, n, n, n)) * 0.01
    tei = 0.5 * (tei + tei.transpose(2, 3, 0, 1))
    model = DFTHCModel(
        u_all=u_all,
        w_shape=(R, B, C),
        S=np.eye(n),
        beta_1=0.1,
        oei=oei,
        tei=tei,
        electrons=2,
        ecore=-1.0,
        energy_upper=-10.0,
    )
    return model, rng.normal(size=(R, B, C)) * 0.1, rng.normal(size=(R, C)) * 0.1


def test_directions_are_unit_norm_and_diverse():
    model, w, h2 = _toy_model()
    dirs = rr.w_directions(w, h2, max_directions=8)
    assert 4 <= len(dirs) <= 8
    for d in dirs:
        assert d["direction"].shape == (w.size,)
        assert np.linalg.norm(d["direction"]) == pytest.approx(1.0, abs=1e-9)
    labels = {d["label"] for d in dirs}
    assert "shrink_all" in labels


def test_follow_h2_modes_have_the_documented_shapes():
    w = np.ones((2, 3, 2))
    h2 = np.full((2, 2), 0.5)
    w_new = 0.5 * w
    assert rr.follow_h2(w, h2, w_new, "hold").shape == h2.shape
    assert np.allclose(rr.follow_h2(w, h2, w_new, "hold"), h2)
    match = rr.follow_h2(w, h2, w_new, "match")
    # column sums halve, so H2_I follows them down by the same amount
    assert np.allclose(match, h2 - 0.5 * w.sum(axis=1))
    colsum = rr.follow_h2(w, h2, w_new, "colsum")
    assert np.allclose(colsum, w_new.sum(axis=1))
    with pytest.raises(ValueError):
        rr.follow_h2(w, h2, w_new, "nonsense")


def test_passes_gates_applies_the_official_walls():
    ok = {"error_1": 0.019, "error_2": 0.019, "E_gap": 3.92, "Lambda": 60.0}
    assert rr.passes(ok)["all_ok"] is True
    bad_e1 = dict(ok, error_1=0.0201)
    assert rr.passes(bad_e1)["error_1_ok"] is False
    bad_gap = dict(ok, E_gap=3.914898)
    assert rr.passes(bad_gap)["E_gap_ok"] is False
    bad_lambda = dict(ok, Lambda=49.0)
    assert rr.passes(bad_lambda)["Lambda_ok"] is False


def test_refit_along_records_every_step_and_mode():
    model, w, h2 = _toy_model()
    model.w = w
    model.h2_i = h2
    direction = -w.reshape(-1) / np.linalg.norm(w)
    out = rr.refit_along(
        model, direction=direction, steps=(0.0, 0.5, 1.0), h2_modes=("hold", "colsum"), label="test"
    )
    assert out["label"] == "test"
    assert len(out["rows"]) <= 6
    for row in out["rows"]:
        assert math.isfinite(row["Lambda"])
        assert set(row["gates"]) >= {"error_1_ok", "error_2_ok", "E_gap_ok", "Lambda_ok"}
    assert out["n_feasible"] == sum(1 for r in out["rows"] if r["all_ok"])


def test_razor_edge_refit_reports_blocking_gates_when_nothing_is_feasible():
    model, w, h2 = _toy_model(seed=5)
    model.w = w
    model.h2_i = h2
    report = rr.razor_edge_refit(model, max_directions=4, steps=(0.0, 0.1))
    assert report["n_directions"] >= 1
    assert "blocked_by" in report
    # a toy model has no reason to satisfy the real gates: every row must be accounted for
    assert report["blocked_by"]["total_rows"] >= 1
    assert set(report["blocked_by"]) >= {"error_1_ok", "error_2_ok", "E_gap_ok", "Lambda_ok", "domain"}
    if report["best"] is None:
        assert report["best_gain_factor"] is None
        body = rr.render_markdown(report)
        assert "blocked" in body.lower() or "failed" in body.lower()
    else:
        assert report["best_gain_factor"] > 0


def test_gm_helper_is_monotone_in_lambda_eff():
    a = rr._gm_for(46.8615)
    b = rr._gm_for(40.0)
    assert b > a
    assert a == pytest.approx(33.6250, abs=1e-3)
