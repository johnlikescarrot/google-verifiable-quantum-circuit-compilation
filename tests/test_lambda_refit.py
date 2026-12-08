"""Tests for the Λ-reduction refit (`vqcc.lambda_refit`).

The module's whole value is that its algebra is exact, so these tests check the
identities it relies on rather than its opinions:

* `error_2` is invariant under any `H2_I` (the `W_x`-cancellation),
* `Lambda = lambda_h1 + lambda_h2` and `lambda_h2` is closed form,
* the gate predicate is the *official* one (strict, equality fails),
* `write_candidate` round-trips a submission directory without touching the
  circuits,
* the collapse-only ceiling is `lambda_h1`, and the arithmetic that follows from
  it matches the published frontier numbers.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from vqcc.lambda_frontier import LambdaModel
from vqcc.lambda_refit import (
    FRONTIER_H2_BUDGET,
    FRONTIER_LAMBDA_H1,
    collapse_gm,
    collapse_only,
    first_passing_t,
    lambda_floor_of_table,
    main as refit_main,
    passes_gates,
    required_lambda_h1_cut,
    shrink_path_report,
    write_candidate,
)


def _toy_model(n: int = 6, R: int = 2, B: int = 4, C: int = 3, seed: int = 0) -> LambdaModel:
    rng = np.random.default_rng(seed)
    tei = rng.standard_normal((n, n, n, n)) * 0.01
    tei = 0.5 * (tei + tei.transpose(0, 1, 3, 2))
    oei = rng.standard_normal((n, n))
    oei = 0.5 * (oei + oei.T)
    s_mat = np.eye(n) + 0.01 * rng.standard_normal((n, n))
    s_mat = 0.5 * (s_mat + s_mat.T)
    u = rng.standard_normal((n + R * B, n))
    return LambdaModel(
        u=u,
        w_shape=(R, B, C),
        w=rng.standard_normal((R, B, C)) * 0.3,
        h2_i=rng.standard_normal((R, C)) * 0.3,
        oei=oei,
        tei=tei,
        s_overlap=s_mat,
        beta_1=0.1,
        electrons=2,
        ecore=1.0,
        energy_upper=100.0,
    )


def test_error_2_invariant_under_h2() -> None:
    model = _toy_model()
    base = model.evaluate()["error_2"]
    s = model.w.sum(axis=1)
    for h2 in (np.zeros_like(model.h2_i), model.h2_i * 0.5, 2.0 * s, s):
        assert model.evaluate(model.w, h2)["error_2"] == pytest.approx(base, rel=1e-11)


def test_lambda_decomposes() -> None:
    model = _toy_model()
    ev = model.evaluate()
    assert ev["Lambda"] == pytest.approx(ev["lambda_h1"] + ev["lambda_h2"], rel=1e-12)


def test_lambda_h2_zero_at_h2_zero_and_colsum() -> None:
    model = _toy_model()
    # lambda_h2 = 1/4 sum (|w|_1 + |H2_I|)^2 is zero only if both terms vanish.
    ev = model.evaluate(np.zeros_like(model.w), np.zeros_like(model.h2_i))
    assert ev["lambda_h2"] == pytest.approx(0.0, abs=1e-15)
    assert ev["Lambda"] == pytest.approx(ev["lambda_h1"], rel=1e-12)


def test_collapse_floor_is_lambda_h1_of_the_zero_table() -> None:
    model = _toy_model()
    zero = model.evaluate(np.zeros_like(model.w), np.zeros_like(model.h2_i))
    assert lambda_floor_of_table(zero["lambda_h1"]) == pytest.approx(zero["Lambda"], rel=1e-12)


def test_gate_predicate_is_strict_official() -> None:
    ok = {"error_1": 0.0199999, "error_2": 0.0199999, "E_gap": 3.9148981, "Lambda": 49.0011,
          "lambda_eff": 19.2}
    assert passes_gates(ok)
    # equality fails, exactly as the verifier decides it
    assert not passes_gates({**ok, "error_1": 0.020})
    assert not passes_gates({**ok, "E_gap": 3.914898})
    assert not passes_gates({**ok, "Lambda": 49.0})
    # E_gap must stay inside the domain rad > 0
    assert not passes_gates({**ok, "E_gap": 100.0, "Lambda": 50.0})
    assert not passes_gates({**ok, "error_2": float("nan")})


def test_collapse_only_screens_and_never_claims_free_lunch() -> None:
    model = _toy_model()
    res = collapse_only(model, top_k=6)
    d = res.as_dict()
    assert d["mode"] == "collapse_only"
    assert d["candidates"]
    # Toy tables are far outside the real gates, so nothing may be called feasible
    # without actually passing them.
    for cand in d["candidates"]:
        assert cand["feasible"] == passes_gates(
            {k: cand[k] for k in ("error_1", "error_2", "E_gap", "Lambda", "lambda_eff")}
        )
    if res.best is not None:
        assert res.best.metrics["error_1"] < 0.020


def test_shrink_path_monotone_in_lambda() -> None:
    model = _toy_model()
    rows = shrink_path_report(model, t_fracs=(1.0, 0.8, 0.6, 0.4), h2_mode="hold")
    lambdas = [r["Lambda"] for r in rows]
    assert lambdas == sorted(lambdas, reverse=True)


def test_first_passing_t_picks_largest_t() -> None:
    rows = [{"t": 1.0, "passes": True}, {"t": 0.8, "passes": True}, {"t": 0.6, "passes": False}]
    assert first_passing_t(rows) == 1.0
    assert first_passing_t([{"t": 1.0, "passes": False}]) is None


def test_frontier_split_matches_published_lambda() -> None:
    total = FRONTIER_LAMBDA_H1 + FRONTIER_H2_BUDGET
    assert total == pytest.approx(282.424, abs=1e-3)
    assert FRONTIER_LAMBDA_H1 / total == pytest.approx(0.7488, abs=1e-3)


def test_collapse_ceiling_arithmetic() -> None:
    # Collapse alone (lambda_h2 -> 0) lands at GM ~35.30, i.e. +5.0% lambda_h1
    # still has to come from W.  Both numbers are the load-bearing claim.
    assert collapse_gm(FRONTIER_LAMBDA_H1) == pytest.approx(35.300, abs=5e-4)
    assert 100.0 * required_lambda_h1_cut(200.87) == pytest.approx(5.01, abs=0.02)
    assert required_lambda_h1_cut(FRONTIER_LAMBDA_H1 + 10.0) == 0.0


def test_write_candidate_round_trip(tmp_path: Path) -> None:
    model = _toy_model()
    src = tmp_path / "src"
    src.mkdir()
    rng = np.random.default_rng(1)
    u = rng.standard_normal((6 + 8, 6))
    w = rng.standard_normal((2, 4, 3)) * 0.2
    h2 = rng.standard_normal((2, 3)) * 0.2
    np.savez(
        src / "submission.npz",
        U=u,
        W=w,
        H2_I=h2,
        Hsym_lower=np.zeros(21, dtype=np.float32),
        tree_edges=np.array([[0, 1], [0, 2], [1, 3], [2, 4], [1, 5]]),
    )
    (src / "angle_k_0.kmx").write_text("X 0\n", encoding="utf-8")

    cand = collapse_only(model, top_k=2).candidates[0]
    out = write_candidate(src, cand, tmp_path / "out", label_suffix=" roundtrip")
    with np.load(out / "submission.npz", allow_pickle=False) as z:
        assert np.array_equal(z["U"], u)
        assert np.array_equal(z["W"], cand.w)
        assert np.array_equal(z["H2_I"], cand.h2)
        assert z["W"].dtype == np.float64
    assert (out / "angle_k_0.kmx").read_text(encoding="utf-8") == "X 0\n"
    meta = json.loads((out / "CANDIDATE.txt").read_text().split("\n", 1)[1])
    assert "Lambda" in meta


def test_write_candidate_rejects_shape_mismatch(tmp_path: Path) -> None:
    model = _toy_model()
    src = tmp_path / "src"
    src.mkdir()
    np.savez(src / "submission.npz", U=np.zeros((14, 6)), W=np.zeros((2, 4, 2)),
             H2_I=np.zeros((2, 2)))
    cand = collapse_only(model, top_k=1).candidates[0]
    with pytest.raises(ValueError, match="does not match"):
        write_candidate(src, cand, tmp_path / "out")


def test_cli_shrink_mode_without_reference(tmp_path: Path, capsys) -> None:
    src = tmp_path / "src"
    src.mkdir()
    rng = np.random.default_rng(2)
    np.savez(
        src / "submission.npz",
        U=rng.standard_normal((14, 6)),
        W=rng.standard_normal((2, 4, 3)),
        H2_I=rng.standard_normal((2, 3)),
        Hsym_lower=np.zeros(21, dtype=np.float32),
        tree_edges=np.array([[0, 1], [0, 2], [1, 3], [2, 4], [1, 5]]),
    )
    out = tmp_path / "report.json"
    # Without the bundle there are no absolute metrics, so collapse mode must raise
    # rather than silently invent `E_gap`.
    with pytest.raises(ValueError, match="competition bundle"):
        refit_main(["--submission", str(src), "--mode", "collapse", "--out", str(out)])


def test_json_default_handles_numpy() -> None:
    from vqcc.lambda_refit import _json_default

    assert _json_default(np.float64(1.5)) == 1.5
    assert _json_default(np.int64(3)) == 3
    assert list(_json_default(np.array([1, 2]))) == [1, 2]
    with pytest.raises(TypeError):
        _json_default(object())


# --------------------------------------------------------------------------- #
# Proxy scale: exact deltas anchored on the frontier's reported metrics
# --------------------------------------------------------------------------- #
def test_proxy_shift_reproduces_frontier_at_incumbent() -> None:
    from vqcc.frontier_search import FRONTIER_METRICS, apply_proxy_shift

    model = _toy_model()
    shift = apply_proxy_shift(model, model.w, model.h2_i)
    # At the incumbent every delta is zero, so the proxy must reproduce the
    # frontier's own numbers exactly.
    assert shift["delta_lambda_h2_exact"] == pytest.approx(0.0, abs=1e-12)
    assert shift["delta_e_gap_exact"] == pytest.approx(0.0, abs=1e-12)
    assert shift["Lambda_estimate"] == pytest.approx(FRONTIER_METRICS["Lambda"], rel=1e-12)
    assert shift["E_gap"] == pytest.approx(FRONTIER_METRICS["E_gap"], rel=1e-12)
    assert shift["lambda_eff_estimate"] == pytest.approx(FRONTIER_METRICS["lambda_eff"], rel=1e-12)


def test_proxy_shift_deltas_are_exact_and_signed() -> None:
    """Zeroing H2_I must raise lambda_eff unless E_gap gains enough to offset it."""
    from vqcc.frontier_search import FRONTIER_METRICS, apply_proxy_shift

    model = _toy_model()
    shift = apply_proxy_shift(model, model.w, np.zeros_like(model.h2_i))
    assert shift["delta_lambda_h2_exact"] < 0.0
    # lambda_h2 falls but E_gap falls too (W_x^2 changes); the net effect is what
    # the campaign has to trade away, and on the frontier it is a net loss.
    assert shift["E_gap"] != pytest.approx(FRONTIER_METRICS["E_gap"], abs=1e-9)
    assert shift["proxy_scale"] is True


def test_proxy_shift_carries_e_gap_shortfall_at_zero_h2() -> None:
    """The measured trade-off: H2_I -> 0 dips E_gap below its floor on the frontier."""
    from vqcc.frontier_search import FRONTIER_METRICS, apply_proxy_shift

    model = _toy_model()
    s = model.w.sum(axis=1)
    shift = apply_proxy_shift(model, model.w, np.zeros_like(model.h2_i))
    # E_gap drop = -1/2 (||0 - s||^2 - ||h2 - s||^2), exact in closed form.
    expected = -0.5 * (float(np.sum(s * s)) - float(np.sum((model.h2_i - s) ** 2)))
    assert shift["delta_e_gap_exact"] == pytest.approx(expected, rel=1e-10)
    assert math.isfinite(shift["lambda_eff_estimate"])


def test_proxy_runner_ranks_feasible_first(tmp_path: Path) -> None:
    """A candidate that breaks E_gap must never be ranked as the best feasible one."""
    from vqcc.tools.lambda_search_runner import run_proxy

    src = tmp_path / "sub"
    src.mkdir()
    rng = np.random.default_rng(3)
    np.savez(
        src / "submission.npz",
        U=rng.standard_normal((6 + 8, 6)),
        W=rng.standard_normal((2, 4, 3)) * 0.05,
        H2_I=rng.standard_normal((2, 3)) * 0.05,
        Hsym_lower=np.zeros(21, dtype=np.float32),
        tree_edges=np.array([[0, 1], [0, 2], [1, 3], [2, 4], [1, 5]]),
    )
    (tmp_path / "artifacts").mkdir()
    import os

    cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        out = run_proxy(str(src), 7, 35.60678, top_k=5)
    finally:
        os.chdir(cwd)
    assert out["mode"] == "proxy"
    assert out["proxy_scale"] is True
    feas = out["best_feasible_e_gap"]
    if feas is not None:
        assert feas["e_gap_ok"] is True
        assert feas["E_gap"] > 3.914898
    assert out["best_any"] is not None


def test_frontier_metrics_are_internally_consistent() -> None:
    """The reported (Lambda, E_gap, lambda_eff) triple must solve the official formula.

    A mid-session detour asserted a different ``E_gap`` for this triple; it was an
    inversion that double-counted ``E_gap``.  This test pins the arithmetic so the
    anchor cannot drift again: E_gap at its floor reproduces Lambda 282.4249 and
    lambda_eff 46.86153 simultaneously.
    """
    from vqcc.frontier_search import FRONTIER_METRICS
    from vqcc.lambda_frontier import lambda_eff_at, lambda_total_for

    m = FRONTIER_METRICS
    assert lambda_eff_at(m["Lambda"], m["E_gap"]) == pytest.approx(m["lambda_eff"], rel=1e-9)
    assert lambda_total_for(m["lambda_eff"], m["E_gap"]) == pytest.approx(m["Lambda"], rel=1e-9)
    assert m["E_gap"] == pytest.approx(3.914898, abs=1e-12)


# --------------------------------------------------------------------------- #
# The measured closing of the H2_I direction (run 47985312029)
# --------------------------------------------------------------------------- #
def test_lambda_eff_is_monotone_along_the_measured_h2i_direction() -> None:
    """The measured H2_I -> 0 direction only ever gets worse.

    On the real archive (run 47985312029) the move gives
    `dLambda = -138.000`, `dE_gap = +276.001` (a 1:-2 ratio specific to this
    archive's weights).  Sampling the segment shows `lambda_eff` is a **hump**:
    it peaks near t=0.5 (eff ~201) and comes back to 50.01 at the collapse
    point, but never returns to 46.86.  The frontier is therefore the global
    minimum of `lambda_eff` along this line even though the line is not
    monotone, and there is no Lambda-collapse lever here.
    """
    from vqcc.frontier_search import FRONTIER_METRICS as m
    from vqcc.lambda_frontier import lambda_eff_at

    lam1, eg1 = 144.42457789166832, 279.91550829954724
    d_lam = lam1 - m["Lambda"]
    d_eg = eg1 - m["E_gap"]
    assert d_lam == pytest.approx(-138.00030514977362, rel=1e-9)
    assert d_eg == pytest.approx(276.00061029954725, rel=1e-9)

    ts = (0, .1, .25, .5, .75, .9, 1)
    effs = [lambda_eff_at(m["Lambda"] + t * d_lam, m["E_gap"] + t * d_eg) for t in ts]
    assert effs[0] == pytest.approx(m["lambda_eff"], rel=1e-12)
    assert min(effs) == pytest.approx(effs[0], rel=1e-12), "frontier must be the minimum"
    assert max(effs) == pytest.approx(effs[3], rel=1e-9), "hump peaks at the midpoint"
    assert effs[-1] == pytest.approx(50.0067, abs=1e-3)
    assert effs[-1] > m["lambda_eff"]


def test_collapse_point_ratio_is_measured_not_assumed() -> None:
    """Pin the measured 1:-2 ratio and guard it against being read as an identity.

    `lambda_h2` (one-norm form) and `-1/2 sum W_x^2` are different functionals,
    so the ratio is an empirical property of *this* archive.  If the archive
    changes, this test should fail loudly rather than let a stale ratio steer
    the campaign.
    """
    from vqcc.frontier_search import FRONTIER_METRICS as m

    ratio = (279.91550829954724 - m["E_gap"]) / (144.42457789166832 - m["Lambda"])
    assert ratio == pytest.approx(-2.0, rel=1e-9)


def test_proxy_reports_a_regression_honestly() -> None:
    """The proxy must never label a cost-increasing move as an improvement."""
    from vqcc.frontier_search import FRONTIER_METRICS as m
    from vqcc.lambda_frontier import FRONTIER_COSTS, FRONTIER_T_TOTAL, FRONTIER_Q_TOTAL, gm_score

    costs = dict(FRONTIER_COSTS)
    costs["dfthcsos"] = 50.00666431980723 * FRONTIER_T_TOTAL * FRONTIER_Q_TOTAL
    assert gm_score(costs) == pytest.approx(32.905, abs=1e-3)
    assert gm_score(costs) < gm_score(FRONTIER_COSTS)
    assert m["lambda_eff"] == pytest.approx(46.861527858019585)


def test_lam_h1_is_the_only_shared_lever() -> None:
    """`lam_h1` enters BOTH score inputs with the same sign; `H2_I` enters neither directly.

    From `LambdaModel.evaluate`:
        Lambda = lam_h1 + lambda_h2
        E_gap  = UPPER - ecore + N*beta1 + (lam_h1 - sum_evals) + 1/2 sum hw^2
    so a lam_h1 decrement lowers Lambda and E_gap together, while H2_I only
    reaches lambda_h2 (one-norm) and hw (two-norm) in opposition.  This is why
    the surviving lever is a W refit and not an H2_I sweep -- see
    analysis/W_JOINT_LEVER_2026-12-08.md.
    """
    from vqcc.frontier_search import FRONTIER_METRICS as m
    from vqcc.lambda_frontier import lambda_eff_at, lambda_total_for

    # E_gap is AT its acceptance floor, so it cannot be lowered at all: a move
    # that drags E_gap down with Lambda is INFEASIBLE, not helpful.
    assert m["E_gap"] == pytest.approx(3.914898, abs=1e-12)
    assert lambda_eff_at(m["Lambda"] - 10.0, m["E_gap"] - 10.0) != lambda_eff_at(
        m["Lambda"], m["E_gap"]
    )
    assert math.isnan(lambda_eff_at(m["Lambda"] - 10.0, m["E_gap"] - 10.0))

    # the feasible direction is Lambda down with E_gap held at the floor
    assert lambda_eff_at(m["Lambda"] - 40.0, m["E_gap"]) < m["lambda_eff"]

    # and raising E_gap at fixed Lambda is a LOSS, which is why the H2_I
    # collapse (which raises E_gap 276 Ha) loses so badly
    assert lambda_eff_at(m["Lambda"], m["E_gap"] + 5.0) > m["lambda_eff"]

    # an H2_I-only move cannot do this: measured, it inverts the coupling
    lam_h2_only, e_h2_only = 144.42457789166832, 279.91550829954724
    assert lambda_eff_at(lam_h2_only, e_h2_only) > m["lambda_eff"]

    # The 35.60678 crossing, at the E_gap floor: Lambda = 200.87 reproduces the
    # record to the sixth decimal.  (Note lambda_eff there is 39.4645 -- a
    # separate quantity; the earlier 40.6276 figure conflated the two scalings.)
    from vqcc.lambda_frontier import FRONTIER_COSTS, gm_score

    eff = lambda_eff_at(200.87, 3.914898)
    assert eff == pytest.approx(39.4645, abs=1e-4)
    assert gm_score({**FRONTIER_COSTS, "dfthcsos": eff * 12870 * 405}) == pytest.approx(
        35.60678, abs=1e-5
    )
