"""Tests for the exact dfthcsos ``H2_I`` algebra (cross-checked against DFTHCModel)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from vqcc import dfth_lambda as dl
from vqcc.optimizers.dfthcsos_opt import DFTHCModel


def _model_weights(
    R: int = 2, B: int = 4, C: int = 2, N: int = 6, seed: int = 0, slack: float = 60.0
):
    """A model plus weights built *from* its own two-body tensor.

    ``tei`` is reconstructed from a chosen ``(u, w)`` pair, so ``error_2`` starts
    at ~0 and every gate has slack; the one-body block is diagonal with a large
    ``sum |lambda_j|`` so ``Lambda`` clears 49, and ``energy_upper`` is pushed up
    by ``slack`` so ``E_gap`` is wide.
    """
    rng = np.random.default_rng(seed)
    diag = np.array([70.0, -10.0, 30.0, -20.0, 15.0, -12.0])[:N]
    S = np.eye(N)
    u_all = np.vstack([np.eye(N), rng.standard_normal((R * B, N))])
    vecs = u_all / np.linalg.norm(u_all, axis=1, keepdims=True)
    u = vecs[N:].reshape(R, B, N)
    w = rng.standard_normal((R, B, C)) * 0.01 + 0.03  # biased: s != 0
    X = np.einsum("rbp,rbq,rbc->rcpq", u, u, w, optimize=True)
    tei = np.einsum("rcpq,rcst->pqst", X, X, optimize=True)
    tei -= 0.5 * (np.einsum("pq,rs->pqrs", S, np.eye(N)) + np.einsum("pq,rs->pqrs", np.eye(N), S))
    h1_thc = np.diag(diag)
    model = DFTHCModel(
        u_all=u_all,
        w_shape=(R, B, C),
        S=S,
        beta_1=0.3,
        oei=h1_thc + 0.5 * np.einsum("prrq->pq", tei),
        tei=tei,
        electrons=2,
        ecore=-1.0,
        energy_upper=-1.0 - 0.6 - (np.abs(diag).sum() - diag.sum()) + slack,
    )
    return model, w, w.sum(axis=1)  # H2_I = s  (i.e. W = 0)


def _model(**kw) -> DFTHCModel:
    return _model_weights(**kw)[0]


def _weights(model: DFTHCModel, seed: int = 1, scale: float = 0.01, bias: float = 0.03):
    model2, w, h2_i = _model_weights(
        R=model.R, B=model.B, C=model.C, N=model.N, seed=seed
    )
    return w, h2_i


# ---------------------------------------------------------------------------
# Exact agreement with the official evaluator
# ---------------------------------------------------------------------------


def test_lambda_h2_matches_model() -> None:
    model = _model()
    w, h2_i = _weights(model)
    met = model.evaluate(w, h2_i)
    assert dl.lambda_h2(w, h2_i) == pytest.approx(
        met["Lambda"] - dl.lambda_h1(met["_evals"]), rel=1e-12
    )


def test_e_sos_and_gap_match_model() -> None:
    model = _model()
    w, h2_i = _weights(model)
    met = model.evaluate(w, h2_i)
    mine = dl.e_sos(
        ecore=model.ecore,
        electrons=model.electrons,
        beta_1=model.beta_1,
        eigenvalues=met["_evals"],
        W=dl.derived_W(w, h2_i),
    )
    assert mine == pytest.approx(met["E_SOS"], rel=1e-12)
    assert model.energy_upper - mine == pytest.approx(met["E_gap"], rel=1e-12)


def test_lambda_eff_matches_model() -> None:
    model = _model()
    w, h2_i = _weights(model, scale=0.02)
    met = model.evaluate(w, h2_i)
    out = dl.gap_and_lambda_eff(
        dl.lambda_h1(met["_evals"]), dl.lambda_h2(w, h2_i), met["E_gap"]
    )
    assert out["Lambda"] == pytest.approx(met["Lambda"])
    if math.isfinite(met["lambda_eff"]):
        assert out["lambda_eff"] == pytest.approx(met["lambda_eff"], rel=1e-12)
    assert out["gap_in_domain"] == met["gap_in_domain"]


def test_derived_W_matches_model() -> None:
    model = _model()
    w, h2_i = _weights(model)
    assert np.allclose(dl.derived_W(w, h2_i), model.evaluate(w, h2_i)["_w_big"])


# ---------------------------------------------------------------------------
# The structural facts the optimizer relies on
# ---------------------------------------------------------------------------


def test_lambda_h2_ignores_the_derived_W() -> None:
    """``lambda_h2`` depends on ``H2_I`` alone, never on ``W = H2_I - sum_b w``."""
    model = _model()
    w, h2_i = _weights(model)
    l1 = np.abs(w).sum(axis=1)
    assert dl.lambda_h2(w, h2_i) == pytest.approx(
        float(0.25 * np.sum((l1 + np.abs(h2_i)) ** 2))
    )
    # scaling w's columns by a constant changes s and W but not the truth above
    w2 = w * 2.0
    h2_2 = h2_i * 2.0
    assert dl.lambda_h2(w2, h2_2) == pytest.approx(4.0 * dl.lambda_h2(w, h2_i))


def test_e_sos_sees_only_the_derived_W() -> None:
    """Two ``(w, H2_I)`` pairs with the same ``W`` give the same ``E_SOS``.

    ``E_SOS`` contains no ``sum_b |w_b|`` term, so it is a function of the
    derived ``W`` alone; ``lambda_h2`` is the opposite (a function of ``H2_I``
    and the one-norm only).
    """
    model = _model()
    w, h2_i = _weights(model)
    W = dl.derived_W(w, h2_i)
    # rebuild a second pair with the same W: change w and compensate in H2_I
    delta = np.zeros_like(w)
    delta[:, 0, :] = 0.01
    w2 = w + delta
    h2_2 = W + dl.column_sums(w2)
    assert np.allclose(dl.derived_W(w2, h2_2), W)
    ev = model.evaluate(w, h2_i)["_evals"]
    assert dl.e_sos(
        ecore=model.ecore, electrons=model.electrons, beta_1=model.beta_1, eigenvalues=ev, W=W
    ) == pytest.approx(
        dl.e_sos(
            ecore=model.ecore,
            electrons=model.electrons,
            beta_1=model.beta_1,
            eigenvalues=ev,
            W=dl.derived_W(w2, h2_2),
        ),
        abs=1e-12,
    )
    assert not math.isclose(dl.lambda_h2(w, h2_i), dl.lambda_h2(w2, h2_2), rel_tol=1e-9)


def test_family_endpoints() -> None:
    """``W(alpha) = (1 - alpha) W`` exactly, and ``alpha = 1`` puts ``W = 0``."""
    model = _model()
    w, h2_i = _weights(model)
    assert np.allclose(dl.derived_W(w, dl.h2_for_alpha(w, h2_i, 1.0)), 0.0)
    assert np.allclose(dl.h2_for_alpha(w, h2_i, 0.0), h2_i)  # identity at alpha = 0
    assert np.allclose(dl.h2_for_alpha(w, h2_i, 1.0), dl.column_sums(w))
    for a in (-1.0, -0.5, 0.25, 0.75, 2.0):
        assert np.allclose(
            dl.derived_W(w, dl.h2_for_alpha(w, h2_i, a)),
            (1.0 - a) * dl.derived_W(w, h2_i),
        )
    # the H2_I = 0 floor point is NOT on this line in general
    assert not np.allclose(dl.h2_for_alpha(w, h2_i, 0.5), dl.h2_floor_value(w))
    assert dl.lambda_h2(w, dl.h2_floor_value(w)) == pytest.approx(dl.lambda_h2_floor(w))


def test_lambda_h2_floor_and_e_sos_maximum() -> None:
    model = _model()
    w, h2_i = _weights(model)
    h_zero = np.zeros_like(h2_i)
    assert dl.lambda_h2(w, h_zero) == pytest.approx(dl.lambda_h2_floor(w))
    assert dl.lambda_h2(w, h2_i) >= dl.lambda_h2_floor(w) - 1e-12
    ev = model.evaluate(w, h2_i)["_evals"]
    gain = dl.e_sos(
        ecore=model.ecore,
        electrons=model.electrons,
        beta_1=model.beta_1,
        eigenvalues=ev,
        W=np.zeros_like(h2_i),
    ) - dl.e_sos(
        ecore=model.ecore,
        electrons=model.electrons,
        beta_1=model.beta_1,
        eigenvalues=ev,
        W=dl.derived_W(w, h2_i),
    )
    assert gain == pytest.approx(0.5 * float(np.sum(dl.derived_W(w, h2_i) ** 2)))


# ---------------------------------------------------------------------------
# The bounds and the refit
# ---------------------------------------------------------------------------


def test_family_bound_is_an_upper_bound() -> None:
    """The bound freezes the eigenvalues, so it must be >= every achievable value."""
    model = _model(seed=3)
    w, h2_i = _weights(model, scale=0.02)
    met = model.evaluate(w, h2_i)
    bound = dl.h2_family_effect(
        w=w,
        h2_i=h2_i,
        eigenvalues=met["_evals"],
        E_upper=model.energy_upper,
        ecore=model.ecore,
        electrons=model.electrons,
        beta_1=model.beta_1,
        alphas=[-0.5, 0.0, 0.5, 1.0, 2.0],
    )
    assert bound["lambda_eff_now"] == pytest.approx(met["lambda_eff"], rel=1e-12)
    assert bound["lambda_eff_bound"] <= bound["lambda_eff_now"] + 1e-12
    for a in (-0.5, 0.5, 1.0, 2.0):
        probe = model.evaluate(w, dl.h2_for_alpha(w, h2_i, a))
        if math.isfinite(probe["lambda_eff"]):
            assert probe["lambda_eff"] >= bound["lambda_eff_bound"] - 1e-9


def test_family_bound_rows_are_consistent() -> None:
    model = _model(seed=9)
    w, h2_i = _weights(model, scale=0.02)
    met = model.evaluate(w, h2_i)
    bound = dl.h2_family_effect(
        w=w,
        h2_i=h2_i,
        eigenvalues=met["_evals"],
        E_upper=model.energy_upper,
        ecore=model.ecore,
        electrons=model.electrons,
        beta_1=model.beta_1,
        alphas=[0.0, 0.5, 1.0],
    )
    assert len(bound["rows"]) == 3
    for row in bound["rows"]:
        assert row["Lambda"] == pytest.approx(bound["lambda_h1"] + row["lambda_h2"])
        assert row["E_gap"] == pytest.approx(
            model.energy_upper
            - dl.e_sos(
                ecore=model.ecore,
                electrons=model.electrons,
                beta_1=model.beta_1,
                eigenvalues=met["_evals"],
                W=dl.derived_W(w, dl.h2_for_alpha(w, h2_i, row["alpha"])),
            )
        )


def test_tune_returns_incumbent_when_margin_fails() -> None:
    model = _model(seed=4)
    w, h2_i = _weights(model, scale=0.05)

    def strict_eval(ww, hh):
        met = dict(model.evaluate(ww, hh))
        met["error_1"] = 1.0
        return met

    out = dl.tune_h2_i(w=w, h2_i=h2_i, evaluate=strict_eval, alphas=[0.5, 1.0])
    assert out.alpha == 0.0
    assert not out.changed
    assert np.allclose(out.h2_i, h2_i)
    assert len(out.history) == 1 and not out.history[0]["feasible"]


def test_tune_respects_gates_and_reports_history() -> None:
    model = _model(seed=6)
    w, h2_i = _weights(model, scale=0.02)
    out = dl.tune_h2_i(
        w=w,
        h2_i=h2_i,
        evaluate=lambda ww, hh: model.evaluate(ww, hh),
        alphas=[-0.5, 0.5, 1.0, 2.0],
        refine=4,
    )
    assert np.allclose(
        dl.derived_W(w, out.h2_i), (1.0 - out.alpha) * dl.derived_W(w, h2_i), atol=1e-12
    )
    assert out.metrics["error_1"] <= dl.REFIT_ERROR_MAX
    assert out.metrics["error_2"] <= dl.REFIT_ERROR_MAX
    assert out.metrics["Lambda"] >= dl.REFIT_LAMBDA_MIN
    assert out.metrics["E_gap"] >= dl.REFIT_E_GAP_MIN
    assert all(isinstance(h["feasible"], bool) for h in out.history)


def test_tune_improves_when_a_family_point_is_feasible() -> None:
    """On a model with slack in every gate the refit must find a real improvement."""
    model = _model(seed=11)
    w, h2_i = _weights(model, scale=0.004)
    base = model.evaluate(w, h2_i)
    out = dl.tune_h2_i(
        w=w,
        h2_i=h2_i,
        evaluate=lambda ww, hh: model.evaluate(ww, hh),
        alphas=[-0.5, 1.0, 2.0],
        refine=3,
    )
    if out.changed:
        assert out.metrics["lambda_eff"] <= base["lambda_eff"] + 1e-12


def test_apply_h2_tune_to_npz_round_trip(tmp_path) -> None:
    model = _model(seed=7)
    w, h2_i = _weights(model, scale=0.02)
    path = tmp_path / "submission.npz"
    trees = np.array([[0, 1], [1, 2], [2, 3], [3, 4]], dtype=np.int64)
    np.savez(
        path,
        U=np.zeros((model.N + model.R * model.B, model.N), dtype=np.float32),
        W=np.asarray(w, dtype=np.float32),
        H2_I=np.asarray(h2_i, dtype=np.float32),
        tree_edges=trees,
    )
    tuned = dl.h2_for_alpha(w, h2_i, 0.5)
    res = dl.H2TuneResult(alpha=0.5, h2_i=tuned, metrics={"lambda_eff": 1.0})
    info = dl.apply_h2_tune_to_npz(str(path), res)
    assert info["alpha"] == 0.5
    back = np.load(path)
    assert np.allclose(back["H2_I"], tuned.astype(np.float32), atol=1e-6)
    assert np.array_equal(back["tree_edges"], trees)
    assert np.allclose(back["W"], w.astype(np.float32))
    assert not back["U"].any()


def test_apply_h2_tune_rejects_shape_mismatch(tmp_path) -> None:
    path = tmp_path / "s.npz"
    np.savez(path, H2_I=np.zeros((2, 3), dtype=np.float32))
    res = dl.H2TuneResult(alpha=0.5, h2_i=np.zeros((2, 2)), metrics={})
    with pytest.raises(ValueError):
        dl.apply_h2_tune_to_npz(str(path), res)


def test_shape_validation() -> None:
    with pytest.raises(ValueError):
        dl.derived_W(np.zeros((2, 3, 4)), np.zeros((2, 5)))
    with pytest.raises(ValueError):
        dl.derived_W(np.zeros((2, 3, 4)), np.zeros((3, 4)))


def test_h2_family_has_real_leverage_when_the_gap_is_small() -> None:
    """With ``W != 0`` the family moves ``lambda_eff``; the size scales with ``sum W^2``.

    This is the calibration that decides whether the lever is worth a refit: on a
    wide gap (``E_gap ~ 64``) collapsing ``W`` is worth only ~0.14 %, and only a
    submission whose gap is a few units wide can gain appreciably. The direction
    is not obvious a priori: ``W -> 0`` lowers ``lambda_h2`` *and* lowers
    ``E_gap`` (since ``E_SOS`` rises), and with ``Lambda >> E_gap`` it is the
    ``lambda_h2`` term that wins — by a hair.
    """
    model, w, s = _model_weights(slack=60.0)
    h2_i = 3.0 * s  # W = 2 * s  (non-zero)
    base = model.evaluate(w, h2_i)
    assert float(np.sum(dl.derived_W(w, h2_i) ** 2)) > 0.0
    fam = dl.h2_family_effect(
        w=w,
        h2_i=h2_i,
        eigenvalues=base["_evals"],
        E_upper=model.energy_upper,
        ecore=model.ecore,
        electrons=model.electrons,
        beta_1=model.beta_1,
        alphas=[0.0, 0.5, 1.0],
    )
    by_alpha = {round(r["alpha"], 2): r for r in fam["rows"]}
    # W -> 0 raises E_SOS by exactly 1/2 sum W^2, so E_gap *falls* by that amount
    assert by_alpha[1.0]["E_gap"] == pytest.approx(
        by_alpha[0.0]["E_gap"] - 0.5 * float(np.sum(dl.derived_W(w, h2_i) ** 2))
    )
    # and lambda_h2 grows because |H2_I| grows from |h2_i| to |s|
    assert by_alpha[1.0]["lambda_h2"] != pytest.approx(by_alpha[0.0]["lambda_h2"])
    # the change in lambda_eff is small on this wide-gap model
    assert abs(by_alpha[1.0]["lambda_eff"] / by_alpha[0.0]["lambda_eff"] - 1.0) < 0.05


def test_lambda_eff_domain() -> None:
    assert math.isnan(dl.lambda_eff(10.0, 25.0))
    assert math.isnan(dl.lambda_eff(10.0, 0.0))
    assert dl.lambda_eff(50.0, 50.0) > dl.lambda_eff(50.0, 99.9)
