"""Tests for the exact dfthcsos metric-sensitivity model."""

from __future__ import annotations

import math

import numpy as np
import pytest

from vqcc import dfth_lambda as dl
from vqcc import metric_sensitivity as ms


def test_lambda_eff_matches_reference_formula():
    for Lam, gap in ((49.0, 3.914898), (60.0, 20.0), (100.0, 150.0)):
        assert ms.lambda_eff_from(Lam, gap) == pytest.approx(math.sqrt(gap * (2 * Lam - gap)))


def test_lambda_eff_domain():
    assert math.isnan(ms.lambda_eff_from(10.0, 25.0))
    assert math.isnan(ms.lambda_eff_from(10.0, -1.0))


def test_derivatives_match_finite_differences():
    Lam, gap = 60.0, 20.0
    sens = ms.sensitivity(Lambda=Lam, E_gap=gap, lambda_h1=40.0)
    h = 1e-6
    fd_gap = (
        ms.lambda_eff_from(Lam, gap + h) - ms.lambda_eff_from(Lam, gap - h)
    ) / (2 * h)
    fd_lam = (
        ms.lambda_eff_from(Lam + h, gap) - ms.lambda_eff_from(Lam - h, gap)
    ) / (2 * h)
    assert sens.d_le_d_gap == pytest.approx(fd_gap, rel=1e-6)
    assert sens.d_le_d_lambda == pytest.approx(fd_lam, rel=1e-6)
    # A larger sum W^2 lowers E_gap, so the derivative must be the negated one.
    assert sens.d_le_d_sumsq_w == pytest.approx(-fd_gap, rel=1e-6)


def test_past_vertex_sign():
    # E_gap > Lambda => lambda_eff falls as E_gap rises (vertex sits at E_gap = Lambda).
    assert ms.sensitivity(Lambda=50.0, E_gap=90.0, lambda_h1=30.0).past_vertex
    assert ms.sensitivity(Lambda=50.0, E_gap=90.0, lambda_h1=30.0).d_le_d_gap < 0
    assert not ms.sensitivity(Lambda=50.0, E_gap=10.0, lambda_h1=30.0).past_vertex
    assert ms.sensitivity(Lambda=50.0, E_gap=10.0, lambda_h1=30.0).d_le_d_gap > 0


def test_lambda_h2_matches_dfth_lambda():
    rng = np.random.default_rng(7)
    w = rng.normal(size=(3, 5, 4))
    h2 = rng.normal(size=(3, 4))
    assert ms.lambda_h2_norm(w, h2) == pytest.approx(dl.lambda_h2(w, h2), rel=1e-12)


def test_gap_from_components_matches_dfth_lambda():
    rng = np.random.default_rng(11)
    ev = rng.normal(size=8)
    w = rng.normal(size=(2, 4, 3))
    h2 = rng.normal(size=(2, 3))
    big_w = dl.derived_W(w, h2)
    got = ms.gap_from_components(
        energy_upper=-22140.0,
        e_const=-22130.0,
        lambda_h1=float(np.sum(np.abs(ev))),
        sum_eigenvalues=float(np.sum(ev)),
        sumsq_w=float(np.sum(big_w**2)),
    )
    want = -22140.0 - dl.e_sos(
        ecore=-22130.0,
        electrons=1,
        beta_1=0.0,
        eigenvalues=ev,
        W=big_w,
    )
    assert got == pytest.approx(want, rel=1e-10)


def test_h2_zero_scan_reports_the_floor_point():
    rng = np.random.default_rng(3)
    w = rng.normal(size=(2, 6, 3))
    out = ms.h2_zero_scan(
        w=w,
        lambda_h1=30.0,
        energy_upper=-22140.27335,
        e_const=-22130.0,
        sum_eigenvalues=6.0,
    )
    l1 = ms.l1_mass(w)
    assert out["h2_zero"]["lambda_h2"] == pytest.approx(float(0.25 * np.sum(l1**2)))
    # H2_I = 0 is the exact lambda_h2 floor.
    assert out["h2_zero"]["lambda_h2"] <= min(r["lambda_h2"] for r in out["rows"]) + 1e-12
    alphas = [r["alpha"] for r in out["rows"]]
    assert alphas == sorted(alphas)
    assert any(abs(a) < 1e-12 for a in alphas)


def test_beta1_scan_gap_is_monotone_above_the_spectrum():
    ev = np.array([-3.0, -1.0, 0.5, 2.0])
    out = ms.beta1_scan(
        eigenvalues=ev,
        energy_upper=-22090.0,
        ecore=-22130.0,
        electrons=2,
        beta_1=0.0,
        sumsq_w=4.0,
        beta_grid=np.linspace(3.0 + 1e-6, 9.0, 13),
    )
    gaps = [r["E_gap"] for r in out["rows"]]
    assert all(b > a + 0.9 for a, b in zip(gaps, gaps[1:]))  # rising with dE_gap/db > 0


def test_beta1_scan_lambda_h1_is_piecewise_linear_with_a_kink():
    ev = np.array([-2.0, 1.0])
    out = ms.beta1_scan(
        eigenvalues=ev,
        energy_upper=-22095.0,
        ecore=-22130.0,
        electrons=1,
        beta_1=-1.0,
        sumsq_w=0.0,
        beta_grid=[2.0, 2.5, 3.0, 4.0],
    )
    lam1 = {r["beta_1"]: r["lambda_h1"] for r in out["rows"]}
    # Above the kink (b > 2) every eigenvalue is positive => lambda_h1 = sum(ev + b).
    assert lam1[2.0] == pytest.approx(3.0)  # |0| + |3|
    assert lam1[2.5] == pytest.approx(4.0)  # |0.5| + |3.5|
    assert lam1[4.0] == pytest.approx(7.0)  # |2| + |5|
    # Below the kink the negative eigenvalue costs twice its magnitude.
    low = ms.beta1_scan(
        eigenvalues=ev,
        energy_upper=-22095.0,
        ecore=-22130.0,
        electrons=1,
        beta_1=-1.0,
        sumsq_w=0.0,
        beta_grid=[-2.0, -1.5],
    )
    assert low["rows"][0]["lambda_h1"] == pytest.approx(5.0)  # |-4| + |-1|
    assert low["rows"][1]["lambda_h1"] == pytest.approx(4.0)  # |-3.5| + |-0.5|


def test_analyse_round_trip_on_synthetic_archive():
    rng = np.random.default_rng(5)
    w = rng.normal(scale=0.05, size=(2, 6, 3))
    h2 = rng.normal(scale=0.3, size=(2, 3))
    ev = rng.normal(size=5) * 0.4
    rep = ms.analyse(
        w=w,
        h2_i=h2,
        eigenvalues=ev,
        energy_upper=-22085.0,
        ecore=-22150.0,
        electrons=4,
        beta_1=1.5,
    )
    sens = rep["sensitivity"]
    assert math.isfinite(sens["Lambda"])
    # E_gap must sit inside (0, 2*Lambda) for lambda_eff to exist; this fixture's
    # absolute energies are chosen with a small Lambda, so pin the domain first.
    assert sens["E_gap"] > 0.0
    assert sens["lambda_h2"] == pytest.approx(ms.lambda_h2_norm(w, h2), rel=1e-12)
    md = ms.render_markdown(rep)
    assert "d lambda_eff / d E_gap" in md
