"""Empirical regression tests authored by Gate 2 Challenger.

Each test captures a reproducible bug or SPEC/contract violation discovered
during empirical probing against real competition inputs and contracts.
"""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pytest

from vqcc.build_submission import discover_candidate_pool
from vqcc.kaggle_client import prepare_bundle_dir
from vqcc.optimizers import cancel_adjacent_self_inverse_lines, compact_ancilla_qubits
from vqcc.optimizers.dfthcsos_opt import DFTHCModel, refit_weights_slsqp
from vqcc.optimizers.invsqrt_opt import find_rotation_sites, rewrite_rotation_lines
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
    bin_file.write_bytes(b"\x00\x01KGAT_fake_challenger_test_token_0000\x00")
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
            commit_message="chore: sync with token KGAT_fake_challenger_test_token_0000",
            runner=mock_runner,
        )
