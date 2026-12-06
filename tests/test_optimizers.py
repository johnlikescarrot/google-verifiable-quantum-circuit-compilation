"""Tests for vqcc.optimizers (invsqrt, dqi, dfthcsos)."""

from __future__ import annotations

import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest

from vqcc.optimizers import (
    KickmixUnavailableError,
    cancel_adjacent_self_inverse_lines,
    compact_ancilla_qubits,
)
from vqcc.optimizers.dfthcsos_opt import (
    DFTHCModel,
    align_dead_angle_words,
    decode_angle_words,
    optimize_dfthcsos,
    optimize_orthogonal_gauge,
    purge_angle_files,
    refit_weights_slsqp,
)
from vqcc.optimizers.dqi_opt import (
    commute_disjoint_gates,
    has_z_pow,
    optimize_dqi,
    optimize_dqi_kmx_lines,
)
from vqcc.optimizers.invsqrt_opt import (
    frac_to_decimal,
    optimize_invsqrt,
    optimize_kmx_lines,
    optimize_rotations_from_probe,
    rotation_t_cost,
    solve_minimax_lp,
)


def test_invsqrt_minimax_lp_widens_margin_and_drops_redundant_rotation() -> None:
    rng = np.random.default_rng(42)
    n_x = 512
    # Two rotation bits: bit 0 has large bias +1e14, bit 1 is tiny noise
    bits = rng.integers(0, 2, size=(2, n_x), dtype=np.uint8)
    tol = np.full(n_x, 2.0e14, dtype=np.float64)
    # Initial residual err has +0.9e14 * bits[0] bias that minimax LP can cancel
    err = np.round(0.9e14 * bits[0] + rng.uniform(-0.3e14, 0.3e14, size=n_x))
    margin_before = float((tol - np.abs(err)).min())

    deltas, margin_after = solve_minimax_lp(err, bits, tol, active=[0, 1])
    assert margin_after > margin_before
    assert margin_after > 1.5e14
    assert deltas[0] == pytest.approx(-0.9e14, abs=0.4e14)


def test_invsqrt_optimize_rotations_from_probe_and_kmx_cleanup(tmp_path: Path) -> None:
    lines = [
        "REGISTER x",
        "APPEND_TO_REGISTER q0 x",
        "APPEND_TO_REGISTER q1 x",
        "X q2",
        "X q2",
        "Z_POW q0 0.0",
        "Z_POW q0 0.0625",
        "Z_POW q1 0.000001",
    ]
    cleaned, info = optimize_kmx_lines(lines)
    assert info["gates_cancelled"] == 2
    assert info["zero_rotations_removed"] == 1

    # Synthetic probe where rotation 1 (0.000001 half-turns) is tiny and droppable while improving rot_T
    n_x = 200
    bits = np.zeros((2, n_x), dtype=np.uint8)
    bits[0, :100] = 1
    bits[1, 50:150] = 1
    tol = np.full(n_x, 1.0e14, dtype=np.float64)
    # err has a shift on bits[0] + tiny contribution from bits[1]
    th1_units = 0.000001 / 2.0 * (2.0**64)
    err = 0.5e14 * bits[0] + th1_units * bits[1]

    new_lines, rot_rep = optimize_rotations_from_probe(cleaned, err, bits, tol, max_drop=1)
    assert new_lines is not None
    assert rot_rep["status"] == "ok"
    assert rot_rep["n_rot_after"] == 1
    assert rot_rep["rotation_t_after"] < rot_rep["rotation_t_before"]
    assert frac_to_decimal(Fraction(3, 8)) == "0.375"

    # Verify fallback .kmx optimization path on Python 3.14 without kickmix
    kmx_in = tmp_path / "invsqrt.kmx"
    kmx_out = tmp_path / "invsqrt_opt.kmx"
    kmx_in.write_text("\n".join(lines) + "\n", encoding="utf-8")
    res = optimize_invsqrt(kmx_in, kmx_out, enable_probe=False)
    assert res.improved is True
    assert kmx_out.is_file()


def test_dqi_gate_cancellation_and_ancilla_compaction(tmp_path: Path) -> None:
    lines = [
        "REGISTER S0",
        "APPEND_TO_REGISTER q0 S0",
        "APPEND_TO_REGISTER q1 S0",
        "X q2",
        "CX q0 q2",
        "CX q0 q2",
        "X q2",
        "PUSH_CONDITION if b0",
        "CCX q0 q1 q3",
        "CCX q0 q1 q3",
        "POP_CONDITION",
        "CX q0 q4",
        "CX q4 q1",
    ]
    assert has_z_pow(lines) is False
    assert has_z_pow([*lines, "Z_POW q0 0.125"]) is True

    opt_lines, info = optimize_dqi_kmx_lines(lines)
    # q2 and q3 gates all cancelled; q4 compacted to q2 -> qubits reduced from 5 to 3
    assert info["gates_cancelled"] == 6
    assert info["qubits_before"] == 5
    assert info["qubits_after"] == 3
    assert any("q2" in l for l in opt_lines)

    # Disjoint ancilla reuse across sequential blocks
    seq_lines = [
        "REGISTER S0",
        "APPEND_TO_REGISTER q0 S0",
        "CCX q0 q0 q1",
        "CCX q0 q0 q1",  # Wait: identical adjacent cancels; separate by X q0
    ]
    seq_lines = [
        "REGISTER S0",
        "APPEND_TO_REGISTER q0 S0",
        "X q1",
        "CX q1 q0",
        "X q1",
        "X q2",
        "CX q2 q0",
        "X q2",
    ]
    comp_lines, seq_info = optimize_dqi_kmx_lines(seq_lines)
    assert seq_info["qubits_before"] == 3
    assert seq_info["qubits_after"] == 2
    assert all("q2" not in l for l in comp_lines)

    # Commuting redraw preserves gate count
    redrawn, swaps = commute_disjoint_gates(
        ["CX q0 q1", "CX q2 q3", "X q4", "X q5"], seed=7, max_swaps=2
    )
    assert swaps >= 1
    assert len(redrawn) == 4

    kmx_in = tmp_path / "dqi.kmx"
    kmx_out = tmp_path / "dqi_opt.kmx"
    kmx_in.write_text("\n".join(seq_lines) + "\n", encoding="utf-8")
    res = optimize_dqi(kmx_in, kmx_out)
    assert res.improved is True
    assert kmx_out.is_file()


def test_dfthcsos_model_matches_official_dfthc_math_and_gauge_refit(tmp_path: Path) -> None:
    ver_dir = Path("downloads/competition/verifiers").resolve()
    if not ver_dir.is_dir():
        pytest.skip("downloads/competition/verifiers not present")
    if str(ver_dir) not in sys.path:
        sys.path.insert(0, str(ver_dir))
    from dfthcsos.scoreinfra.dfthc_math import evaluate_dfthc_vectors  # type: ignore

    rng = np.random.default_rng(123)
    N, R, B, C = 4, 2, 3, 2
    electrons = 4
    ecore = -1.5
    energy_upper = -2.0

    # Synthetic symmetric oei, 8-fold symmetric tei, symmetric S
    oei = rng.normal(size=(N, N))
    oei = 0.5 * (oei + oei.T)
    S = rng.normal(size=(N, N)) * 0.1
    S = 0.5 * (S + S.T)
    beta_1 = 0.2

    # Build a realizable 2-body tensor near the factorization so error_1, error_2 are small
    raw_u = rng.normal(size=(N + R * B, N))
    u_all = raw_u / np.linalg.norm(raw_u, axis=1, keepdims=True)
    w = rng.normal(size=(R, B, C)) * 0.25
    h2_i = rng.normal(size=(R, C)) * 0.3

    u_2b = u_all[N:].reshape(R, B, N)
    X_exact = np.einsum("rbc,rbp,rbq->rcpq", w, u_2b, u_2b)
    X_exact = np.tril(X_exact) + np.swapaxes(np.tril(X_exact, k=-1), -1, -2)
    diag = np.arange(N)
    tei = np.einsum("rcpq,rcst->pqst", X_exact, X_exact)
    tei[:, :, diag, diag] -= 0.5 * S[:, :, None]
    tei[diag, diag, :, :] -= 0.5 * S[None, :, :]
    # Symmetrize tei mildly and adjust oei so 1-body vectors match h1_prime eigenvectors
    h1_thc = oei - 0.5 * np.einsum("prrq->pq", tei)
    W_big = h2_i - np.sum(w, axis=1)
    h1_prime = (
        h1_thc
        - 0.5 * electrons * S
        + beta_1 * np.eye(N)
        - np.einsum("rc,rcpq->pq", W_big, X_exact)
    )
    _, evecs = np.linalg.eigh(0.5 * (h1_prime + h1_prime.T))
    u_all[:N] = evecs.T  # exact 1-body eigenvectors

    ref = {"oei": oei, "tei": tei, "electrons": electrons, "ecore": ecore}
    official = evaluate_dfthc_vectors(u_all, w, W_big, S, beta_1, ref, energy_upper=energy_upper)

    model = DFTHCModel(
        u_all=u_all,
        w_shape=(R, B, C),
        S=S,
        beta_1=beta_1,
        oei=oei,
        tei=tei,
        electrons=electrons,
        ecore=ecore,
        energy_upper=energy_upper,
    )
    ours = model.evaluate(w, h2_i, eps_smooth=0.0)

    assert ours["error_1"] == pytest.approx(official["error_1"], abs=1e-12)
    assert ours["error_2"] == pytest.approx(official["error_2"], abs=1e-8)
    assert ours["Lambda"] == pytest.approx(official["Lambda"], abs=1e-12)
    assert ours["E_gap"] == pytest.approx(official["E_gap"], abs=1e-12)
    assert ours["lambda_eff"] == pytest.approx(official["lambda_eff"], abs=1e-12)

    # Check Gram-preserving orthogonal gauge rotation lowers lambda_eff with <1e-8 Gram drift
    w_rot, h2_rot, g_info = optimize_orthogonal_gauge(
        model,
        w,
        h2_i,
        max_steps=15,
        drift_tol=1e-8,
        e_gap_min=0.01,
        lambda_min=0.01,
    )
    assert g_info["gram_drift"] < 1e-8
    assert g_info["gauge_accepted"] is True
    assert g_info["lambda_eff_after"] < g_info["lambda_eff_before"]

    # Check finite-difference accuracy of analytical gradients (away from zero residual)
    w_pert = w.copy()
    w_pert[0, 0, 0] += 0.05
    g_eval = model.evaluate_with_grads(w_pert, h2_i, eps_smooth=1e-4)
    eps_fd = 1e-7
    w_p = w_pert.copy()
    w_p[0, 1, 0] += eps_fd
    w_m = w_pert.copy()
    w_m[0, 1, 0] -= eps_fd
    fd_e2 = (
        model.evaluate(w_p, h2_i, eps_smooth=1e-4)["error_2"]
        - model.evaluate(w_m, h2_i, eps_smooth=1e-4)["error_2"]
    ) / (2.0 * eps_fd)
    assert g_eval["grad_w_e2"][0, 1, 0] == pytest.approx(fd_e2, rel=1e-5, abs=1e-7)

    fd_e1 = (
        model.evaluate(w_p, h2_i, eps_smooth=1e-4)["error_1"]
        - model.evaluate(w_m, h2_i, eps_smooth=1e-4)["error_1"]
    ) / (2.0 * eps_fd)
    assert g_eval["grad_w_e1"][0, 1, 0] == pytest.approx(fd_e1, rel=1e-5, abs=1e-7)

    fd_eff = (
        model.evaluate(w_p, h2_i, eps_smooth=1e-4)["lambda_eff"]
        - model.evaluate(w_m, h2_i, eps_smooth=1e-4)["lambda_eff"]
    ) / (2.0 * eps_fd)
    assert g_eval["grad_w_eff"][0, 1, 0] == pytest.approx(fd_eff, rel=1e-5, abs=1e-7)

    # Check SLSQP refit lowers lambda_eff while obeying constraints
    _, _, refit_info = refit_weights_slsqp(
        model,
        w,
        h2_i,
        schedule=((1e-4, 15),),
        error_1_max=0.019995,
        error_2_max=0.019995,
        e_gap_min=0.01,
        lambda_min=0.01,
    )
    assert refit_info["lambda_eff_after"] <= refit_info["lambda_eff_before"] + 1e-9

    # Check dead angle alignment preserves decoded vectors identically
    edges = np.array([[0, 1], [1, 2], [2, 3]], dtype=np.int64)
    words = np.array([[0, 0, 0], [0, 3, 2], [1, 0, 1]], dtype=np.int64)  # row 0 & 1 have theta_0=0 -> col 1 is dead (amp[0,1]=0)
    v_before, _ = decode_angle_words(words, edges, brot=4)
    aligned, n_changed = align_dead_angle_words(words, edges, brot=4)
    v_after, _ = decode_angle_words(aligned, edges, brot=4)
    assert n_changed >= 1
    assert np.allclose(v_before, v_after, atol=1e-12)

    # Check purge_angle_files cleans stale files without touching submission.npz
    dft_dir = tmp_path / "dfthcsos"
    dft_dir.mkdir()
    (dft_dir / "angle_k_0.kmb").write_bytes(b"a")
    (dft_dir / "angle_k_14.kmx").write_text("X q0\n")
    (dft_dir / "submission.npz").write_bytes(b"npz")
    removed = purge_angle_files(dft_dir)
    assert removed == 2
    assert (dft_dir / "submission.npz").is_file()
    assert not (dft_dir / "angle_k_0.kmb").exists()


def test_optimize_dfthcsos_stages_cleanly_and_handles_verifier_gate(tmp_path: Path) -> None:
    in_dir = tmp_path / "in_dft"
    out_dir = tmp_path / "out_dft"
    in_dir.mkdir()
    out_dir.mkdir()
    (in_dir / "angle_k_0.kmb").write_bytes(b"ANG0")
    np.savez(in_dir / "submission.npz", W=np.zeros((1, 1, 1)), H2_I=np.zeros((1, 1)))
    # Plant stale angle_k_9.kmb in out_dir
    (out_dir / "angle_k_9.kmb").write_bytes(b"STALE")

    class FakeRunner:
        class paths:
            verifiers_dir = tmp_path / "no_verifiers"

        def verify_dfthcsos(self, d, *, salt="", strict_margins=True):
            return {"status": "PASS", "cost": 244000000.0}

    res = optimize_dfthcsos(
        in_dir,
        out_dir,
        verifier_runner=FakeRunner(),
        run_gauge=False,
        run_refit=False,
        run_loader_cleanup=False,
    )
    assert res.task == "dfthcsos"
    assert not (out_dir / "angle_k_9.kmb").exists()
    assert (out_dir / "angle_k_0.kmb").is_file()
    assert (out_dir / "submission.npz").is_file()
    assert res.baseline_cost == 244000000.0


@pytest.mark.integration
def test_kickmix_unavailable_raises_or_runs() -> None:
    from vqcc.optimizers import import_kickmix

    if sys.version_info[:2] != (3, 13):
        with pytest.raises(KickmixUnavailableError):
            import_kickmix("downloads/competition/kickmix")
    else:
        k_dir = Path("downloads/competition/kickmix")
        if not (k_dir / "kickmix.so").is_file():
            pytest.skip("kickmix.so not present")
        km = import_kickmix(k_dir)
        assert hasattr(km, "Circuit")
        assert hasattr(km, "Simulator")
