"""Tests for the `Lambda`-frontier analysis and the offline `H2_I` search."""

from __future__ import annotations

import math

import numpy as np
import pytest

from vqcc.lambda_frontier import (
    E_GAP_FLOOR,
    FRONTIER_COSTS,
    FRONTIER_LAMBDA,
    FRONTIER_LAMBDA_EFF,
    FRONTIER_T_TOTAL,
    FRONTIER_Q_TOTAL,
    LAMBDA_FLOOR,
    RECORD_GM,
    dfthcsos_gain,
    evaluate_lambda,
    gate_margins,
    gm_score,
    lambda_eff_at,
    lambda_lever_table,
    lambda_total_for,
    record_breaking_lambda,
    required_cost_product_multiplier,
)


def test_frontier_gm_matches_measured_archive() -> None:
    assert gm_score(FRONTIER_COSTS) == pytest.approx(33.625, abs=5e-4)


def test_required_multiplier_matches_record_arithmetic() -> None:
    mult = required_cost_product_multiplier(RECORD_GM)
    assert mult == pytest.approx(1.1874, abs=5e-5)
    assert 100.0 * (1.0 - 1.0 / mult) == pytest.approx(15.78, abs=0.02)


def test_lambda_eff_round_trip() -> None:
    for lam in (50.0, 120.0, FRONTIER_LAMBDA):
        assert lambda_total_for(lambda_eff_at(lam)) == pytest.approx(lam, rel=1e-12)


def test_lambda_at_floor_matches_decomposition() -> None:
    # 19.192 is what sqrt(3.914898 (2*49 - 3.914898)) evaluates to.
    assert lambda_eff_at(LAMBDA_FLOOR) == pytest.approx(19.1920185924, rel=1e-9)


def test_frontier_lambda_eff_reproduced() -> None:
    assert lambda_eff_at(FRONTIER_LAMBDA) == pytest.approx(FRONTIER_LAMBDA_EFF, rel=1e-9)
    assert FRONTIER_LAMBDA_EFF * FRONTIER_T_TOTAL * FRONTIER_Q_TOTAL == pytest.approx(
        FRONTIER_COSTS["dfthcsos"], rel=1e-12
    )


def test_record_breaking_lambda_is_about_200() -> None:
    lam, margin = record_breaking_lambda()
    assert lam == pytest.approx(200.87, abs=0.05)
    # The bisection returns the feasiest side of the switch-over (~1e-11 wide).
    assert margin == pytest.approx(0.0, abs=1e-8)
    assert not evaluate_lambda(lam).beats_record
    assert evaluate_lambda(lam - 1e-6).beats_record
    assert not evaluate_lambda(lam + 1.0).beats_record


def test_record_breaking_lambda_infeasible_signal() -> None:
    with pytest.raises(ValueError):
        record_breaking_lambda(record=60.0)


def test_lambda_lever_table_monotone() -> None:
    rows = lambda_lever_table([200.0, 220.0, 240.0, 260.0])
    gms = [r["gm"] for r in rows]
    assert gms == sorted(gms, reverse=True)
    assert dfthcsos_gain(200.0) > dfthcsos_gain(240.0) > 1.0


def test_gate_margins_signs() -> None:
    ok = gate_margins(
        {"error_1": 0.0199, "error_2": 0.0199, "E_gap": 3.9149, "Lambda": 282.4}
    )
    assert ok["error_1_headroom"] > 0
    assert ok["E_gap_headroom"] > 0
    assert ok["Lambda_above_floor_x"] == pytest.approx(282.4 / 49.0)
    bad = gate_margins(
        {"error_1": 0.0201, "error_2": 0.0201, "E_gap": 3.90, "Lambda": 48.0}
    )
    assert bad["error_1_headroom"] < 0
    assert bad["E_gap_headroom"] < 0
    assert bad["Lambda_headroom"] < 0


# --------------------------------------------------------------------------- #
# The offline model: H2_I families must be exact in the algebra they claim
# --------------------------------------------------------------------------- #
def _toy_model(n: int = 6, R: int = 2, B: int = 4, C: int = 3, seed: int = 0):
    from vqcc.lambda_frontier import LambdaModel

    rng = np.random.default_rng(seed)
    n_pairs = n * (n + 1) // 2
    tei = rng.standard_normal((n, n, n, n)) * 0.01
    tei = 0.5 * (tei + tei.transpose(0, 1, 3, 2))
    oei = rng.standard_normal((n, n))
    oei = 0.5 * (oei + oei.T)
    s_mat = np.eye(n) + 0.01 * rng.standard_normal((n, n))
    s_mat = 0.5 * (s_mat + s_mat.T)
    u = rng.standard_normal((n + R * B, n))
    w = rng.standard_normal((R, B, C)) * 0.3
    h2 = rng.standard_normal((R, C)) * 0.3
    model = LambdaModel(
        u=u,
        w_shape=(R, B, C),
        w=w,
        h2_i=h2,
        oei=oei,
        tei=tei,
        s_overlap=s_mat,
        beta_1=0.1,
        electrons=2,
        ecore=1.0,
        energy_upper=100.0,
    )
    assert n_pairs == model._g.shape[0]
    return model


def test_h2_family_leaves_error_2_invariant() -> None:
    model = _toy_model()
    base = model.evaluate()["error_2"]
    s = model.w.sum(axis=1)
    for alpha in (0.0, 0.5, 1.0):
        assert model.evaluate(model.w, alpha * s)["error_2"] == pytest.approx(base, rel=1e-12)


def test_sum_w2_identity_holds() -> None:
    model = _toy_model()
    s = model.w.sum(axis=1)
    h2 = 0.4 * s
    lhs = float(np.sum((h2 - s) ** 2))
    rhs = float(np.sum(h2 * h2) - 2.0 * np.sum(h2 * s) + np.sum(s * s))
    assert lhs == pytest.approx(rhs, rel=1e-12)


def test_screen_h2_matches_exact_lambda_and_e_gap() -> None:
    from vqcc.frontier_search import h2_candidates, screen_h2

    model = _toy_model()
    base = model.evaluate()
    cands = h2_candidates(model.w, model.h2_i)
    rows = screen_h2(
        model,
        base_e_gap=float(base["E_gap"]),
        lambda_h1=float(base["lambda_h1"]),
        base_sum_w2=float(base["sum_w2"]),
        candidates=cands,
    )
    by_label = {c.label: c for c in cands}
    for row in rows[:12]:
        exact = model.evaluate(model.w, by_label[row["label"]].h2)
        # Lambda = lambda_h1 + lambda_h2; the screen holds lambda_h1 fixed at the
        # incumbent, so the (documented) h1' eigenvalue drift is the only gap.
        assert row["Lambda"] == pytest.approx(exact["Lambda"], rel=5e-3)
        # E_gap is exact up to the documented eigenvalue drift of h1' (the screen
        # holds lambda_h1 and sum(evals) fixed; exact_check measures the drift).
        assert row["E_gap"] == pytest.approx(exact["E_gap"], rel=2e-3)


def test_lambda_h2_is_monotone_in_h2_scale() -> None:
    model = _toy_model()
    s = model.w.sum(axis=1)
    vals = [model.evaluate(model.w, a * s)["lambda_h2"] for a in (0.0, 0.5, 1.0)]
    assert vals == sorted(vals)


def test_gate_margins_uses_official_walls() -> None:
    assert E_GAP_FLOOR == 3.914898
    assert LAMBDA_FLOOR == 49.0
    assert math.isfinite(FRONTIER_LAMBDA)


def test_u_from_payload_uses_the_full_angle_family() -> None:
    """`angle_words` is (N + R*B, N-1); the rotation panel alone is not enough.

    Regression for run 47991501764: passing ``U.shape[0]`` (the rotation panel
    ``N``) to ``reconstruct_u`` produced ``N`` rows, so ``LambdaModel``'s
    ``u[N:].reshape(R, B, N)`` raised
    ``cannot reshape array of size 0 into shape (9,127,76)``.
    """
    import numpy as np

    from vqcc.frontier_search import u_from_payload

    n_orb, r, b = 6, 2, 3
    n_rows = n_orb + r * b
    rng = np.random.default_rng(7)
    words = rng.integers(0, 1 << 5, size=(n_rows, n_orb - 1))
    edges = np.array([[i, i + 1] for i in range(n_orb - 1)])
    payload = {
        "U": np.zeros((n_orb, n_orb)),
        "angle_words": words,
        "tree_edges": edges,
        "_brot": 6,
    }
    u = u_from_payload(payload)
    assert u.shape == (n_rows, n_orb)


def test_error_2_agrees_with_the_validated_dfthc_model() -> None:
    """`LambdaModel.error_2` must reproduce `DFTHCModel.evaluate`'s value.

    A mis-derived `error_2` is worse than a missing one: run 47997326766 marked
    every candidate infeasible because the local contraction scored 12.18 on the
    shipped frontier archive where the verifier reports 0.0199999. The model now
    delegates to `DFTHCModel` whenever the reference integrals are present.
    """
    from vqcc.optimizers.dfthcsos_opt import DFTHCModel

    model = _toy_model()
    verifier_model = DFTHCModel(
        u_all=np.concatenate([model.vrows, model.u_rb.reshape(-1, model.N)], axis=0),
        w_shape=(model.R, model.B, model.C),
        S=model.S,
        beta_1=model.beta_1,
        oei=model.oei,
        tei=model.tei,
        electrons=model.electrons,
        ecore=model.ecore,
        energy_upper=model.energy_upper,
    )
    ref = verifier_model.evaluate(model.w, model.h2_i, eps_smooth=0.0)
    mine = model.evaluate(model.w, model.h2_i)
    for key in ("error_1", "error_2", "Lambda", "E_gap"):
        assert mine[key] == pytest.approx(ref[key], rel=1e-12, abs=1e-12), key
