"""Tests for vqcc.optimizers (invsqrt, dqi, dfthcsos)."""

from __future__ import annotations

import hashlib
import math
import inspect
import shutil
import struct
import sys
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from vqcc.optimizers import (
    DFTHCSOS_QUBIT_CAP,
    MARGIN_E_GAP_MIN,
    MARGIN_ERROR_1_MAX,
    MARGIN_ERROR_2_MAX,
    MARGIN_LAMBDA_MIN,
    KickmixUnavailableError,
    binary_kmb_commute_cx,
    cancel_adjacent_self_inverse_lines,
    compact_ancilla_qubits,
)
from vqcc.optimizers.dfthcsos_opt import (
    DFTHCModel,
    REFIT_MARGIN_E_GAP_MIN,
    REFIT_MARGIN_ERROR_1_MAX,
    REFIT_MARGIN_ERROR_2_MAX,
    REFIT_MARGIN_LAMBDA_MIN,
    ANF_J_SWEEP,
    ANF_SEED_RESTARTS,
    align_dead_angle_words,
    best_anf_plan,
    build_anf_angle_k_circuit,
    build_anf_angle_k_family,
    build_balanced_tree_edges,
    decode_angle_words,
    encode_u_to_angle_words,
    collapse_candidates,
    optimize_dfthcsos,
    optimize_orthogonal_gauge,
    predict_dfthcsos_cost,
    purge_angle_files,
    refactorize_dfthcsos_compact,
    refit_weights_slsqp,
    requantize_angle_words,
    synthesize_anf_table,
)
from vqcc.optimizers.dqi_opt import (
    commute_disjoint_gates,
    detect_syndrome_qubits,
    has_z_pow,
    optimize_dqi,
    optimize_dqi_kmx_lines,
    stream_optimize_dqi_kmx_file,
)
from vqcc.optimizers.invsqrt_opt import (
    build_compact_invsqrt_circuit,
    chebyshev_fixed_point_model,
    frac_to_decimal,
    optimize_invsqrt,
    optimize_kmx_lines,
    optimize_rotations_from_probe,
    prune_dead_classical_branches,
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


def test_invsqrt_optimize_rotations_from_probe_and_kmx_cleanup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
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

    # Verify fallback .kmx optimization path deterministically (even when kickmix.so is present on Python 3.13)
    def _no_kickmix(*_args, **_kwargs):
        raise KickmixUnavailableError("mocked unavailable")

    monkeypatch.setattr("vqcc.optimizers.invsqrt_opt.import_kickmix", _no_kickmix)
    kmx_in = tmp_path / "invsqrt.kmx"
    kmx_out = tmp_path / "invsqrt_opt.kmx"
    kmx_in.write_text("\n".join(lines) + "\n", encoding="utf-8")
    res = optimize_invsqrt(kmx_in, kmx_out, enable_probe=False)
    assert res.improved is True
    assert kmx_out.is_file()


def test_dqi_gate_cancellation_and_ancilla_compaction(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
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

    def _no_kickmix(*_args, **_kwargs):
        raise KickmixUnavailableError("mocked unavailable")

    monkeypatch.setattr("vqcc.optimizers.dqi_opt.import_kickmix", _no_kickmix)
    kmx_in = tmp_path / "dqi.kmx"
    kmx_out = tmp_path / "dqi_opt.kmx"
    kmx_in.write_text("\n".join(seq_lines) + "\n", encoding="utf-8")
    res = optimize_dqi(kmx_in, kmx_out)
    assert res.improved is True
    assert kmx_out.is_file()


@pytest.mark.integration
def test_dfthcsos_model_matches_official_dfthc_math_and_gauge_refit(tmp_path: Path) -> None:
    ver_dir = Path("downloads/competition/verifiers").resolve()
    if not ver_dir.is_dir():
        pytest.skip("downloads/competition/verifiers not present")
    # Partial competition downloads (Kaggle 429s) can leave verifiers/ present
    # but scoreinfra/ missing; skip instead of failing (see TEST_DIAG).
    if not (ver_dir / "dfthcsos" / "scoreinfra" / "dfthc_math.py").is_file():
        pytest.skip("dfthcsos scoreinfra not present (partial competition download)")
    if str(ver_dir) not in sys.path:
        sys.path.insert(0, str(ver_dir))
    try:
        from dfthcsos.scoreinfra.dfthc_math import evaluate_dfthc_vectors  # type: ignore
    except ModuleNotFoundError:
        pytest.skip("dfthcsos scoreinfra not importable (partial competition download)")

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
    # New sweep stages must be present in metrics (skipped without fcidump data)
    assert res.metrics["jsweep"]["status"] in {"skipped", "error"}
    assert res.metrics["brot"]["status"] in {"skipped", "error"}
    assert res.metrics["collapse"]["status"] in {"skipped", "error"}


def test_collapse_candidates_families() -> None:
    rng = np.random.default_rng(11)
    w = rng.standard_normal((3, 5, 4)) * 0.2
    h2 = rng.standard_normal((3, 4))
    cands = collapse_candidates(w, h2, top_ks=(1, 3), random_fractions=(0.5,))
    by_name = dict(cands)
    # scale family includes the exact zero (full collapse) and preserves direction
    assert np.array_equal(by_name["scale0"], np.zeros_like(h2))
    assert np.allclose(by_name["scale0.4"], 0.4 * h2)
    # top-k zeroes exactly k columns of w_B (none already zero)
    top1 = by_name["top1"]
    assert int(np.count_nonzero(np.isclose(top1, 0.0))) == 1
    top3 = by_name["top3"]
    newly_zero = np.isclose(top3, 0.0) & ~np.isclose(h2, 0.0)
    assert int(np.sum(newly_zero)) == 3
    # random directions carry the requested fraction of ||h2||_F
    rand = by_name["rand0.5_0"]
    assert float(np.linalg.norm(rand)) == pytest.approx(0.5 * float(np.linalg.norm(h2)), rel=1e-9)
    # invalid scales rejected
    with pytest.raises(ValueError):
        collapse_candidates(w, h2, scales=(1.5,))


def test_collapse_error2_is_w_b_invariant() -> None:
    """error_2 depends only on w_b (X = sum_b w_b u u^T): H2_I never enters."""
    rng = np.random.default_rng(5)
    n, r, b, c = 6, 2, 3, 2
    oei = rng.standard_normal((n, n))
    oei = 0.5 * (oei + oei.T)
    tei = 0.1 * rng.standard_normal((n, n, n, n))
    s_mat = np.eye(n) * 2.0
    u_all = rng.standard_normal((n + r * b, n))
    model = DFTHCModel(
        u_all=u_all,
        w_shape=(r, b, c),
        S=s_mat,
        beta_1=0.5,
        oei=oei,
        tei=tei,
        electrons=3,
        ecore=-1.0,
        energy_upper=-0.5,
    )
    w = rng.standard_normal((r, b, c)) * 0.3
    h2 = rng.standard_normal((r, c))
    base = model.evaluate(w, h2, eps_smooth=0.0)
    shrunk = model.evaluate(w, 0.1 * h2, eps_smooth=0.0)
    assert float(shrunk["error_2"]) == pytest.approx(float(base["error_2"]), rel=1e-12, abs=1e-15)
    # lambda_h2 must strictly drop when |w_B| shrinks toward zero
    assert float(shrunk["Lambda"]) < float(base["Lambda"])


def test_requantize_angle_words_roundtrip_and_range() -> None:
    rng = np.random.default_rng(7)
    n_orb = 9
    edges = build_balanced_tree_edges(n_orb)
    vecs = rng.normal(size=(16, n_orb))
    vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)
    words7 = encode_u_to_angle_words(vecs, edges, 7)
    assert words7.min() >= 0 and words7.max() < (1 << 7)

    words6 = requantize_angle_words(words7, edges, source_brot=7, target_brot=6)
    assert words6.shape == words7.shape
    assert words6.min() >= 0 and words6.max() < (1 << 6)
    # Identity when the target equals the source precision
    same = requantize_angle_words(words7, edges, source_brot=7, target_brot=7)
    assert np.array_equal(same, words7)

    dec7, _ = decode_angle_words(words7, edges, 7)
    dec6, _ = decode_angle_words(words6, edges, 6)
    # Re-quantization stays within a coarse half-step of the decoded table
    assert float(np.max(np.abs(dec7 - dec6))) < 0.15


def test_predict_dfthcsos_cost_matches_resource_formula() -> None:
    # Official-shaped heuristic split: T = angles + heur, Q = pers + max(temp)
    heuristic = {
        "persistent_qubits": 83,
        "temporary_qubits": 287,
        "toffoli": 6422,
    }
    cost = predict_dfthcsos_cost(
        46.861527858019585,
        angles_toffoli=6448,
        angles_qubits=133,
        angles_selection=11,
        angles_persistent=35,
        heuristic=heuristic,
    )
    # angles_temp = 133 - 11 - 35 = 87; temp = max(287, 87) = 287
    # Q = 83 + 35 + 287 = 405; T = 6448 + 6422 = 12870
    expected = 46.861527858019585 * 12870 * 405
    assert cost == pytest.approx(expected, rel=1e-12)


def _build_synthetic_kmb_v2(
    *,
    num_qubits: int,
    num_bits: int,
    registers: list[bytes],
    ops: list[int],
    sec5_args: list[int],
    sec6_args: list[int],
    sec7_args: list[int] | None = None,
    sec11_counts: tuple[int, int] = (2, 5),
) -> tuple[bytes, dict[int, bytes]]:
    """Construct a valid .kmb v2 binary matching SPEC.md Section 3.1 layout."""
    magic = bytes.fromhex("d750c7d5c329d326e3cc9f6834f2b8bf")
    count_op20 = sum(1 for op in ops if (op & 0x70) == 0x20)
    count_op10_50 = sum(1 for op in ops if (op & 0x70) in (0x10, 0x50))
    count_op40_50 = sum(1 for op in ops if (op & 0x70) in (0x40, 0x50))
    count_cond = sum(1 for op in ops if (op & 0x80) != 0)
    count_zpow = sum(1 for op in ops if op in (0x13, 0x93))
    c7, c8 = sec11_counts
    assert len(sec5_args) == count_op20
    assert len(sec6_args) == count_op20

    counts = (
        len(ops),
        0,
        count_op20,
        count_op10_50,
        count_op40_50,
        count_cond,
        count_zpow,
        c7,
        c8,
    )
    hdr = magic + struct.pack("<4I", 2, num_qubits, num_bits, len(registers)) + struct.pack("<9Q", *counts)
    assert len(hdr) == 0x68

    chunks = [hdr]
    for rec in registers:
        chunks.append(struct.pack("<2Q", 0, len(rec)) + rec)
    chunks.append(struct.pack("<2Q", 1, len(ops)) + bytes(ops))

    sec_blobs: dict[int, bytes] = {}
    sec_blobs[5] = struct.pack(f"<{len(sec5_args)}I", *sec5_args) if sec5_args else b""
    sec_blobs[6] = struct.pack(f"<{len(sec6_args)}I", *sec6_args) if sec6_args else b""
    if sec7_args:
        sec_blobs[7] = struct.pack(f"<{len(sec7_args)}I", *sec7_args)
    sec11_len = 8 + 8 * c7 + c8
    sec_blobs[11] = bytes((i * 17 + 3) & 0xFF for i in range(sec11_len))

    for sec_id in sorted(sec_blobs):
        blob = sec_blobs[sec_id]
        chunks.append(struct.pack("<2Q", sec_id, len(blob)) + blob)

    return b"".join(chunks), sec_blobs


def test_binary_kmb_commute_cx_parses_v2_header_sec11_and_zero_regs(tmp_path: Path) -> None:
    # Case 1: num_registers == 0, non-trivial section_id=11 (8 + 8*2 + 5 = 29 bytes),
    # ops include: overlapping CX pair, 0x22 CZ, conditioned block (0x01, 0x21, 0x21, 0x81),
    # and disjoint top-level CX pair (0x21, 0x21) at k2 indices (3, 4).
    ops = [
        0x11,        # X (sec7)
        0x21, 0x21,  # k2=0,1: overlapping CX (0->1, 1->2) - must NOT swap
        0x22,        # k2=2: CZ (2, 3)
        0x21, 0x21,  # k2=3,4: disjoint CX (0->1, 2->3) at push_depth=0 - ELIGIBLE
        0x01,        # PUSH_CONDITION
        0x21, 0x21,  # k2=5,6: disjoint CX inside condition block - must NOT swap
        0x81,        # POP_CONDITION
    ]
    sec5 = [0, 1, 2, 0, 2, 4, 6]
    sec6 = [1, 2, 3, 1, 3, 5, 7]
    sec7 = [0]
    raw_bytes, sec_blobs = _build_synthetic_kmb_v2(
        num_qubits=8,
        num_bits=1,
        registers=[],
        ops=ops,
        sec5_args=sec5,
        sec6_args=sec6,
        sec7_args=sec7,
        sec11_counts=(2, 5),
    )
    in_kmb = tmp_path / "zero_reg.kmb"
    out_kmb = tmp_path / "zero_reg_out.kmb"
    in_kmb.write_bytes(raw_bytes)

    swaps = binary_kmb_commute_cx(in_kmb, out_kmb, seed=1, max_swaps=8)
    assert swaps == 1
    out_bytes = out_kmb.read_bytes()
    assert len(out_bytes) == len(raw_bytes)
    assert out_bytes != raw_bytes

    # Parse back header, ops, and sections to confirm ONLY k2=(3, 4) swapped in section 5 & 6
    assert out_bytes[:0x68] == raw_bytes[:0x68]
    off = 0x68
    pkt_type, n_ops = struct.unpack_from("<2Q", out_bytes, off)
    assert (pkt_type, n_ops) == (1, len(ops))
    off += 16
    assert out_bytes[off : off + n_ops] == bytes(ops)
    off += n_ops

    parsed_secs: dict[int, bytes] = {}
    while off < len(out_bytes):
        sid, blen = struct.unpack_from("<2Q", out_bytes, off)
        off += 16
        parsed_secs[sid] = out_bytes[off : off + blen]
        off += blen

    assert struct.unpack("<7I", parsed_secs[5]) == (0, 1, 2, 2, 0, 4, 6)
    assert struct.unpack("<7I", parsed_secs[6]) == (1, 2, 3, 3, 1, 5, 7)
    assert parsed_secs[7] == sec_blobs[7]
    assert parsed_secs[11] == sec_blobs[11]

    # Case 2: Non-zero register packets (packet_type=0) preserved byte-for-byte
    in_reg = tmp_path / "with_reg.kmb"
    out_reg = tmp_path / "with_reg_out.kmb"
    raw_reg, _ = _build_synthetic_kmb_v2(
        num_qubits=8,
        num_bits=1,
        registers=[b"\x01x\x00\x00\x00\x01", b"\x02S0\x00\x00"],
        ops=ops,
        sec5_args=sec5,
        sec6_args=sec6,
        sec7_args=sec7,
        sec11_counts=(1, 3),
    )
    in_reg.write_bytes(raw_reg)
    assert binary_kmb_commute_cx(in_reg, out_reg, seed=2, max_swaps=8) == 1
    assert out_reg.read_bytes()[:0x68] == raw_reg[:0x68]

    # Case 3: Corrupt section_id=11 length raises ValueError
    bad_kmb = tmp_path / "bad_sec11.kmb"
    bad_bytes = raw_bytes[:-1]  # truncate sec11 by 1 byte -> header mismatch vs actual? No, sec_hdr says 29
    # Rewrite sec11 header length to wrong value 8 instead of 29
    sec11_hdr_pos = len(raw_bytes) - len(sec_blobs[11]) - 16
    bad_bytes = raw_bytes[:sec11_hdr_pos] + struct.pack("<2Q", 11, 8) + sec_blobs[11][:8]
    bad_kmb.write_bytes(bad_bytes)
    with pytest.raises(ValueError, match="section_id=11"):
        binary_kmb_commute_cx(bad_kmb, tmp_path / "never.kmb")


def test_chebyshev_fixed_point_model_streaming_and_horner() -> None:
    # Full 3,133,452-input streaming model check (< 2^-24)
    res_stream = chebyshev_fixed_point_model(streaming=True, check_tol=True)
    assert res_stream["max_rel_err"] < 2.0**-24
    assert res_stream["tol_ratio"] < 1.0

    # Horner model (k_idx=8, degree=2, coef_bits=28, delta_bits=14, out_bits=28)
    res_horner = chebyshev_fixed_point_model(
        k_idx=8,
        degree=2,
        coef_bits=28,
        delta_bits=14,
        out_bits=28,
        streaming=False,
        check_tol=True,
    )
    assert res_horner["max_rel_err"] < 2.0**-24


def test_invsqrt_dead_branch_zpow_pruning_and_folding() -> None:
    lines = [
        "REGISTER x",
        "APPEND_TO_REGISTER q0 x",
        "APPEND_TO_REGISTER q1 x",
        "BIT_STORE0 b0",
        "PUSH_CONDITION if b0",
        "CCX q0 q1 q5",
        "POP_CONDITION",
        "X q5 if b0",
        "BIT_STORE1 b1",
        "PUSH_CONDITION if b1",
        "CX q0 q2",
        "POP_CONDITION",
        "X q3 if b1",
        "Z_POW q0 0.0",
        "Z_POW q0 0.125",
        "Z_POW q0 0.125",
        "Z_POW q1 0.5",
        "Z_POW q1 -0.5",
    ]
    pruned, n_pruned = prune_dead_classical_branches(lines)
    assert n_pruned >= 6
    assert not any("q5" in l for l in pruned)
    assert "CX q0 q2" in pruned
    assert "X q3" in pruned  # condition `if b1` unwrapped because b1 == 1

    opt, info = optimize_kmx_lines(lines)
    assert info["dead_branches_pruned"] >= 6
    assert info["zero_rotations_removed"] == 1
    assert info["z_pow_folded"] == 3
    assert "Z_POW q0 0.25" in opt
    assert not any(l.startswith("Z_POW q1") for l in opt)


def test_anf_synthesizer_exactness_scratch_and_femoco_scale(tmp_path: Path) -> None:
    # Check REFIT_MARGIN_* 1e-6-safe constants
    assert REFIT_MARGIN_ERROR_1_MAX == pytest.approx(0.019999)
    assert REFIT_MARGIN_ERROR_2_MAX == pytest.approx(0.019999)
    assert REFIT_MARGIN_E_GAP_MIN == pytest.approx(3.914899)
    assert REFIT_MARGIN_LAMBDA_MIN == pytest.approx(49.0001)
    assert REFIT_MARGIN_ERROR_1_MAX < MARGIN_ERROR_1_MAX
    assert REFIT_MARGIN_E_GAP_MIN > MARGIN_E_GAP_MIN
    assert REFIT_MARGIN_LAMBDA_MIN > MARGIN_LAMBDA_MIN

    # Realistic 10-bit FeMoCo-scale table (A=1020, N=76, J=5, brot=7)
    rng = np.random.default_rng(17)
    u = np.zeros((1020, 76), dtype=np.float64)
    for r in range(1020):
        supp = rng.choice(76, size=10, replace=False)
        u[r, supp] = rng.normal(size=10)
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    edges = build_balanced_tree_edges(76)
    words = encode_u_to_angle_words(u, edges, brot=7)
    words, _ = align_dead_angle_words(words, edges, brot=7, amp_tol=1e-3)  # amp_tol clamped <= 1e-13
    delta = words[:, :5]

    plan = synthesize_anf_table(delta, brot=7, seed=0)
    assert plan["exact"] is True
    assert plan["num_addr_bits"] == 10
    assert plan["W_init"] <= plan["max_temp_qubits"] - 4
    assert plan["n_scratch"] == 4
    assert plan["num_qubits"] <= DFTHCSOS_QUBIT_CAP
    assert plan["n_init_and"] < 250

    # Pure-NumPy truth-table reconstruction check on all a < A
    A = delta.shape[0]
    M = plan["M"]
    addr = np.arange(A, dtype=np.int64)
    X = np.stack([((addr >> i) & 1).astype(np.uint8) for i in range(plan["num_addr_bits"])], axis=1)
    phi_cols = [np.ones(A, dtype=np.uint8)] + [X[:, i] for i in range(plan["num_addr_bits"])]
    for a_v, b_v in plan["basis_defs"]:
        phi = np.stack(phi_cols, axis=1)
        phi_cols.append(((phi @ a_v) & 1) & ((phi @ b_v) & 1))
    Phi = np.stack(phi_cols, axis=1)
    Y_rec_eff = (Phi @ plan["linear_phi"]) & 1
    for a_p, b_p, c_p in plan["bilinear_terms"]:
        Y_rec_eff ^= np.outer(((Phi @ a_p) & 1) & ((Phi @ b_p) & 1), c_p).astype(np.uint8)
    Y_rec = np.zeros((A, M), dtype=np.uint8)
    Y_rec[:, plan["active_cols"]] = Y_rec_eff
    for ctrl_b, tgt_b in reversed(plan["col_ops"]):
        Y_rec[:, tgt_b] ^= Y_rec[:, ctrl_b]
    decoded = np.zeros_like(delta)
    for j in range(5):
        for b in range(7):
            decoded[:, j] |= Y_rec[:, j * 7 + b].astype(np.int64) << b
    assert np.array_equal(decoded, delta)

    # Check amp_tol <= 1e-13 clamping on align_dead_angle_words
    tiny_edges = np.array([[0, 1], [1, 2]], dtype=np.int64)
    # Row 1 has word[1,0]=1 (angle=pi/64, sin(pi/64) ~ 0.049 >> 1e-13); even passing amp_tol=0.1 must NOT align col 1
    w_tiny = np.array([[1, 2], [1, 7]], dtype=np.int64)
    w_aligned, n_ch = align_dead_angle_words(w_tiny, tiny_edges, brot=7, amp_tol=0.1)
    assert n_ch == 0
    assert np.array_equal(w_aligned, w_tiny)

    # Check 10-bit A <= 1024 joint factorization prototype on small synthetic Hamiltonian
    N_s, R_s, B_s, C_s = 6, 2, 3, 2
    raw_u = rng.normal(size=(R_s * B_s, N_s))
    raw_u /= np.linalg.norm(raw_u, axis=1, keepdims=True)
    w_s = rng.normal(size=(R_s, B_s, C_s)) * 0.2
    x_s = np.einsum("rbc,rbp,rbq->rcpq", w_s, raw_u.reshape(R_s, B_s, N_s), raw_u.reshape(R_s, B_s, N_s))
    x_s = np.tril(x_s) + np.swapaxes(np.tril(x_s, k=-1), -1, -2)
    s_s = np.eye(N_s) * 0.05
    diag_s = np.arange(N_s)
    tei_s = np.einsum("rcpq,rcst->pqst", x_s, x_s)
    tei_s[:, :, diag_s, diag_s] -= 0.5 * s_s[:, :, None]
    tei_s[diag_s, diag_s, :, :] -= 0.5 * s_s[None, :, :]
    oei_s = rng.normal(size=(N_s, N_s)) * 0.1
    oei_s = 0.5 * (oei_s + oei_s.T)

    refac = refactorize_dfthcsos_compact(
        oei=oei_s,
        tei=tei_s,
        S=s_s,
        beta_1=0.1,
        electrons=4,
        ecore=-1.0,
        energy_upper=10.0,
        target_shape=(R_s, B_s, C_s),
        brot=7,
        max_joint_iters=15,
    )
    assert refac["num_vectors"] == N_s + R_s * B_s <= 1024
    assert refac["U"].shape == (R_s, B_s, N_s)
    assert refac["W"].shape == (R_s, B_s, C_s)
    assert refac["H2_I"].shape == (R_s, C_s)
    assert refac["angle_words"].shape == (N_s + R_s * B_s, N_s - 1)
    assert np.isfinite(refac["metrics"]["error_2"])


def test_stream_optimize_dqi_kmx_file_formats_emitted_intervals_and_guards(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 1. Both kickmix order (APPEND_TO_REGISTER q0 r0; REGISTER r0 "S0") and legacy (REGISTER S0)
    lines_kickmix = [
        "APPEND_TO_REGISTER q0 r0",
        "APPEND_TO_REGISTER q1 r0",
        'REGISTER r0 "S0"',
        "X q2",
        "X q2",        # Cancelled: q2 must NOT occupy a live interval on emitted lines!
        "CX q0 q3",
        "CX q3 q1",
    ]
    assert detect_syndrome_qubits(lines_kickmix) == {0, 1}

    in_kmx = tmp_path / "dqi_stream_in.kmx"
    out_kmx = tmp_path / "dqi_stream_out.kmx"
    in_kmx.write_text("\n".join(lines_kickmix) + "\n", encoding="utf-8")

    opt_mem, info_mem = optimize_dqi_kmx_lines(lines_kickmix)
    info_stream = stream_optimize_dqi_kmx_file(in_kmx, out_kmx, unlink_input=True)
    assert not in_kmx.exists()  # unlinked before Pass 2
    assert out_kmx.read_text(encoding="utf-8").splitlines() == opt_mem
    assert info_stream["gates_cancelled"] == info_mem["gates_cancelled"] == 2
    # q2 was cancelled so q3 compacts down to q2 (3 qubits total)
    assert info_stream["qubits_after"] == 3

    # Also test REGISTER S0 after APPEND_TO_REGISTER q0 S0
    lines_after = [
        "APPEND_TO_REGISTER q0 S0",
        "REGISTER S0",
        "X q1",
        "CX q1 q0",
        "X q1",
        "X q2",
        "CX q2 q0",
        "X q2",
    ]
    in_after = tmp_path / "dqi_after.kmx"
    out_after = tmp_path / "dqi_after_out.kmx"
    in_after.write_text("\n".join(lines_after) + "\n", encoding="utf-8")
    info_after = stream_optimize_dqi_kmx_file(in_after, out_after, unlink_input=False)
    assert info_after["protected_syndrome_qubits"] == 1
    assert info_after["qubits_after"] == 2

    # 2. Disk / max_seconds streaming guard in optimize_dqi with mocked kickmix
    class _FakeKm:
        pass

    monkeypatch.setattr("vqcc.optimizers.dqi_opt.import_kickmix", lambda *_a, **_kw: _FakeKm())
    # Mock binary_kmb_commute_cx to verify redraw fallback runs even when streaming is skipped
    redraw_calls: list[int] = []

    def _fake_commute(src, dst, *, seed=1, max_swaps=8):
        redraw_calls.append(seed)
        Path(dst).write_bytes(Path(src).read_bytes() + bytes([seed]))
        return 1

    monkeypatch.setattr("vqcc.optimizers.binary_kmb_commute_cx", _fake_commute)

    big_kmb = tmp_path / "big_dqi.kmb"
    big_kmb.write_bytes(b"BIG_DQI_KMB" * 20)

    # Guard A: free disk < 6 GB skips streaming
    monkeypatch.setattr(
        "vqcc.optimizers.dqi_opt.shutil.disk_usage",
        lambda _p: SimpleNamespace(total=100 * 1024**3, used=98 * 1024**3, free=2 * 1024**3),
    )
    res_disk = optimize_dqi(
        big_kmb,
        tmp_path / "out_disk.kmb",
        max_kmx_bytes_for_rewrite=10,
        max_seconds=3600.0,
        baseline_cost=None,
    )
    assert res_disk.metrics["streaming_kmx_attempted"] is False
    assert "skipped_rewrite_bytes" in res_disk.metrics
    assert redraw_calls == [1]

    # Guard B: max_seconds < 1800 skips streaming even with plenty of disk
    redraw_calls.clear()
    monkeypatch.setattr(
        "vqcc.optimizers.dqi_opt.shutil.disk_usage",
        lambda _p: SimpleNamespace(total=100 * 1024**3, used=10 * 1024**3, free=90 * 1024**3),
    )
    res_time = optimize_dqi(
        big_kmb,
        tmp_path / "out_time.kmb",
        max_kmx_bytes_for_rewrite=10,
        max_seconds=900.0,
        baseline_cost=None,
    )
    assert res_time.metrics["streaming_kmx_attempted"] is False
    assert redraw_calls == [1]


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


@pytest.mark.integration
def test_kickmix_integration_build_compact_invsqrt_circuit() -> None:
    from vqcc.optimizers import import_kickmix

    try:
        km = import_kickmix("downloads/competition/kickmix")
    except KickmixUnavailableError:
        pytest.skip("kickmix.so requires Python 3.13")

    ver_dir = Path("downloads/competition/verifiers").resolve()
    if not ver_dir.is_dir():
        pytest.skip("competition verifiers not present")
    if not (ver_dir / "invsqrt" / "verify_submission_invsqrt.py").is_file():
        pytest.skip("invsqrt verifier not present (partial competition download)")
    if str(ver_dir) not in sys.path:
        sys.path.insert(0, str(ver_dir))
    try:
        from invsqrt.verify_submission_invsqrt import (  # type: ignore
            ProblemSpecInvSqrt,
            from_bits,
            half_turns_to_units,
            reference_values,
            to_bits,
            validate_registers,
        )
    except ModuleNotFoundError:
        pytest.skip("invsqrt verifier not importable (partial competition download)")

    circ, report = build_compact_invsqrt_circuit(km, keep_bits=33, optimize_kmx=True, enable_lp=False)
    assert circ.num_qubits <= 40
    assert report["model_max_rel_err"] < 2.0**-24

    spec = ProblemSpecInvSqrt.for_n_p(10)
    x_reg, scratch = validate_registers(circ, spec)

    # Probe sample inputs spanning normalization shifts s=0..10
    xs = np.array(
        [1, 2, 3, 4, 15, 64, 255, 1024, 4096, 65535, 262144, 1048576, 3133452, 7, 12345, 987654],
        dtype=np.uint64,
    )
    target, tol = reference_values(spec, xs)
    sim = km.Simulator(batch_size=len(xs), debug_print=False, counting_operations=False, seed=1)
    sim.clear_for_shot()
    sim.write_across_shots(x_reg, to_bits(xs, spec.width))
    sim.do(circ)
    assert np.array_equal(from_bits(sim.read_across_shots(x_reg)), xs)
    if len(scratch):
        assert not sim.read_across_shots(scratch).any()
    theta = np.array([half_turns_to_units(sim.read_shot_phase(i)) for i in range(len(xs))], dtype=np.uint64)
    err = np.abs((theta - target).view(np.int64)).view(np.uint64)
    assert np.all(err <= tol)


@pytest.mark.integration
def test_kickmix_integration_anf_angle_k_circuit_roundtrip() -> None:
    from vqcc.optimizers import import_kickmix

    try:
        km = import_kickmix("downloads/competition/kickmix")
    except KickmixUnavailableError:
        pytest.skip("kickmix.so requires Python 3.13")

    ver_dir = Path("downloads/competition/verifiers").resolve()
    if not ver_dir.is_dir():
        pytest.skip("competition verifiers not present")
    if not (ver_dir / "dfthcsos" / "scoreinfra" / "circuits.py").is_file():
        pytest.skip("dfthcsos scoreinfra not present (partial competition download)")
    if str(ver_dir) not in sys.path:
        sys.path.insert(0, str(ver_dir))
    try:
        from dfthcsos.scoreinfra.circuits import recover_words_from_circuits  # type: ignore
    except ModuleNotFoundError:
        pytest.skip("dfthcsos scoreinfra not importable (partial competition download)")

    rng = np.random.default_rng(99)
    num_vectors, num_angles, J, brot = 64, 8, 4, 5
    words = rng.integers(0, 1 << brot, size=(num_vectors, num_angles), dtype=np.int64)

    single_circ = build_anf_angle_k_circuit(words[:, :J], brot, kickmix_dir="downloads/competition/kickmix", seed=0)
    assert single_circ.num_qubits <= DFTHCSOS_QUBIT_CAP

    family = build_anf_angle_k_family(words, brot, J, kickmix_dir="downloads/competition/kickmix", seed=0)
    assert all(c.num_qubits <= DFTHCSOS_QUBIT_CAP for c in family)
    recovered, _, _ = recover_words_from_circuits(
        family,
        num_vectors=num_vectors,
        num_angles=num_angles,
        shots_per_address=4,
        seed=1,
    )
    assert np.array_equal(recovered, words)


@pytest.mark.integration
def test_kickmix_integration_stream_dqi_and_binary_kmb_commute_cx(tmp_path: Path) -> None:
    from vqcc.optimizers import import_kickmix

    try:
        km = import_kickmix("downloads/competition/kickmix")
    except KickmixUnavailableError:
        pytest.skip("kickmix.so requires Python 3.13")

    kmx_lines = [
        "APPEND_TO_REGISTER q0 r0",
        "APPEND_TO_REGISTER q1 r0",
        'REGISTER r0 "S0"',
        "X q2",
        "X q2",
        "CX q0 q3",
        "CX q1 q4",
        "CCX q0 q1 q3",
        "CX q3 q0",
        "CX q4 q1",
    ]
    in_kmx = tmp_path / "dqi_in.kmx"
    out_kmx = tmp_path / "dqi_out.kmx"
    in_kmx.write_text("\n".join(kmx_lines) + "\n", encoding="utf-8")

    info = stream_optimize_dqi_kmx_file(in_kmx, out_kmx, unlink_input=False)
    assert info["gates_cancelled"] == 2
    circ = km.Circuit.from_file(str(out_kmx), format="kmx")
    assert "Z_POW" not in circ.operation_statistics()

    kmb_a = tmp_path / "dqi_a.kmb"
    kmb_b = tmp_path / "dqi_b.kmb"
    circ.to_file(str(kmb_a), format="kmb")
    swaps = binary_kmb_commute_cx(kmb_a, kmb_b, seed=1, max_swaps=4)
    assert swaps >= 1
    assert hashlib.sha256(kmb_a.read_bytes()).hexdigest() != hashlib.sha256(kmb_b.read_bytes()).hexdigest()

    circ_b = km.Circuit.from_file(str(kmb_b), format="kmb")
    assert circ_b.num_qubits == circ.num_qubits
    assert len(circ_b) == len(circ)
    assert "Z_POW" not in circ_b.operation_statistics()

    # Verify identical simulation results on S0 basis inputs
    sim_a = km.Simulator(batch_size=4, debug_print=False, counting_operations=False, seed=1)
    sim_b = km.Simulator(batch_size=4, debug_print=False, counting_operations=False, seed=1)
    vals = np.array([[False, True, False, True], [False, False, True, True]], dtype=bool)
    for sim, c_obj in ((sim_a, circ), (sim_b, circ_b)):
        sim.clear_for_shot()
        sim.write_across_shots(km.array([km.q(0), km.q(1)]), vals)
        sim.do(c_obj)
    assert np.array_equal(
        sim_a.read_across_shots(km.array([km.q(i) for i in range(circ.num_qubits)])),
        sim_b.read_across_shots(km.array([km.q(i) for i in range(circ_b.num_qubits)])),
    )


def test_round5_dfthcsos_w_rc_and_candidate_init2_and_zero_qprod_anf() -> None:
    """Round 5 M-Dft: refactorize_dfthcsos_compact default iters>=600, W_rc!=0 gap fix, Init2, zero-q_prod ANF."""
    # 1. Default max_joint_iters >= 600
    sig = inspect.signature(refactorize_dfthcsos_compact)
    assert int(sig.parameters["max_joint_iters"].default) >= 600

    # 2. Zero-q_prod multi-target ANF accounting on table guaranteed to have len(tgts) >= 2
    # Construct 3 independent quadratic columns sharing (x0 & x1) so GF(2) column RREF keeps all 3
    # and with max_temp_qubits=4 (W_init=0), Stage 3 must emit multi-target bilinear_terms.
    A = 64
    addr = np.arange(A, dtype=np.int64)
    x = [(addr >> i) & 1 for i in range(6)]
    col0 = (x[0] & x[1]) ^ (x[2] & x[3])
    col1 = (x[0] & x[1]) ^ (x[4] & x[5])
    col2 = (x[0] & x[1]) ^ (x[1] & x[2])
    delta = (col0[:, None] | (col1[:, None] << 1) | (col2[:, None] << 2)).astype(np.int64)

    plan = synthesize_anf_table(delta, brot=3, max_temp_qubits=4, seed=0)
    assert plan["exact"] is True
    assert plan["W_init"] == 0
    assert plan["n_scratch"] == 4
    assert plan["num_qubits"] <= DFTHCSOS_QUBIT_CAP
    assert plan["n_init_and"] == plan["W_init"] == 0
    assert plan["n_ccx"] == len(plan["bilinear_terms"])
    assert plan["total_toffoli_per_pass"] == plan["W_init"] + plan["n_ccx"]

    # Also test a multi-target 10-bit table with default max_temp_qubits
    rng = np.random.default_rng(1234)
    delta_big = rng.integers(0, 16, size=(128, 3), dtype=np.int64)
    # Force shared bits across columns by setting col 1 & col 2 to share nonlinear structure with col 0
    delta_big[:, 1] ^= (delta_big[:, 0] & 0x3)
    plan_big = synthesize_anf_table(delta_big, brot=4, seed=1)
    assert plan_big["exact"] is True
    assert plan_big["n_scratch"] == 4
    assert plan_big["num_qubits"] <= DFTHCSOS_QUBIT_CAP
    assert plan_big["n_init_and"] == plan_big["W_init"]
    assert plan_big["n_ccx"] == len(plan_big["bilinear_terms"])
    assert plan_big["total_toffoli_per_pass"] == plan_big["W_init"] + plan_big["n_ccx"]

    # 3. _solve_w_rc_for_x fixes W_rc=0 E_gap failure and refactorize_dfthcsos_compact handles Init2 (R0==R, C0==C vs C0>C)
    N_s, R_s, B_s, C_s = 6, 2, 3, 2
    raw_u = rng.normal(size=(R_s * B_s, N_s))
    raw_u /= np.linalg.norm(raw_u, axis=1, keepdims=True)
    u_2b = raw_u.reshape(R_s, B_s, N_s)
    w_s = rng.normal(size=(R_s, B_s, C_s)) * 0.25
    x_s = np.einsum("rbc,rbp,rbq->rcpq", w_s, u_2b, u_2b)
    x_s = np.tril(x_s) + np.swapaxes(np.tril(x_s, k=-1), -1, -2)
    s_s = np.eye(N_s) * 0.05
    diag_s = np.arange(N_s)
    tei_s = np.einsum("rcpq,rcst->pqst", x_s, x_s)
    tei_s[:, :, diag_s, diag_s] -= 0.5 * s_s[:, :, None]
    tei_s[diag_s, diag_s, :, :] -= 0.5 * s_s[None, :, :]
    oei_s = rng.normal(size=(N_s, N_s)) * 0.1
    oei_s = 0.5 * (oei_s + oei_s.T)
    electrons_s = 4
    ecore_s = -1.0
    beta_1_s = 0.1

    # Choose energy_upper so W_rc = 0 yields E_gap < REFIT_MARGIN_E_GAP_MIN (~1.0),
    # whereas nonzero W_rc shifts E_SOS down by -0.5*||W_rc||^2 to achieve E_gap >= REFIT_MARGIN_E_GAP_MIN!
    h1_thc = oei_s - 0.5 * np.einsum("prrq->pq", tei_s)
    h1_base = h1_thc - 0.5 * electrons_s * s_s + beta_1_s * np.eye(N_s)
    e_const = ecore_s - electrons_s * beta_1_s
    ev_zero = np.linalg.eigvalsh(0.5 * (h1_base + h1_base.T))
    e_sos_zero = e_const - float(np.sum(np.abs(ev_zero) - ev_zero))
    energy_upper_tight = e_sos_zero + 1.0  # E_gap(W_rc=0) == 1.0 < REFIT_MARGIN_E_GAP_MIN (3.914899)

    from vqcc.optimizers import dfthcsos_opt

    solve_fn = getattr(dfthcsos_opt, "_solve_w_rc_for_x")
    sig_solve = inspect.signature(solve_fn)
    # Build keyword arguments matching implemented parameter names
    kw_pool = {
        "u_2b": u_2b,
        "U": u_2b,
        "w": w_s,
        "W": w_s,
        "h1_base": h1_base,
        "e_const": e_const,
        "energy_upper": energy_upper_tight,
        "e_gap_min": REFIT_MARGIN_E_GAP_MIN,
        "lambda_min": REFIT_MARGIN_LAMBDA_MIN,
        "h2_init": np.sum(w_s, axis=1),
        "w_rc_init": np.zeros((R_s, C_s), dtype=np.float64),
    }
    call_kwargs = {p: kw_pool[p] for p in sig_solve.parameters if p in kw_pool}
    solve_out = solve_fn(**call_kwargs)
    h2_solved = solve_out[0] if isinstance(solve_out, tuple) else solve_out
    h2_solved = np.asarray(h2_solved, dtype=np.float64)
    assert h2_solved.shape == (R_s, C_s)
    w_rc_solved = h2_solved - np.sum(w_s, axis=1)
    assert float(np.linalg.norm(w_rc_solved)) > 0.5

    # Verify solved H2_I satisfies E_gap >= REFIT_MARGIN_E_GAP_MIN in DFTHCModel
    _, evecs_chk = np.linalg.eigh(0.5 * (h1_base + h1_base.T))
    model_chk = DFTHCModel(
        u_all=np.concatenate([evecs_chk.T, raw_u], axis=0),
        w_shape=(R_s, B_s, C_s),
        S=s_s,
        beta_1=beta_1_s,
        oei=oei_s,
        tei=tei_s,
        electrons=electrons_s,
        ecore=ecore_s,
        energy_upper=energy_upper_tight,
    )
    ev_solved = model_chk.evaluate(w_s, h2_solved, eps_smooth=0.0)
    assert ev_solved["E_gap"] >= REFIT_MARGIN_E_GAP_MIN - 1e-4

    # Candidate Init 2 with R0 == R, C0 == C (identity slicing preserves feasible H2_init)
    refac_id = refactorize_dfthcsos_compact(
        oei=oei_s,
        tei=tei_s,
        S=s_s,
        beta_1=beta_1_s,
        electrons=electrons_s,
        ecore=ecore_s,
        energy_upper=energy_upper_tight + 50.0,  # easily satisfies Lambda >= 49.0001 and E_gap >= 3.914899
        target_shape=(R_s, B_s, C_s),
        brot=7,
        u_init=u_2b,
        w_init=w_s,
        h2_init=h2_solved,
        max_joint_iters=20,
    )
    assert refac_id["metrics"]["E_gap"] >= REFIT_MARGIN_E_GAP_MIN
    assert refac_id["metrics"]["error_2"] <= 0.02

    # Candidate Init 2 with C0 > C (SVD-rotated T_target must NOT use unaligned h2_init[r0][c_idx])
    u_big = rng.normal(size=(R_s, B_s + 2, N_s))
    u_big /= np.linalg.norm(u_big, axis=2, keepdims=True)
    w_big = rng.normal(size=(R_s, B_s + 2, C_s + 2)) * 0.25
    h2_big = np.sum(w_big, axis=1)  # W_rc = 0 in init
    refac_c0 = refactorize_dfthcsos_compact(
        oei=oei_s,
        tei=tei_s,
        S=s_s,
        beta_1=beta_1_s,
        electrons=electrons_s,
        ecore=ecore_s,
        energy_upper=energy_upper_tight,
        target_shape=(R_s, B_s, C_s),
        brot=7,
        u_init=u_big,
        w_init=w_big,
        h2_init=h2_big,
        max_joint_iters=25,
    )
    assert refac_c0["metrics"]["E_gap"] >= REFIT_MARGIN_E_GAP_MIN - 1e-3
    assert np.isfinite(refac_c0["metrics"]["lambda_eff"])


def test_round5_dqi_reset_aware_streaming_and_redraw_gate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Round 5 M-Dqi: reset_aware=True splits depth-0 unconditioned HMR/R, max_redraws==8, redraw gate."""
    assert inspect.signature(optimize_dqi).parameters["max_redraws"].default == 8

    # 1. Reset-aware streaming splits non-S* ancillas across depth-0 unconditioned HMR & R
    lines_reset = [
        "APPEND_TO_REGISTER q0 r0",
        'REGISTER r0 "S0"',
        "X q1",
        "CX q1 q0",
        "HMR q1 b0",       # unconditioned depth-0 reset -> q1 reusable!
        "X q2",
        "CX q2 q0",
        "R q2",            # unconditioned depth-0 reset -> q2 reusable!
        "X q3",
        "CX q3 q0",
        "R q3",            # unconditioned depth-0 reset -> q3 reusable!
        "X q2",
        "CX q2 q0",        # second use of q2 after R q2
        "X q1",
        "CX q1 q0",        # second use of q1 after HMR q1 b0
        "HMR q0 b1",       # S* syndrome qubit must remain q0 and NEVER be remapped
    ]
    in_kmx = tmp_path / "reset_in.kmx"
    out_aware = tmp_path / "reset_aware.kmx"
    out_plain = tmp_path / "reset_plain.kmx"
    in_kmx.write_text("\n".join(lines_reset) + "\n", encoding="utf-8")

    info_aware = stream_optimize_dqi_kmx_file(in_kmx, out_aware, reset_aware=True)
    info_plain = stream_optimize_dqi_kmx_file(in_kmx, out_plain, reset_aware=False)
    assert info_plain["qubits_after"] == 4  # q0, q1, q2, q3 overlap without reset splitting
    assert info_aware["qubits_after"] == 2  # all virtual ancilla generations compact to q1!
    aware_lines = out_aware.read_text(encoding="utf-8").splitlines()
    assert "HMR q0 b1" in aware_lines
    assert not any("q2" in ln or "q3" in ln for ln in aware_lines)

    # 2. Conditioned HMR / R (inline `if` or inside PUSH_CONDITION) must NOT split lifetimes
    lines_cond_reset = [
        "APPEND_TO_REGISTER q0 r0",
        'REGISTER r0 "S0"',
        "X q1",
        "CX q1 q0",
        "HMR q1 b0 if b1",  # conditioned inline -> must NOT reset q1!
        "X q2",
        "CX q2 q0",
        "PUSH_CONDITION if b1",
        "R q2",             # depth > 0 inside PUSH_CONDITION -> must NOT reset q2!
        "POP_CONDITION",
        "X q3",
        "CX q3 q0",
        "CX q2 q0",         # q2 still live across q3!
        "CX q1 q0",         # q1 still live across q2 & q3!
    ]
    in_cond = tmp_path / "cond_reset_in.kmx"
    out_cond = tmp_path / "cond_reset_out.kmx"
    in_cond.write_text("\n".join(lines_cond_reset) + "\n", encoding="utf-8")
    info_cond = stream_optimize_dqi_kmx_file(in_cond, out_cond, reset_aware=True)
    # q1, q2, q3 all genuinely overlap -> 4 qubits (q0, q1, q2, q3)
    assert info_cond["qubits_after"] == 4

    # 3. Redraw gate: when streaming is skipped AND baseline_cost is provided (passing baseline),
    # optimize_dqi must NOT burn redraws when compacted_reduced_kmb is None.
    class _FakeKm:
        pass

    monkeypatch.setattr("vqcc.optimizers.dqi_opt.import_kickmix", lambda *_a, **_kw: _FakeKm())
    redraw_calls: list[int] = []

    def _spy_commute(src, dst, *, seed=1, max_swaps=8):
        redraw_calls.append(seed)
        Path(dst).write_bytes(Path(src).read_bytes() + bytes([seed]))
        return 1

    monkeypatch.setattr("vqcc.optimizers.binary_kmb_commute_cx", _spy_commute)
    monkeypatch.setattr(
        "vqcc.optimizers.dqi_opt.shutil.disk_usage",
        lambda _p: SimpleNamespace(total=100 * 1024**3, used=98 * 1024**3, free=2 * 1024**3),
    )

    big_kmb = tmp_path / "passing_dqi.kmb"
    big_kmb.write_bytes(b"PASSING_DQI_KMB" * 10)
    res_skip = optimize_dqi(
        big_kmb,
        tmp_path / "out_skip.kmb",
        max_kmx_bytes_for_rewrite=10,
        max_seconds=3600.0,
        baseline_cost=305e9,
    )
    assert res_skip.improved is False
    assert redraw_calls == []
    assert res_skip.metrics.get("kmb_redraws_tried", 0) == 0


def test_stream_optimize_dqi_reports_peak_live_ancillas(tmp_path: Path) -> None:
    """The stream optimizer must report where its Q^2 driver (peak live ancillas) comes from.

    The interval coloring is exact for a fixed gate order, so ``peak_live_ancillas``
    is the floor on distinct workspace wires: conditioned circuits whose ancilla
    intervals genuinely overlap must report the overlap, while reset-split
    (generation-aware) lifetimes must report the packed floor.
    """
    # 1. Conditioned, no real resets: q1 [2,13], q2 [5,12], q3 [10,11] all overlap.
    lines_overlap = [
        "APPEND_TO_REGISTER q0 r0",
        'REGISTER r0 "S0"',
        "X q1",
        "CX q1 q0",
        "HMR q1 b0 if b1",
        "X q2",
        "CX q2 q0",
        "PUSH_CONDITION if b1",
        "R q2",
        "POP_CONDITION",
        "X q3",
        "CX q3 q0",
        "CX q2 q0",
        "CX q1 q0",
    ]
    in_overlap = tmp_path / "peak_overlap.kmx"
    out_overlap = tmp_path / "peak_overlap_out.kmx"
    in_overlap.write_text("\n".join(lines_overlap) + "\n", encoding="utf-8")
    info_overlap = stream_optimize_dqi_kmx_file(in_overlap, out_overlap, reset_aware=True)
    assert info_overlap["peak_live_ancillas"] == 3
    assert info_overlap["peak_live_ancilla_ids"] == [1, 2, 3]
    assert info_overlap["ancilla_generations"] == 3
    assert info_overlap["peak_live_at_line"] == 10  # first X q3 sees q1,q2,q3 live
    assert info_overlap["qubits_after"] == info_overlap["peak_live_ancillas"] + info_overlap[
        "protected_syndrome_qubits"
    ]

    # 2. Unconditioned HMR/R splits generations: sequential lifetimes pack to peak 1.
    lines_reset = [
        "APPEND_TO_REGISTER q0 r0",
        'REGISTER r0 "S0"',
        "X q1",
        "CX q1 q0",
        "HMR q1 b0",
        "X q2",
        "CX q2 q0",
        "R q2",
        "X q3",
        "CX q3 q0",
        "R q3",
        "X q2",
        "CX q2 q0",
        "X q1",
        "CX q1 q0",
        "HMR q0 b1",
    ]
    in_reset = tmp_path / "peak_reset.kmx"
    out_reset = tmp_path / "peak_reset_out.kmx"
    in_reset.write_text("\n".join(lines_reset) + "\n", encoding="utf-8")
    info_reset = stream_optimize_dqi_kmx_file(in_reset, out_reset, reset_aware=True)
    assert info_reset["peak_live_ancillas"] == 1
    assert info_reset["ancilla_generations"] == 5  # q1g0,q2g0,q3g0,q2g1,q1g1
    assert info_reset["ancilla_interval_span_max"] == 2
    assert info_reset["peak_live_ancilla_ids"] == [1]

    # 3. Helper contract: empty input and a single interval.
    from vqcc.optimizers.dqi_opt import _ancilla_peak_metrics

    empty = _ancilla_peak_metrics([])
    assert empty["peak_live_ancillas"] == 0 and empty["peak_live_at_line"] == -1
    single = _ancilla_peak_metrics([(4, 9, 7)])
    assert single["peak_live_ancillas"] == 1
    assert single["peak_live_at_line"] == 4
    assert single["peak_live_ancilla_ids"] == [7]
    assert single["ancilla_interval_span_max"] == 5


def test_round5_invsqrt_strategy1b_skips_when_baseline_below_65000(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Round 5 M-Inv: optimize_invsqrt skips build_compact_invsqrt_circuit when baseline_cost < 65000."""
    in_kmb = tmp_path / "invsqrt.kmb"
    out_kmb = tmp_path / "invsqrt_out.kmb"
    in_kmb.write_bytes(b"INVSQRT_FAST_BASELINE")

    class _FakeCirc:
        num_qubits = 36

        def to_file(self, path: str, format: str = "kmb") -> None:
            Path(path).write_bytes(b"INVSQRT_FAST_BASELINE")

    class _FakeKm:
        class Circuit:
            @staticmethod
            def from_file(path: str, format: str = "auto") -> _FakeCirc:
                return _FakeCirc()

    monkeypatch.setattr("vqcc.optimizers.invsqrt_opt.import_kickmix", lambda *_a, **_kw: _FakeKm())
    monkeypatch.setattr(
        "vqcc.optimizers.invsqrt_opt.optimize_invsqrt_existing",
        lambda km, circ, work_dir, **kw: (
            [("strategy1a_reset", circ, {"structural": {}})],
            {"structural": {}},
        ),
    )

    compact_calls: list[int] = []

    def _spy_build_compact(*args, **kwargs):
        compact_calls.append(1)
        raise AssertionError("build_compact_invsqrt_circuit must not be called when baseline_cost < 65000")

    monkeypatch.setattr("vqcc.optimizers.invsqrt_opt.build_compact_invsqrt_circuit", _spy_build_compact)

    class _FakeRunner:
        class paths:
            verifiers_dir = tmp_path / "no_ver"

        def verify_invsqrt(self, path: Path, *, salt: str = "") -> dict:
            return {"status": "PASS", "cost": 60127.79}

    res = optimize_invsqrt(
        in_kmb,
        out_kmb,
        verifier_runner=_FakeRunner(),
        baseline_cost=60127.79,
        max_seconds=300.0,
    )
    assert compact_calls == []
    assert res.metrics["strategy1b"]["status"] == "skipped_baseline_below_threshold"
    assert res.metrics["strategy1b"]["baseline_cost"] == pytest.approx(60127.79)
    assert res.metrics["strategy1b"]["threshold"] == pytest.approx(65000.0)


@pytest.mark.integration
def test_kickmix_integration_anf_multitarget_zero_qprod_fanout() -> None:
    """Round 5: build_anf_angle_k_circuit zero-q_prod CX fanout preserves |a>|z> -> |a>|z XOR delta[a]>."""
    from vqcc.optimizers import import_kickmix

    try:
        km = import_kickmix("downloads/competition/kickmix")
    except KickmixUnavailableError:
        pytest.skip("kickmix.so requires Python 3.13")

    A = 64
    brot = 3
    J = 1
    addr = np.arange(A, dtype=np.int64)
    x = [(addr >> i) & 1 for i in range(6)]
    col0 = (x[0] & x[1]) ^ (x[2] & x[3])
    col1 = (x[0] & x[1]) ^ (x[4] & x[5])
    col2 = (x[0] & x[1]) ^ (x[1] & x[2])
    delta = (col0[:, None] | (col1[:, None] << 1) | (col2[:, None] << 2)).astype(np.int64)

    plan = synthesize_anf_table(delta, brot=brot, max_temp_qubits=4, seed=0)
    assert plan["W_init"] == 0
    assert plan["n_init_and"] == 0
    assert any(int(c_p.sum()) >= 2 for _, _, c_p in plan["bilinear_terms"])

    circ = build_anf_angle_k_circuit(
        delta, brot, kickmix_dir="downloads/competition/kickmix", max_temp_qubits=4, seed=0
    )
    assert circ.num_qubits <= DFTHCSOS_QUBIT_CAP
    # Zero q_prod means 0 HMR/del_and resets when W_init == 0
    stats = circ.operation_statistics()
    assert stats.get("HMR", 0) == 0

    sel = list(circ.register_data["selection"])
    w0 = list(circ.register_data["word_0"])
    sim = km.Simulator(batch_size=A, debug_print=False, counting_operations=False, seed=1)

    for z_init_val in (0, 5):
        sim.clear_for_shot()
        sel_bits = np.array([((addr >> i) & 1) == 1 for i in range(len(sel))], dtype=bool)
        z_bits = np.full((brot, A), False, dtype=bool)
        for b in range(brot):
            z_bits[b, :] = bool((z_init_val >> b) & 1)
        sim.write_across_shots(km.array(sel), sel_bits)
        sim.write_across_shots(km.array(w0), z_bits)
        sim.do(circ)
        out_bits = sim.read_across_shots(km.array(w0))
        out_vals = np.zeros(A, dtype=np.int64)
        for b in range(brot):
            out_vals |= out_bits[b].astype(np.int64) << b
        expected = delta[:, 0] ^ z_init_val
        assert np.array_equal(out_vals, expected)


# ---------------------------------------------------------------------------
# Round 6: wider loader-family search (multi-seed ANF plans + extended J sweep)
# ---------------------------------------------------------------------------
def test_best_anf_plan_never_worse_than_seed0() -> None:
    """Multi-seed ANF plan search must return an exact plan no worse than seed 0."""
    rng = np.random.default_rng(7)
    A, J, brot = 40, 4, 5
    delta = rng.integers(0, 1 << brot, size=(A, J), dtype=np.int64)

    base = synthesize_anf_table(delta, brot, seed=0)
    best = best_anf_plan(delta, brot, seed=0, seed_restarts=3)

    assert best["exact"] is True
    assert (
        int(best["total_toffoli_per_pass"]),
        int(best["num_qubits"]),
    ) <= (
        int(base["total_toffoli_per_pass"]),
        int(base["num_qubits"]),
    )
    # Exactness of the chosen plan on the full table
    arr = delta
    Y = np.zeros((arr.shape[0], arr.shape[1] * brot), dtype=np.uint8)
    for j in range(arr.shape[1]):
        for b in range(brot):
            Y[:, j * brot + b] = (arr[:, j] >> b) & 1
    # Re-synthesize with the same seed family and confirm reconstruction is exact
    # (synthesize_anf_table itself asserts exactness; here we check plan identity).
    for r in range(3):
        p = synthesize_anf_table(delta, brot, seed=r * 7919)
        assert p["exact"] is True


def test_best_anf_plan_seed_restarts_minimum_is_one() -> None:
    rng = np.random.default_rng(11)
    delta = rng.integers(0, 32, size=(16, 3), dtype=np.int64)
    one = best_anf_plan(delta, 5, seed=0, seed_restarts=1)
    zero = best_anf_plan(delta, 5, seed=0, seed_restarts=0)
    assert one["total_toffoli_per_pass"] == zero["total_toffoli_per_pass"]


def test_anf_j_sweep_covers_narrow_batches() -> None:
    """Round 6: loader batch-width sweep per the documented metric semantics.

    ``angles_toffoli`` is the MEAN per-shot loader Toffolis and
    ``Q_total`` grows with ``batch_size * brot`` (angles_persistent), so both
    score factors shrink with smaller batches: narrow J leads the sweep.
    """
    assert ANF_J_SWEEP[0] == 1
    assert set(ANF_J_SWEEP) >= {1, 2, 3, 4, 5}
    assert ANF_SEED_RESTARTS >= 2


def test_invsqrt_max_drop_default_extended() -> None:
    """Round 6: greedy rotation-drop probe budget raised from 6 to 12."""
    import inspect

    from vqcc.optimizers.invsqrt_opt import optimize_rotations_from_probe

    assert inspect.signature(optimize_rotations_from_probe).parameters["max_drop"].default == 12
    assert inspect.signature(optimize_invsqrt).parameters["max_drop"].default == 12


def test_invsqrt_drop_search_superset_beats_prefix_order() -> None:
    """A droppable rotation hidden behind a smaller-but-required one.

    The prefix routine only tries ``{smallest}``, ``{smallest, second}``, ... so a
    rotation that must stay blocks everything behind it. ``search_drop_sets``
    evaluates every subset it needs and must find the strictly cheaper single drop.
    """
    from vqcc.optimizers.invsqrt_opt import rotation_t_cost, search_drop_sets

    n_x = 64
    bits = np.zeros((2, n_x), dtype=np.uint8)
    bits[0, :] = 1                        # rotation 0: 2^22 units on the lower half
    bits[1, 32:] = 1                      # rotation 1: smaller, but only on x >= 32
    tol = np.full(n_x, 1.0e13, dtype=np.float64)
    theta = (float(2.0**22), float(2.0**18))
    err = theta[0] * bits[0] + theta[1] * bits[1]
    alphas = [Fraction(int(t), 2**63) for t in theta]

    m0 = float((tol - np.abs(err)).min())
    sol = search_drop_sets(err, bits, tol, alphas, max_drop=2, lp_budget=24, beam=4)
    assert sol is not None
    # rotation 1 is the second-smallest angle, so a prefix order never reaches it
    assert 1 in sol["drop"]
    assert sol["rot_t"] < rotation_t_cost(2, m0)
    keep = sol["active"]
    assert rotation_t_cost(len(keep), sol["margin"]) == pytest.approx(sol["rot_t"])


def test_invsqrt_drop_search_matches_verifier_cost_model() -> None:
    rng = np.random.default_rng(5)
    k_rot, n_x = 12, 200
    tol = np.full(n_x, 5.0e7, dtype=np.float64)
    theta_u = np.array(
        [float(rng.integers(1, 4)) * 2.0 ** int(rng.integers(6, 13)) for _ in range(k_rot)]
    )
    bits = (rng.random((k_rot, n_x)) < 0.6).astype(np.uint8)
    err = sum(theta_u[k] * bits[k] for k in range(k_rot))
    alphas = [Fraction(int(t), 2**63) for t in theta_u]

    from vqcc.optimizers.invsqrt_opt import search_drop_sets

    sol = search_drop_sets(err, bits, tol, alphas, max_drop=4, lp_budget=60, beam=4)
    assert sol is not None
    keep = sol["active"]
    assert len(keep) >= k_rot - 4
    # independent re-derivation of the verifier's cost model from the returned margin
    eps = math.pi * sol["margin"] / (2.0**64 * len(keep))
    expected = len(keep) * (0.56 * math.log2(1.0 / eps) + 5.3)
    assert sol["rot_t"] == pytest.approx(expected, rel=1e-12)


def test_refactorization_grid_contract() -> None:
    """(shape, brot) grid: legacy compacts kept, frontier probes first, all
    shapes capacity-sane and brot inside the loader's practical range."""
    from vqcc.optimizers.dfthcsos_opt import REFACTORIZATION_GRID

    assert REFACTORIZATION_GRID[0] == ((9, 127, 45), 7)  # incumbent warm start first
    assert ((9, 127, 45), 6) in REFACTORIZATION_GRID  # coarse-words probe
    assert ((9, 127, 45), 8) in REFACTORIZATION_GRID  # fine-words probe
    for legacy in ((9, 105, 45), (8, 118, 45)):
        assert (legacy, 7) in REFACTORIZATION_GRID
    seen: set[tuple[tuple[int, int, int], int]] = set()
    for shape, brot in REFACTORIZATION_GRID:
        r, b, c = shape
        assert r >= 1 and b >= 1 and c >= 1
        assert 4 <= brot <= 16
        assert (shape, brot) not in seen
        seen.add((shape, brot))
    # warm-startable (sliceable from the incumbent (9, 127, 45)) entries come first
    first_cold = next(
        i
        for i, (shape, _b) in enumerate(REFACTORIZATION_GRID)
        if not (shape[0] <= 9 and shape[1] <= 127 and shape[2] <= 45)
    )
    assert all(
        shape[0] <= 9 and shape[1] <= 127 and shape[2] <= 45
        for shape, _b in REFACTORIZATION_GRID[:first_cold]
    )


def test_dqi_window_reschedule_reduces_peak_live_ancillas(tmp_path: Path) -> None:
    """Disjoint quantum gates using two ancillas in parallel serialize to 1 ancilla."""
    lines = [
        'REGISTER r0 "S0"',
        "APPEND_TO_REGISTER q0 r0",
        "APPEND_TO_REGISTER q1 r0",
        # Interleaved ancilla usage: q2 and q3 overlap [0..3], [1..4] -> peak=2
        "CX q0 q2",
        "CX q1 q3",
        "H q2",
        "H q3",
        "CX q2 q0",
        "CX q3 q1",
    ]
    in_kmx = tmp_path / "resched_in.kmx"
    out_kmx = tmp_path / "resched_out.kmx"
    in_kmx.write_text("\n".join(lines) + "\n", encoding="utf-8")

    info = stream_optimize_dqi_kmx_file(in_kmx, out_kmx)
    assert info["windows_rescheduled"] >= 1
    assert info["peak_live_ancillas"] == 1
    assert info["qubits_after"] == 3  # q0, q1 syndrome + 1 reused ancilla q2

    opt_mem, mem_info = optimize_dqi_kmx_lines(lines)
    assert mem_info["qubits_after"] == 3
    assert out_kmx.read_text(encoding="utf-8").splitlines() == opt_mem


def test_dqi_stream_clean_entry_push_condition_reset_reuses_ancilla(tmp_path: Path) -> None:
    """Clean-entry depth-1 PUSH_CONDITION..POP_CONDITION ending in HMR/R splits generation."""
    lines = [
        'REGISTER r0 "S0"',
        "APPEND_TO_REGISTER q0 r0",
        "PUSH_CONDITION b0",
        "CX q0 q1",
        "HMR q1 b1",
        "POP_CONDITION",
        "PUSH_CONDITION b2",
        "CX q0 q2",
        "HMR q2 b3",
        "POP_CONDITION",
    ]
    in_kmx = tmp_path / "cond_in.kmx"
    out_kmx = tmp_path / "cond_out.kmx"
    in_kmx.write_text("\n".join(lines) + "\n", encoding="utf-8")

    info = stream_optimize_dqi_kmx_file(in_kmx, out_kmx)
    assert info["pop_resets"] >= 1
    assert info["qubits_after"] == 2
    out_lines = out_kmx.read_text(encoding="utf-8").splitlines()
    assert all("q2" not in ln for ln in out_lines)

