"""Tests for vqcc.optimizers (invsqrt, dqi, dfthcsos)."""

from __future__ import annotations

import hashlib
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
    align_dead_angle_words,
    build_anf_angle_k_circuit,
    build_anf_angle_k_family,
    build_balanced_tree_edges,
    decode_angle_words,
    encode_u_to_angle_words,
    optimize_dfthcsos,
    optimize_orthogonal_gauge,
    purge_angle_files,
    refactorize_dfthcsos_compact,
    refit_weights_slsqp,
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
    if str(ver_dir) not in sys.path:
        sys.path.insert(0, str(ver_dir))
    from invsqrt.verify_submission_invsqrt import (  # type: ignore
        ProblemSpecInvSqrt,
        from_bits,
        half_turns_to_units,
        reference_values,
        to_bits,
        validate_registers,
    )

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
    if str(ver_dir) not in sys.path:
        sys.path.insert(0, str(ver_dir))
    from dfthcsos.scoreinfra.circuits import recover_words_from_circuits  # type: ignore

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
