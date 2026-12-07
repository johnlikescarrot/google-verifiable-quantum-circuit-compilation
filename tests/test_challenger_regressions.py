"""Empirical regression tests authored by Gate 2 Challenger.

Each test captures a reproducible bug or SPEC/contract violation discovered
during empirical probing against real competition inputs and contracts.
"""

from __future__ import annotations

import hashlib
import json
import math
import struct
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pytest

from vqcc.build_submission import discover_candidate_pool
from vqcc.kaggle_client import prepare_bundle_dir
from vqcc.optimizers import (
    MARGIN_E_GAP_MIN,
    MARGIN_ERROR_1_MAX,
    MARGIN_ERROR_2_MAX,
    MARGIN_LAMBDA_MIN,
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
    purge_angle_files,
    refit_weights_slsqp,
    synthesize_anf_table,
)
from vqcc.optimizers.dqi_opt import optimize_dqi_kmx_lines, stream_optimize_dqi_kmx_file
from vqcc.optimizers.invsqrt_opt import find_rotation_sites, rewrite_rotation_lines
from vqcc.verifier_runner import check_dfthcsos_margins
from vqcc.repo_sync import (
    CommandResult,
    SecretLeakError,
    sync_repo_to_remote,
    verify_staged_safe,
)
from vqcc.submission_guard import (
    SubmissionGuardError,
    VerificationSummary,
)


def test_dfthcsos_refit_weights_runs_within_memory_on_real_femoco_dims() -> None:
    """Real FeMoCo SOTA (9, 127, 45) has 51,840 vars; SLSQP OOMs allocating ~170 GiB."""
    rng = np.random.default_rng(7)
    n_orb, r_rank, b_bases, c_copies = 76, 9, 127, 45
    oei = rng.normal(scale=0.01, size=(n_orb, n_orb))
    oei = 0.5 * (oei + oei.T)
    tei = np.zeros((n_orb, n_orb, n_orb, n_orb), dtype=np.float64)
    s_mat = np.eye(n_orb, dtype=np.float64) * 0.01
    u_all = rng.normal(size=(n_orb + r_rank * b_bases, n_orb))
    w_init = rng.normal(scale=0.01, size=(r_rank, b_bases, c_copies))
    h2_init = rng.normal(scale=0.01, size=(r_rank, c_copies))

    model = DFTHCModel(
        u_all=u_all,
        w_shape=(r_rank, b_bases, c_copies),
        S=s_mat,
        beta_1=0.0,
        oei=oei,
        tei=tei,
        electrons=10,
        ecore=-10.0,
        energy_upper=100.0,
    )
    w_out, h2_out, info = refit_weights_slsqp(
        model,
        w_init,
        h2_init,
        schedule=((1e-4, 2),),
        error_1_max=10.0,
        error_2_max=10.0,
        e_gap_min=0.0,
        lambda_min=0.0,
    )
    assert w_out.shape == w_init.shape
    assert h2_out.shape == h2_init.shape
    assert math.isfinite(info["lambda_eff_after"])


def test_prepare_bundle_dir_preserves_distinct_dfthcsos_candidates_with_shared_npz(
    tmp_path: Path,
) -> None:
    """Shared submission.npz SHA-256 across kernels must not drop submission.npz from valid dfthcsos dirs."""
    # Entry 1 has submission.npz only (or different angle_k_0); Entry 2 shares the same submission.npz
    # and has a complete angle_k_0.kmb family.
    k1 = tmp_path / "downloads" / "top10" / "01_a__k1" / "output" / "submission" / "dfthcsos"
    k2 = tmp_path / "downloads" / "top10" / "02_b__k2" / "output" / "submission" / "dfthcsos"
    k1.mkdir(parents=True)
    k2.mkdir(parents=True)
    (k1 / "submission.npz").write_bytes(b"SHARED_NPZ_BYTES")
    (k1 / "angle_k_0.kmb").write_bytes(b"ANGLE_FAMILY_1")
    (k2 / "submission.npz").write_bytes(b"SHARED_NPZ_BYTES")
    (k2 / "angle_k_0.kmb").write_bytes(b"ANGLE_FAMILY_2")

    manifest = {
        "entries": [
            {
                "rank": 1,
                "ref": "a/k1",
                "extracted_candidates": {
                    "invsqrt": [],
                    "dqi": [],
                    "dfthcsos": [{"dir": "downloads/top10/01_a__k1/output/submission/dfthcsos"}],
                },
            },
            {
                "rank": 2,
                "ref": "b/k2",
                "extracted_candidates": {
                    "invsqrt": [],
                    "dqi": [],
                    "dfthcsos": [{"dir": "downloads/top10/02_b__k2/output/submission/dfthcsos"}],
                },
            },
        ]
    }
    m_path = tmp_path / "analysis" / "top10_manifest.json"
    m_path.parent.mkdir(parents=True)
    m_path.write_text(json.dumps(manifest), encoding="utf-8")

    bundle = tmp_path / "bundle"
    prepare_bundle_dir(tmp_path, m_path, bundle)

    pool = discover_candidate_pool(
        bundle,
        manifest_path=m_path,
        include_sample_submission=False,
    )
    assert len(pool["dfthcsos"]) == 2


def test_cancel_adjacent_self_inverse_respects_bit_store0_and_bit_store1() -> None:
    """kickmix BIT_STORE0/BIT_STORE1 mutate classical bits; conditioned gates must not cancel across them."""
    lines = [
        "BIT_STORE1 b0",
        "X q0 if b0",
        "BIT_STORE0 b0",
        "X q0 if b0",
    ]
    out, removed = cancel_adjacent_self_inverse_lines(lines)
    assert removed == 0
    assert out == lines


def test_cancel_adjacent_self_inverse_handles_cnot_alias_and_symmetric_swap() -> None:
    """CX/CNOT aliases and symmetric SWAP q0 q1 / SWAP q1 q0 should cancel."""
    out_cnot, rem_cnot = cancel_adjacent_self_inverse_lines(["CX q0 q1", "CNOT q0 q1"])
    assert rem_cnot == 2
    assert out_cnot == []

    out_swap, rem_swap = cancel_adjacent_self_inverse_lines(["SWAP q0 q1", "SWAP q1 q0"])
    assert rem_swap == 2
    assert out_swap == []


def test_compact_ancilla_qubits_does_not_increase_qubits_with_offset_protected_register() -> None:
    """Compacting ancillas when protected qubits don't start at q0 must never increase num_qubits."""
    lines = [
        'REGISTER r0 "x"',
        "APPEND_TO_REGISTER q10 r0",
        "APPEND_TO_REGISTER q11 r0",
        "CX q10 q0",
        "CX q11 q0",
    ]
    _, q_before, q_after = compact_ancilla_qubits(lines)
    assert q_before == 12
    assert q_after <= q_before


def test_invsqrt_rewrite_rotation_lines_handles_non_dyadic_z_pow_angles() -> None:
    """Non-dyadic Z_POW decimal angles (e.g. 0.1) must not crash rewrite_rotation_lines."""
    lines = ["Z_POW q0 0.1"]
    sites, has_cond = find_rotation_sites(lines)
    assert not has_cond
    assert len(sites) == 1
    rewritten = rewrite_rotation_lines(lines, sites, set(), {0: 1})
    assert len(rewritten) == 1
    assert rewritten[0].startswith("Z_POW q0 ")


def test_submission_guard_rejects_nonfinite_and_mismatched_bytes_summary(
    tmp_path: Path,
) -> None:
    """Guard must reject +/-inf worst_salt_gm_score and submission_zip_bytes mismatches."""
    zip_path = tmp_path / "submission.zip"
    payload = b"PKtest"
    zip_path.write_bytes(payload)
    sha = hashlib.sha256(payload).hexdigest()

    inf_summary = tmp_path / "inf_summary.json"
    inf_summary.write_text(
        json.dumps(
            {
                "all_salts_pass": True,
                "worst_salt_gm_score": float("inf"),
                "submission_zip_sha256": sha,
                "submission_zip_bytes": len(payload),
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(SubmissionGuardError):
        VerificationSummary.from_file(inf_summary, zip_path)

    bad_size_summary = tmp_path / "bad_size_summary.json"
    bad_size_summary.write_text(
        json.dumps(
            {
                "all_salts_pass": True,
                "worst_salt_gm_score": 36.0,
                "submission_zip_sha256": sha,
                "submission_zip_bytes": len(payload) + 12345,
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(SubmissionGuardError):
        VerificationSummary.from_file(bad_size_summary, zip_path)


def test_repo_sync_blocks_secrets_in_commit_message_and_binary_files(
    tmp_path: Path,
) -> None:
    """repo_sync must reject KGAT_ tokens in commit messages and NUL-containing staged files."""
    subprocess.run(["git", "init", "-b", "main"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "tester"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=tmp_path, check=True)
    (tmp_path / "README.md").write_text("# init\n", encoding="utf-8")
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "best_submission.json").write_text('{"a": 1}\n', encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=tmp_path, check=True, capture_output=True)

    # 1. Binary/NUL-containing staged file with KGAT_ token
    bin_file = tmp_path / "state" / "leak.bin"
    bin_file.write_bytes(b"\x00\x01" + b"KGAT" + b"_fake_challenger_test_token_0000\x00")
    subprocess.run(["git", "add", "state/leak.bin"], cwd=tmp_path, check=True)
    with pytest.raises(SecretLeakError):
        verify_staged_safe(tmp_path)
    bin_file.unlink()

    # 2. KGAT_ token inside commit_message passed to sync_repo_to_remote
    def mock_runner(cmd, cwd):
        if list(cmd[:2]) == ["git", "push"]:
            return CommandResult(0, "", "")
        proc = subprocess.run(list(cmd), cwd=cwd, capture_output=True, text=True)
        return CommandResult(proc.returncode, proc.stdout, proc.stderr)

    with pytest.raises(SecretLeakError):
        sync_repo_to_remote(
            tmp_path,
            paths=("state",),
            commit_message="chore: sync with token " + "KGAT" + "_fake_challenger_test_token_0000",
            runner=mock_runner,
        )


def test_challenger_refit_margins_strictly_tighter_than_sota_acceptance_margins() -> None:
    """REFIT_MARGIN_* enforces 1e-6 BLAS-drift safety while MARGIN_* accepts SOTA 2324e5f4."""
    assert REFIT_MARGIN_ERROR_1_MAX < MARGIN_ERROR_1_MAX < 0.020
    assert REFIT_MARGIN_ERROR_2_MAX < MARGIN_ERROR_2_MAX < 0.020
    assert REFIT_MARGIN_E_GAP_MIN > MARGIN_E_GAP_MIN > 3.914898
    assert REFIT_MARGIN_LAMBDA_MIN > MARGIN_LAMBDA_MIN > 49.0

    # SOTA f39f4d3b / 2324e5f4 borderline E_gap=3.914898000020912 must PASS acceptance
    ok, reasons = check_dfthcsos_margins(
        {
            "error_1": 0.0199995000069118,
            "error_2": 0.0199995000018993,
            "E_gap": 3.914898000020912,
            "Lambda": 282.4251188879868,
            "lambda_eff": 46.8615,
        },
        {"angles_qubits": 128},
        strict_margins=True,
    )
    assert ok is True
    assert reasons == []


def test_challenger_dqi_stream_emitted_intervals_and_kickmix_register_order(tmp_path: Path) -> None:
    """Cancelled ancillas must not block interval reuse and APPEND_TO_REGISTER before REGISTER r0 'S0' must protect S0."""
    lines = [
        "APPEND_TO_REGISTER q0 r0",
        'REGISTER r0 "S0"',
        "X q1",
        "X q1",   # cancelled! q1 must NOT get a live interval [0..1] blocking reuse
        "CX q0 q2",
        "CX q2 q0",
    ]
    # Note: CX q0 q2; CX q2 q0 do NOT cancel -> q2 stays live, and compacts to q1!
    in_p = tmp_path / "in.kmx"
    out_p = tmp_path / "out.kmx"
    in_p.write_text("\n".join(lines) + "\n", encoding="utf-8")

    info = stream_optimize_dqi_kmx_file(in_p, out_p, unlink_input=True)
    assert not in_p.exists()
    assert info["protected_syndrome_qubits"] == 1
    assert info["gates_cancelled"] == 2
    assert info["qubits_after"] == 2
    assert out_p.read_text(encoding="utf-8").splitlines() == optimize_dqi_kmx_lines(lines)[0]


def test_challenger_dfthcsos_anf_scratch_reservation_and_stale_purge(tmp_path: Path) -> None:
    """synthesize_anf_table must reserve >= 4 scratch qubits and reject max_temp_qubits < 4."""
    rng = np.random.default_rng(5)
    delta = rng.integers(0, 8, size=(16, 2), dtype=np.int64)
    with pytest.raises(ValueError, match="scratch reservation"):
        synthesize_anf_table(delta, brot=3, max_temp_qubits=3)

    plan = synthesize_anf_table(delta, brot=3, max_temp_qubits=12)
    assert plan["W_init"] <= 12 - 4
    assert plan["num_qubits"] <= plan["num_addr_bits"] + plan["M"] + 12

    # Atomic purge prevents leftover angle_k_13.kmb / angle_k_14.kmb when J sweeps
    d = tmp_path / "dft"
    d.mkdir()
    for k in range(15):
        (d / f"angle_k_{k}.kmb").write_bytes(b"old")
    (d / "submission.npz").write_bytes(b"npz")
    assert purge_angle_files(d) == 15
    assert (d / "submission.npz").is_file()
    assert not any(d.glob("angle_k_*"))


def test_challenger_binary_kmb_commute_cx_rejects_wrong_version_and_preserves_zero_swap(tmp_path: Path) -> None:
    """binary_kmb_commute_cx handles zero-swappable circuits without corrupting bytes and rejects bad versions."""
    magic = bytes.fromhex("d750c7d5c329d326e3cc9f6834f2b8bf")
    # Valid v2 header with 0 ops and num_registers=0, plus section_id=11 (8 bytes)
    counts = (0, 0, 0, 0, 0, 0, 0, 0, 0)
    valid = (
        magic
        + struct.pack("<4I", 2, 4, 0, 0)
        + struct.pack("<9Q", *counts)
        + struct.pack("<2Q", 1, 0)
        + struct.pack("<2Q", 11, 8)
        + b"\x00" * 8
    )
    in_p = tmp_path / "empty.kmb"
    out_p = tmp_path / "empty_out.kmb"
    in_p.write_bytes(valid)
    assert binary_kmb_commute_cx(in_p, out_p) == 0
    assert out_p.read_bytes() == valid

    bad_ver = magic + struct.pack("<4I", 1, 4, 0, 0) + struct.pack("<9Q", *counts)
    bad_p = tmp_path / "v1.kmb"
    bad_p.write_bytes(bad_ver)
    with pytest.raises(ValueError, match="version"):
        binary_kmb_commute_cx(bad_p, tmp_path / "v1_out.kmb")


def test_challenger_cancel_adjacent_self_inverse_respects_bit_invert() -> None:
    """BIT_INVERT mutates classical bits; conditioned gates must not cancel across BIT_INVERT."""
    lines = [
        "X q1 if b0",
        "BIT_INVERT b0",
        "X q1 if b0",
    ]
    out, removed = cancel_adjacent_self_inverse_lines(lines)
    assert removed == 0
    assert out == lines


def test_challenger_binary_kmb_commute_cx_handles_readonly_input(tmp_path: Path) -> None:
    """binary_kmb_commute_cx must succeed when kmb_in has read-only (0444) permissions."""
    import os

    magic = bytes.fromhex("d750c7d5c329d326e3cc9f6834f2b8bf")
    ops = [0x21, 0x21]
    counts = (2, 0, 2, 0, 0, 0, 0, 0, 0)
    raw = (
        magic
        + struct.pack("<4I", 2, 4, 0, 0)
        + struct.pack("<9Q", *counts)
        + struct.pack("<2Q", 1, 2)
        + bytes(ops)
        + struct.pack("<2Q", 5, 8)
        + struct.pack("<2I", 0, 2)
        + struct.pack("<2Q", 6, 8)
        + struct.pack("<2I", 1, 3)
        + struct.pack("<2Q", 11, 8)
        + b"\x00" * 8
    )
    in_p = tmp_path / "readonly.kmb"
    out_p = tmp_path / "readonly_out.kmb"
    in_p.write_bytes(raw)
    os.chmod(in_p, 0o444)
    try:
        swaps = binary_kmb_commute_cx(in_p, out_p, seed=1, max_swaps=8)
        assert swaps == 1
        assert out_p.is_file()
    finally:
        os.chmod(in_p, 0o644)


def test_round5_dqi_stream_reset_aware_pass2_tracks_cond_depth_lockstep(
    tmp_path: Path,
) -> None:
    """Pass 2 of stream_optimize_dqi_kmx_file must update cond_depth on PUSH/POP_CONDITION before unmapped continue."""
    lines = [
        "APPEND_TO_REGISTER q0 r0",
        'REGISTER r0 "S0"',
        # Conditioned R q1 inside PUSH_CONDITION must NOT advance gen[1] in Pass 1 OR Pass 2!
        "X q1",
        "PUSH_CONDITION if b0",
        "R q1",
        "POP_CONDITION",
        "CX q1 q0",
        # Depth-0 unconditioned R q1 DOES advance gen[1], triggering Pass 2 remapping of q2 -> q1
        "R q1",
        "X q2",
        "CX q2 q0",
        "R q2",
    ]
    in_p = tmp_path / "cond_lockstep_in.kmx"
    out_p = tmp_path / "cond_lockstep_out.kmx"
    in_p.write_text("\n".join(lines) + "\n", encoding="utf-8")

    info = stream_optimize_dqi_kmx_file(in_p, out_p, reset_aware=True)
    assert info["qubits_before"] == 3
    assert info["qubits_after"] == 2
    out_lines = out_p.read_text(encoding="utf-8").splitlines()
    # Both q1 (including inside PUSH_CONDITION) and remapped q2 must be q1, never q2!
    assert not any("q2" in ln for ln in out_lines)
    assert "CX q1 q0" in out_lines
    assert out_lines.count("CX q1 q0") == 2


def test_round5_dqi_verify_tests_default_salt_first_and_respects_redraw_time_margin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """optimize_dqi tests '' salt first (fail-fast) and skips redraws below minimum time margin."""
    from types import SimpleNamespace
    from vqcc.optimizers.dqi_opt import optimize_dqi

    class _FakeKm:
        pass

    monkeypatch.setattr("vqcc.optimizers.dqi_opt.import_kickmix", lambda *_a, **_kw: _FakeKm())
    monkeypatch.setattr(
        "vqcc.optimizers.dqi_opt.shutil.disk_usage",
        lambda _p: SimpleNamespace(total=100 * 1024**3, used=98 * 1024**3, free=2 * 1024**3),
    )

    redraw_calls: list[int] = []

    def _spy_commute(src, dst, *, seed=1, max_swaps=8):
        redraw_calls.append(seed)
        Path(dst).write_bytes(Path(src).read_bytes() + bytes([seed]))
        return 1

    monkeypatch.setattr("vqcc.optimizers.binary_kmb_commute_cx", _spy_commute)

    verified_salts: list[str] = []

    class _FailDefaultRunner:
        def verify_dqi(self, path: Path, *, salt: str = "", require_zero_failures: bool = True) -> dict:
            verified_salts.append(salt)
            if salt == "":
                return {"status": "FAIL", "cost": None}
            return {"status": "PASS", "cost": 300e9}

    in_kmb = tmp_path / "dqi_fail.kmb"
    in_kmb.write_bytes(b"DQI_FAIL_DEFAULT" * 10)

    # 1. Failing baseline tests "" first (fail-fast without calling private-1/private-2) across all 8 default redraws
    res = optimize_dqi(
        in_kmb,
        tmp_path / "dqi_out.kmb",
        verifier_runner=_FailDefaultRunner(),
        verify_salts=("private-1", "", "private-2"),
        max_kmx_bytes_for_rewrite=10,
        max_seconds=60.0,
        baseline_cost=None,
    )
    assert res.improved is False
    assert verified_salts == [""] * 9
    assert redraw_calls == list(range(1, 9))

    # 2. Tight remaining time (<= 1.0s) prevents redraw launches cleanly
    redraw_calls.clear()
    verified_salts.clear()
    res_tight = optimize_dqi(
        in_kmb,
        tmp_path / "dqi_out_tight.kmb",
        verifier_runner=_FailDefaultRunner(),
        verify_salts=("private-1", "", "private-2"),
        max_kmx_bytes_for_rewrite=10,
        max_seconds=0.5,
        baseline_cost=None,
    )
    assert res_tight.improved is False
    assert verified_salts == [""]
    assert redraw_calls == []


def test_round5_invsqrt_strategy1b_threshold_boundary_65000(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """optimize_invsqrt skips strategy1b below 65000.0 and runs it at/above 65000.0."""
    from vqcc.optimizers.invsqrt_opt import optimize_invsqrt

    class _FakeCirc:
        num_qubits = 36

        def to_file(self, path: str, format: str = "kmb") -> None:
            Path(path).write_bytes(b"INVSQRT_CIRC")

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

    calls: list[int] = []

    def _fake_compact(km, **kw):
        calls.append(1)
        return _FakeCirc(), {"status": "ok", "qubits_opt": 36}

    monkeypatch.setattr("vqcc.optimizers.invsqrt_opt.build_compact_invsqrt_circuit", _fake_compact)

    class _FakeRunner:
        class paths:
            verifiers_dir = tmp_path / "no_ver"

        def verify_invsqrt(self, path: Path, *, salt: str = "") -> dict:
            return {"status": "PASS", "cost": 65000.0}

    in_kmb = tmp_path / "in.kmb"
    in_kmb.write_bytes(b"INVSQRT_CIRC")

    res_below = optimize_invsqrt(
        in_kmb,
        tmp_path / "out_below.kmb",
        verifier_runner=_FakeRunner(),
        baseline_cost=64999.9,
        max_seconds=300.0,
    )
    assert calls == []
    assert res_below.metrics["strategy1b"]["status"] == "skipped_baseline_below_threshold"

    res_at = optimize_invsqrt(
        in_kmb,
        tmp_path / "out_at.kmb",
        verifier_runner=_FakeRunner(),
        baseline_cost=65000.0,
        max_seconds=300.0,
    )
    assert calls == [1]
    assert res_at.metrics["strategy1b"]["status"] == "ok"


def test_round5_dfthcsos_anf_linearly_dependent_gf2_columns_exact_and_zero_qprod() -> None:
    """synthesize_anf_table handles linearly dependent nonlinear columns with exact reconstruction & zero q_prod."""
    A = 64
    addr = np.arange(A, dtype=np.int64)
    x = [(addr >> i) & 1 for i in range(6)]
    c0 = (x[0] & x[1]) ^ (x[2] & x[3])
    c1 = (x[0] & x[1]) ^ (x[4] & x[5])
    c2 = c0 ^ c1
    delta = (c0[:, None] | (c1[:, None] << 1) | (c2[:, None] << 2)).astype(np.int64)

    plan = synthesize_anf_table(delta, brot=3, max_temp_qubits=4, seed=2)
    assert plan["exact"] is True
    assert plan["n_init_and"] == plan["W_init"]
    assert plan["n_ccx"] == len(plan["bilinear_terms"])
    assert plan["total_toffoli_per_pass"] == plan["W_init"] + plan["n_ccx"]
    assert plan["n_scratch"] == 4
    assert plan["num_qubits"] <= 128

    # Reconstruct truth table in pure NumPy
    X = np.stack([((addr >> i) & 1).astype(np.uint8) for i in range(plan["num_addr_bits"])], axis=1)
    phi_cols = [np.ones(A, dtype=np.uint8)] + [X[:, i] for i in range(plan["num_addr_bits"])]
    for a_v, b_v in plan["basis_defs"]:
        phi = np.stack(phi_cols, axis=1)
        phi_cols.append(((phi @ a_v) & 1) & ((phi @ b_v) & 1))
    Phi = np.stack(phi_cols, axis=1)
    Y_rec_eff = (Phi @ plan["linear_phi"]) & 1
    for a_p, b_p, c_p in plan["bilinear_terms"]:
        Y_rec_eff ^= np.outer(((Phi @ a_p) & 1) & ((Phi @ b_p) & 1), c_p).astype(np.uint8)
    Y_rec = np.zeros((A, plan["M"]), dtype=np.uint8)
    Y_rec[:, plan["active_cols"]] = Y_rec_eff
    for ctrl_b, tgt_b in reversed(plan["col_ops"]):
        Y_rec[:, tgt_b] ^= Y_rec[:, ctrl_b]
    decoded = np.zeros_like(delta)
    for b in range(3):
        decoded[:, 0] |= Y_rec[:, b].astype(np.int64) << b
    assert np.array_equal(decoded, delta)


def test_round5_dqi_stream_unreferenced_non_syndrome_register_ancilla_no_keyerror(
    tmp_path: Path,
) -> None:
    """Unreferenced non-S* APPEND_TO_REGISTER ancilla must not raise KeyError in stream_optimize_dqi_kmx_file."""
    lines = [
        'REGISTER r0 "S0"',
        "APPEND_TO_REGISTER q0 r0",
        'REGISTER r1 "A0"',
        "APPEND_TO_REGISTER q1 r1",  # q1 declared in non-S* register, gates cancelled -> unreferenced!
        "APPEND_TO_REGISTER q2 r1",  # q2 declared in non-S* register, never used in any gate!
        "X q1",
        "X q1",
        "CX q0 q3",
        "CX q3 q0",
    ]
    in_p = tmp_path / "unref_ancilla_in.kmx"
    in_p.write_text("\n".join(lines) + "\n", encoding="utf-8")

    for reset_aware in (False, True):
        out_p = tmp_path / f"unref_ancilla_out_{reset_aware}.kmx"
        info = stream_optimize_dqi_kmx_file(in_p, out_p, reset_aware=reset_aware)
        assert info["protected_syndrome_qubits"] == 1
        assert info["gates_cancelled"] == 2
        assert info["qubits_before"] == 4
        assert info["qubits_after"] <= 4
        assert out_p.is_file()

    # Subcase where ONLY unreferenced non-S* ancilla exists (empty intervals list)
    only_unref = tmp_path / "only_unref_in.kmx"
    only_unref.write_text(
        "\n".join([
            'REGISTER r0 "S0"',
            "APPEND_TO_REGISTER q0 r0",
            'REGISTER r1 "A0"',
            "APPEND_TO_REGISTER q1 r1",
            "X q1",
            "X q1",
        ]) + "\n",
        encoding="utf-8",
    )
    for reset_aware in (False, True):
        out_u = tmp_path / f"only_unref_out_{reset_aware}.kmx"
        info_u = stream_optimize_dqi_kmx_file(only_unref, out_u, reset_aware=reset_aware)
        assert info_u["gates_cancelled"] == 2
        assert info_u["qubits_after"] == 2
        assert out_u.is_file()
