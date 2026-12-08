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
