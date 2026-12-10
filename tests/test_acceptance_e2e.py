"""Black-box end-to-end acceptance tests across M1 -> M2 -> M3 and GitHub Actions wiring."""

from __future__ import annotations

import io
import json
import re
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import yaml

from vqcc import (
    COMPETITION_SLUG,
    MAX_DAILY_SUBMISSIONS,
    MAX_GIT_FILE_BYTES,
    MIN_SUBMISSION_DELTA,
    TARGET_GM_SCORE,
)
from vqcc.analyze_entries import generate_analysis_report
from vqcc.build_submission import build_and_verify_submission, discover_candidate_pool
from vqcc.kaggle_client import KaggleClient, prepare_bundle_dir
from vqcc.repo_sync import (
    SYNC_STATUS_END,
    SYNC_STATUS_START,
    CommandResult,
    FileSizeLimitError,
    SecretLeakError,
    scan_text_for_secrets,
    sync_repo_to_remote,
    verify_staged_safe,
)
from vqcc.submission_guard import (
    KaggleSubmissionRecord,
    SubmitReceipt,
    VerificationSummary,
    load_state,
    run_submission_guard,
    save_state_atomic,
)
from vqcc.verifier_runner import CommandOutput, VerifierPaths, VerifierRunner

REPO_ROOT = Path(__file__).resolve().parent.parent


def _make_zip_bytes(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return buf.getvalue()


def _make_npz_bytes(scale: float = 1.0) -> bytes:
    buf = io.BytesIO()
    np.savez(
        buf,
        U=np.eye(2, dtype=np.float64) * scale,
        W=np.eye(2, dtype=np.float64) * scale,
        H2_I=np.zeros((2, 2), dtype=np.float64),
        H1_I=np.zeros((2, 2), dtype=np.float64),
        Hsym_lower=np.zeros(3, dtype=np.float64),
        tree_edges=np.array([[0, 1]], dtype=np.int64),
    )
    return buf.getvalue()


class _FakeHTTPResponse:
    def __init__(self, content: bytes) -> None:
        self._content = content
        self.status_code = 200
        self.headers = {"Content-Length": str(len(content))}

    def raise_for_status(self) -> None:
        return None

    def iter_content(self, chunk_size: int = 1024):
        for i in range(0, len(self._content), chunk_size):
            yield self._content[i : i + chunk_size]

    def close(self) -> None:
        return None


class _FakeHTTPSession:
    def __init__(self, url_map: dict[str, bytes]) -> None:
        self._url_map = url_map

    def get(self, url: str, stream: bool = True, timeout: int = 300) -> _FakeHTTPResponse:
        return _FakeHTTPResponse(self._url_map[url])

    def head(self, *args, **kwargs):  # pragma: no cover
        raise AssertionError("HTTP HEAD must never be called on signed GCS URLs")


class _FakeKaggleApi:
    def __init__(self, kernels, meta_by_ref, output_pages, comp_files) -> None:
        self._kernels = kernels
        self._meta_by_ref = meta_by_ref
        self._output_pages = output_pages
        self._comp_files = comp_files

    def competition_list_files(self, competition: str, page_token=None, page_size: int = 100):
        return SimpleNamespace(files=self._comp_files, next_page_token=None)

    def competition_download_file(self, competition: str, file_name: str, path=None, quiet=True, unzip=False):
        dest = Path(path) / file_name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"comp-stub")

    def kernels_list(self, **kwargs):
        assert "excludeNonAccessedDatasources" not in kwargs
        return self._kernels

    def kernels_pull(self, ref: str, path: str, metadata: bool = False, quiet: bool = True):
        out = Path(path)
        out.mkdir(parents=True, exist_ok=True)
        meta = self._meta_by_ref[ref]
        code_file = meta.get("code_file", f"{ref.split('/')[-1]}.ipynb")
        (out / code_file).write_text(
            json.dumps(
                {
                    "cells": [
                        {"cell_type": "markdown", "source": [f"# {meta['title']}\nGM Score: 33.62520"]},
                        {"cell_type": "code", "source": ["import numpy as np\nprint('done')"]},
                    ]
                }
            ),
            encoding="utf-8",
        )
        if metadata:
            (out / "kernel-metadata.json").write_text(json.dumps(meta), encoding="utf-8")
        return str(out)

    def list_kernel_session_output_page(self, owner: str, slug: str, page_token=None, page_size: int = 50):
        pages = self._output_pages[f"{owner}/{slug}"]
        idx = 0 if page_token is None else int(page_token)
        return pages[idx]


class _FakeSubmissionClient:
    def __init__(self, initial_records: list[KaggleSubmissionRecord], poll_sequence: list[KaggleSubmissionRecord]) -> None:
        self._initial = list(initial_records)
        self._poll_sequence = list(poll_sequence)
        self.submitted_files: list[tuple[Path, str, str]] = []
        self._submitted = False

    def list_submissions(self, competition: str) -> list[KaggleSubmissionRecord]:
        if not self._submitted:
            return list(self._initial)
        if len(self._poll_sequence) > 1:
            rec = self._poll_sequence.pop(0)
        else:
            rec = self._poll_sequence[0]
        return [rec, *self._initial]

    def submit_file(self, file_path: Path, message: str, competition: str) -> SubmitReceipt:
        self.submitted_files.append((file_path, message, competition))
        self._submitted = True
        return SubmitReceipt(ref=self._poll_sequence[-1].ref, transport="mock_bearer")


def _make_verifier_executor(
    *,
    invsqrt_cost: float = 55000.0,
    dqi_cost_default: float = 280_000_000_000.0,
    dqi_cost_private: float = 285_000_000_000.0,
    dfth_cost: float = 230_000_000.0,
    dqi_fragile_marker: bytes = b"DQI_FRAGILE",
):
    def _exec(cmd, cwd, env, timeout_s):
        script = cmd[1]
        target = Path(cmd[2])
        salt = cmd[cmd.index("--salt") + 1] if "--salt" in cmd else ""
        if "verify_submission_invsqrt.py" in script:
            return CommandOutput(
                0,
                json.dumps(
                    {
                        "status": "PASS",
                        "score": invsqrt_cost,
                        "num_qubits": 36,
                        "toffoli_count": 100,
                        "circuit_sha256": "inv_sha",
                    }
                ),
                "",
                0.01,
            )
        if "verify_submission_dqi.py" in script:
            raw = target.read_bytes()
            if raw == dqi_fragile_marker and salt != "":
                return CommandOutput(
                    0,
                    json.dumps(
                        {
                            "status": "PASS",
                            "score": 250_000_000_000.0,
                            "num_qubits": 890,
                            "value_errors": 1,
                            "phase_errors": 0,
                            "circuit_sha256": "dqi_fragile",
                        }
                    ),
                    "",
                    0.01,
                )
            cost = dqi_cost_default if salt == "" else dqi_cost_private
            return CommandOutput(
                0,
                json.dumps(
                    {
                        "status": "PASS",
                        "score": cost,
                        "num_qubits": 890,
                        "value_errors": 0,
                        "phase_errors": 0,
                        "circuit_sha256": "dqi_ok",
                    }
                ),
                "",
                0.01,
            )
        return CommandOutput(
            0,
            json.dumps(
                {
                    "status": "PASS",
                    "score": dfth_cost,
                    "num_qubits": 405,
                    "toffoli_count": 12500.0,
                    "lambda_eff": 46.80,
                    "submission_sha256": "dft_sha",
                    "resources": {"angles_qubits": 128},
                    "metrics": {
                        "error_1": 0.01990,
                        "error_2": 0.01990,
                        "E_gap": 3.91495,
                        "Lambda": 280.0,
                        "lambda_eff": 46.80,
                    },
                }
            ),
            "",
            0.01,
        )

    return _exec


def _bootstrap_m1_workspace(m1_root: Path) -> dict:
    sota_zip = _make_zip_bytes(
        {
            "invsqrt.kmb": b"INVSQRT_SOTA_V1",
            "dqi.kmb": b"DQI_ROBUST_V1",
            "dfthcsos/angle_k_0.kmb": b"ANGLE_0_V1",
            "dfthcsos/angle_k_1.kmb": b"ANGLE_1_V1",
            "dfthcsos/submission.npz": _make_npz_bytes(1.0),
        }
    )
    fragile_zip = _make_zip_bytes(
        {
            "invsqrt.kmb": b"INVSQRT_SOTA_V1",
            "dqi.kmb": b"DQI_FRAGILE",
            "dfthcsos/angle_k_0.kmb": b"ANGLE_0_ALT",
            "dfthcsos/submission.npz": _make_npz_bytes(2.0),
        }
    )
    url_map = {
        "https://gcs.example/sota/submission.zip": sota_zip,
        "https://gcs.example/sota/receipt.json": json.dumps(
            {"gm_score": 33.62520, "invsqrt": {"cost": 60127.79, "num_qubits": 37}}
        ).encode("utf-8"),
        "https://gcs.example/fragile/submission.zip": fragile_zip,
    }
    kernels = [
        SimpleNamespace(ref="u1/sota-kernel", title="SOTA 33.62520", author="u1", last_run_time=None, total_votes=25),
        SimpleNamespace(ref="u2/fragile-kernel", title="Fragile 33.61000", author="u2", last_run_time=None, total_votes=10),
    ]
    meta_by_ref = {
        "u1/sota-kernel": {
            "title": "SOTA 33.62520",
            "code_file": "sota-kernel.ipynb",
            "competition_sources": [COMPETITION_SLUG],
            "dataset_sources": [],
            "kernel_sources": [],
            "model_sources": [],
        },
        "u2/fragile-kernel": {
            "title": "Fragile 33.61000",
            "code_file": "fragile-kernel.ipynb",
            "competition_sources": [COMPETITION_SLUG],
            "dataset_sources": [],
            "kernel_sources": [],
            "model_sources": [],
        },
    }
    output_pages = {
        "u1/sota-kernel": [
            SimpleNamespace(
                files=[SimpleNamespace(file_name="submission.zip", url="https://gcs.example/sota/submission.zip")],
                log="invsqrt cost: 60127.79\ngm_score: 33.62520\n",
                next_page_token="1",
            ),
            SimpleNamespace(
                files=[SimpleNamespace(file_name="receipt.json", url="https://gcs.example/sota/receipt.json")],
                log="",
                next_page_token="",
            ),
        ],
        "u2/fragile-kernel": [
            SimpleNamespace(
                files=[SimpleNamespace(file_name="submission.zip", url="https://gcs.example/fragile/submission.zip")],
                log="ok",
                next_page_token="",
            ),
        ],
    }
    comp_files = [
        SimpleNamespace(name="kickmix/kickmix.so", total_bytes=128),
        SimpleNamespace(name="verifiers/invsqrt/verify_submission_invsqrt.py", total_bytes=64),
    ]
    client = KaggleClient(
        work_dir=m1_root,
        api=_FakeKaggleApi(kernels, meta_by_ref, output_pages, comp_files),
        http_session=_FakeHTTPSession(url_map),
        min_free_disk_bytes=1024,
    )
    manifest = client.run_download(
        output_dir="downloads",
        manifest_path="analysis/top10_manifest.json",
        limit=10,
        download_aux_sources=False,
    )
    generate_analysis_report(
        work_dir=m1_root,
        manifest_path="analysis/top10_manifest.json",
        report_path="analysis/ANALYSIS_REPORT.md",
    )
    return manifest


def _copy_tree(src: Path, dst: Path) -> None:
    for item in src.rglob("*"):
        rel = item.relative_to(src)
        target = dst / rel
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(item.read_bytes())


def test_e2e_m1_to_m2_manifest_bundle_build_and_summary(tmp_path: Path) -> None:
    """M1 -> M2 contract: manifest + top10-bundle cleanly feed build_submission -> VerificationSummary."""
    m1_root = tmp_path / "m1_runner"
    m1_root.mkdir()
    manifest = _bootstrap_m1_workspace(m1_root)
    assert len(manifest["entries"]) == 2
    assert (m1_root / "analysis" / "top10_manifest.json").is_file()
    report_md = (m1_root / "analysis" / "ANALYSIS_REPORT.md").read_text(encoding="utf-8")
    assert "Top-10 Kaggle Entries Analysis Report" in report_md
    assert "u1/sota-kernel" in report_md

    # Build M1 top10-bundle artifact and restore it into a clean M2 runner directory
    bundle_dir = m1_root / "artifacts" / "top10_bundle"
    bundle_stats = prepare_bundle_dir(
        m1_root, "analysis/top10_manifest.json", bundle_dir, max_bytes=50 * 1024 * 1024
    )
    assert bundle_stats["copied_files"] > 0

    m2_root = tmp_path / "m2_runner"
    m2_root.mkdir()
    _copy_tree(bundle_dir, m2_root)
    (m2_root / "analysis").mkdir(parents=True, exist_ok=True)
    (m2_root / "analysis" / "top10_manifest.json").write_text(
        (m1_root / "analysis" / "top10_manifest.json").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    kickmix_dir = m2_root / "downloads" / "competition" / "kickmix"
    verifiers_dir = m2_root / "downloads" / "competition" / "verifiers"
    kickmix_dir.mkdir(parents=True, exist_ok=True)
    verifiers_dir.mkdir(parents=True, exist_ok=True)

    pool = discover_candidate_pool(
        m2_root, manifest_path="analysis/top10_manifest.json", include_sample_submission=False
    )
    assert len(pool["invsqrt"]) == 1
    assert len(pool["dqi"]) == 2
    assert len(pool["dfthcsos"]) == 2

    runner = VerifierRunner(
        paths=VerifierPaths(kickmix_dir=kickmix_dir, verifiers_dir=verifiers_dir),
        work_dir=m2_root,
        executor=_make_verifier_executor(),
    )
    summary_dict = build_and_verify_submission(
        work_dir=m2_root,
        manifest_path="analysis/top10_manifest.json",
        out_zip="artifacts/submission.zip",
        summary_out="artifacts/verification_summary.json",
        verifier_runner=runner,
        salts=("", "private-1", "private-2", "private-3"),
        run_optimizers=False,
    )

    out_zip = m2_root / "artifacts" / "submission.zip"
    summary_path = m2_root / "artifacts" / "verification_summary.json"
    assert out_zip.is_file()
    assert summary_path.is_file()
    assert summary_dict["all_salts_pass"] is True
    assert summary_dict["worst_salt_gm_score"] > TARGET_GM_SCORE

    with zipfile.ZipFile(out_zip, "r") as zf:
        names = sorted(zf.namelist())
        assert "invsqrt.kmb" in names
        assert "dqi.kmb" in names
        assert "dfthcsos/submission.npz" in names
        assert any(n.startswith("dfthcsos/angle_k_") for n in names)
        # Fragile DQI failed private-1, so robust DQI must be packaged
        assert zf.read("dqi.kmb") == b"DQI_ROBUST_V1"

    parsed = VerificationSummary.from_file(summary_path, submission_zip_path=out_zip)
    assert parsed.all_salts_pass is True
    assert parsed.worst_salt_gm_score == pytest.approx(summary_dict["worst_salt_gm_score"])
    assert parsed.submission_zip_sha256 == summary_dict["submission_zip_sha256"]


def test_e2e_m2_to_m3_guard_enforces_monotonic_salts_sha_and_quota(tmp_path: Path) -> None:
    """M2 -> M3 contract: submission_guard enforces worst-salt monotonic, all_salts_pass, SHA uniqueness, 5/day quota."""
    m2_root = tmp_path / "m2"
    kickmix_dir = m2_root / "downloads" / "competition" / "kickmix"
    verifiers_dir = m2_root / "downloads" / "competition" / "verifiers"
    kickmix_dir.mkdir(parents=True)
    verifiers_dir.mkdir(parents=True)

    c_dir = m2_root / "downloads" / "top10" / "01_u__k" / "output"
    dft_dir = c_dir / "dfthcsos"
    dft_dir.mkdir(parents=True)
    (c_dir / "invsqrt.kmb").write_bytes(b"INV_E2E_1")
    (c_dir / "dqi.kmb").write_bytes(b"DQI_E2E_1")
    (dft_dir / "submission.npz").write_bytes(_make_npz_bytes())
    (dft_dir / "angle_k_0.kmb").write_bytes(b"ANG0_E2E_1")

    manifest_path = m2_root / "analysis" / "top10_manifest.json"
    manifest_path.parent.mkdir(parents=True)
    manifest_path.write_text(json.dumps({"entries": []}), encoding="utf-8")

    # Build initial high-scoring submission (> TARGET_GM_SCORE)
    runner_1 = VerifierRunner(
        paths=VerifierPaths(kickmix_dir=kickmix_dir, verifiers_dir=verifiers_dir),
        work_dir=m2_root,
        executor=_make_verifier_executor(invsqrt_cost=55000.0, dqi_cost_default=280e9, dqi_cost_private=285e9, dfth_cost=230e6),
    )
    summary_1 = build_and_verify_submission(
        work_dir=m2_root,
        manifest_path=manifest_path,
        out_zip="artifacts/submission.zip",
        summary_out="artifacts/verification_summary.json",
        verifier_runner=runner_1,
        salts=("", "private-1", "private-2", "private-3"),
        run_optimizers=False,
    )
    zip_1 = m2_root / "artifacts" / "submission.zip"
    sum_1 = m2_root / "artifacts" / "verification_summary.json"

    state_path = m2_root / "state" / "best_submission.json"
    save_state_atomic(
        state_path,
        {
            "competition": COMPETITION_SLUG,
            "best_kaggle_score": 28.09535,
            "best_kaggle_ref": 58437783,
            "best_local_worst_salt_gm_score": 28.09535,
            "best_local_default_salt_gm_score": 28.09535,
            "best_submission_sha256": None,
            "best_release_tag": None,
            "last_checked_utc": "2026-12-06T12:00:00Z",
            "history": [],
        },
    )

    now = datetime(2026, 12, 6, 15, 0, tzinfo=timezone.utc)
    prior_rec = KaggleSubmissionRecord(
        ref=58437783,
        status="COMPLETE",
        public_score=28.09535,
        private_score=None,
        date_utc=datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc),
        description="baseline",
    )
    new_rec = KaggleSubmissionRecord(
        ref=58440001,
        status="COMPLETE",
        public_score=summary_1["worst_salt_gm_score"],
        private_score=None,
        date_utc=now,
        description=f"sha256={summary_1['submission_zip_sha256'][:12]}",
    )
    client_1 = _FakeSubmissionClient([prior_rec], [new_rec])

    dec_1, completed_1 = run_submission_guard(
        summary_path=sum_1,
        submission_zip_path=zip_1,
        state_path=state_path,
        client=client_1,
        now_fn=lambda: now,
        sleep_fn=lambda _: None,
    )
    assert dec_1.approved is True
    assert dec_1.reason == "approved"
    assert completed_1 is not None and completed_1.ref == 58440001
    updated_state = load_state(state_path)
    assert updated_state["best_submission_sha256"] == summary_1["submission_zip_sha256"]
    assert updated_state["best_local_worst_salt_gm_score"] == pytest.approx(summary_1["worst_salt_gm_score"])
    assert len(updated_state["history"]) == 1

    # 1) Duplicate SHA-256 must be rejected
    dec_dup, completed_dup = run_submission_guard(
        summary_path=sum_1,
        submission_zip_path=zip_1,
        state_path=state_path,
        client=_FakeSubmissionClient([new_rec, prior_rec], []),
        now_fn=lambda: now,
    )
    assert dec_dup.approved is False
    assert dec_dup.reason == "duplicate_sha256"
    assert completed_dup is None

    # 2) Build a new distinct zip whose default_salt is HIGHER, but worst_salt is LOWER -> rejected
    (c_dir / "invsqrt.kmb").write_bytes(b"INV_E2E_2")
    runner_2 = VerifierRunner(
        paths=VerifierPaths(kickmix_dir=kickmix_dir, verifiers_dir=verifiers_dir),
        work_dir=m2_root,
        executor=_make_verifier_executor(invsqrt_cost=55000.0, dqi_cost_default=260e9, dqi_cost_private=350e9, dfth_cost=230e6),
    )
    zip_2 = m2_root / "artifacts" / "submission_2.zip"
    sum_2 = m2_root / "artifacts" / "verification_summary_2.json"
    summary_2 = build_and_verify_submission(
        work_dir=m2_root,
        manifest_path=manifest_path,
        out_zip=zip_2,
        summary_out=sum_2,
        verifier_runner=runner_2,
        salts=("", "private-1", "private-2", "private-3"),
        run_optimizers=False,
    )
    assert summary_2["default_salt"]["gm_score"] > summary_1["default_salt"]["gm_score"]
    assert summary_2["worst_salt_gm_score"] < summary_1["worst_salt_gm_score"]
    dec_nonmono, _ = run_submission_guard(
        summary_path=sum_2,
        submission_zip_path=zip_2,
        state_path=state_path,
        client=_FakeSubmissionClient([new_rec], []),
        now_fn=lambda: now,
    )
    assert dec_nonmono.approved is False
    assert dec_nonmono.reason == "not_monotonic_improvement"

    # 3) Failed salt (all_salts_pass == False) must be rejected even if worst_salt_gm_score patched high
    sum_2_data = json.loads(sum_2.read_text(encoding="utf-8"))
    sum_2_data["all_salts_pass"] = False
    sum_2_data["worst_salt_gm_score"] = 39.0
    sum_2.write_text(json.dumps(sum_2_data), encoding="utf-8")
    dec_fail, _ = run_submission_guard(
        summary_path=sum_2,
        submission_zip_path=zip_2,
        state_path=state_path,
        client=_FakeSubmissionClient([new_rec], []),
        now_fn=lambda: now,
    )
    assert dec_fail.approved is False
    assert dec_fail.reason == "verification_failed"

    # 4) 5/day quota reservation: 3 submissions already today UTC -> remaining=2 <= reserve=2.
    # A tiny improvement (< MIN_SUBMISSION_DELTA) below TARGET_GM_SCORE is blocked unless --force-reserve.
    # Reset state to baseline 28.09535 with different sha to test small delta below TARGET_GM_SCORE.
    small_state_path = m2_root / "state" / "small_state.json"
    save_state_atomic(
        small_state_path,
        {
            "competition": COMPETITION_SLUG,
            "best_kaggle_score": 34.0,
            "best_kaggle_ref": 58437783,
            "best_local_worst_salt_gm_score": 34.0,
            "best_local_default_salt_gm_score": 34.0,
            "best_submission_sha256": "0" * 64,
            "best_release_tag": None,
            "last_checked_utc": "2026-12-06T12:00:00Z",
            "history": [],
        },
    )
    sum_small = m2_root / "artifacts" / "summary_small.json"
    sum_small.write_text(
        json.dumps(
            {
                "all_salts_pass": True,
                "worst_salt_gm_score": 34.0 + MIN_SUBMISSION_DELTA * 0.5,
                "default_salt": {"gm_score": 34.0 + MIN_SUBMISSION_DELTA * 0.5},
                "per_salt": {"": {"gm_score": 34.0025, "all_pass": True}},
                "submission_zip_sha256": summary_1["submission_zip_sha256"],
            }
        ),
        encoding="utf-8",
    )
    three_today = [
        KaggleSubmissionRecord(
            ref=58440010 + i,
            status="COMPLETE",
            public_score=34.0,
            private_score=None,
            date_utc=now,
            description=f"today-{i}",
        )
        for i in range(MAX_DAILY_SUBMISSIONS - 2)
    ]
    dec_quota, _ = run_submission_guard(
        summary_path=sum_small,
        submission_zip_path=zip_1,
        state_path=small_state_path,
        client=_FakeSubmissionClient(three_today, []),
        dry_run=True,
        now_fn=lambda: now,
    )
    assert dec_quota.approved is False
    assert dec_quota.reason == "quota_reserved"
    assert dec_quota.remaining_slots == 2

    # With 5 submissions today UTC -> daily_quota_exhausted even for > TARGET_GM_SCORE
    five_today = [
        KaggleSubmissionRecord(
            ref=58440020 + i,
            status="COMPLETE",
            public_score=34.0,
            private_score=None,
            date_utc=now,
            description=f"full-{i}",
        )
        for i in range(MAX_DAILY_SUBMISSIONS)
    ]
    dec_exhausted, _ = run_submission_guard(
        summary_path=sum_1,
        submission_zip_path=zip_1,
        state_path=small_state_path,
        client=_FakeSubmissionClient(five_today, []),
        dry_run=True,
        now_fn=lambda: now,
    )
    assert dec_exhausted.approved is False
    assert dec_exhausted.reason == "daily_quota_exhausted"


def test_e2e_m3_repo_sync_size_secret_and_readme_with_real_git(tmp_path: Path) -> None:
    """M3 repo_sync contract on real git repo: <95 MB guard, secret scan, README SYNC_STATUS & [skip ci] push."""
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", "--initial-branch=main", str(remote)], check=True, capture_output=True)

    repo = tmp_path / "local"
    subprocess.run(["git", "init", "--initial-branch=main", str(repo)], check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Tester"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "tester@example.com"], cwd=repo, check=True)
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=repo, check=True)

    (repo / "README.md").write_text("# VQCC\n", encoding="utf-8")
    (repo / "state").mkdir()
    state_path = repo / "state" / "best_submission.json"
    state_path.write_text(
        json.dumps(
            {
                "competition": COMPETITION_SLUG,
                "best_kaggle_score": 35.42,
                "best_kaggle_ref": 58440001,
                "best_local_worst_salt_gm_score": 35.42,
                "best_local_default_salt_gm_score": 35.45,
                "best_submission_sha256": "abcdef0123456789" * 4,
                "best_release_tag": "submission-abcdef012345",
                "last_checked_utc": "2026-12-06T15:00:00Z",
                "history": [{"ref": 58440001}],
            }
        ),
        encoding="utf-8",
    )
    subprocess.run(["git", "add", "README.md", "state/best_submission.json"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "initial"], cwd=repo, check=True)
    subprocess.run(["git", "push", "-u", "origin", "main"], cwd=repo, check=True, capture_output=True)

    # 1) Secret leakage must be blocked and unstaged
    leak_file = repo / "analysis" / "leak.txt"
    leak_file.parent.mkdir(parents=True, exist_ok=True)
    leak_file.write_text("token=" + "KGAT" + "_0123456789abcdef0123456789abcdef\n", encoding="utf-8")
    subprocess.run(["git", "add", "analysis/leak.txt"], cwd=repo, check=True)
    with pytest.raises(SecretLeakError):
        verify_staged_safe(repo)
    leak_file.unlink()

    # 2) Oversized staged file (> 95 MB or custom max_file_bytes) must be blocked and unstaged
    big_file = repo / "analysis" / "oversized.bin"
    big_file.write_bytes(b"x" * 2048)
    subprocess.run(["git", "add", "analysis/oversized.bin"], cwd=repo, check=True)
    with pytest.raises(FileSizeLimitError):
        verify_staged_safe(repo, max_file_bytes=1024)
    big_file.unlink()

    # 3) Clean sync_repo_to_remote updates README SYNC_STATUS and pushes [skip ci] commit to origin/main
    (repo / "analysis" / "ANALYSIS_REPORT.md").write_text(
        "# Report\nUse `${{ secrets.KAGGLE_API_TOKEN }}` (`KGAT_*`).\n", encoding="utf-8"
    )
    res = sync_repo_to_remote(
        repo,
        paths=("analysis", "state", "README.md"),
        max_file_bytes=MAX_GIT_FILE_BYTES,
    )
    assert res.committed is True
    assert res.pushed is True
    assert "[skip ci]" in (res.commit_message or "")

    readme_text = (repo / "README.md").read_text(encoding="utf-8")
    assert SYNC_STATUS_START in readme_text
    assert SYNC_STATUS_END in readme_text
    assert "35.42" in readme_text
    assert scan_text_for_secrets(readme_text) == []

    # Verify remote main received the commit
    log_out = subprocess.check_output(
        ["git", "--git-dir", str(remote), "log", "-1", "--pretty=%s", "main"],
        text=True,
    ).strip()
    assert "[skip ci]" in log_out


def test_workflows_yaml_wiring_and_security_contracts() -> None:
    """Verify YAML validity, workflow_run chain, Python 3.13, secrets, permissions, and concurrency."""
    wf_dir = REPO_ROOT / ".github" / "workflows"
    core_files = {
        "download_top10.yml",
        "build_and_optimize.yml",
        "chemistry_challenger.yml",
        "submit_and_sync.yml",
        "harvest_top10.yml",
        "build_verify_submit.yml",
        "ci.yml",
        "arena_submit_pipeline.yml",
        "probe_kaggle.yml",
        "run_probe_verifiers.yml",
        "submit_verified_archive.yml",
    }
    actual_files = {p.name for p in wf_dir.glob("*.yml")}
    # Core pipeline workflows are mandatory; additional research workflows are
    # allowed but every workflow must parse and pass the secret scan below.
    assert core_files <= actual_files, sorted(core_files - actual_files)

    parsed: dict[str, dict] = {}
    raw_texts: dict[str, str] = {}
    for fname in sorted(actual_files):
        text = (wf_dir / fname).read_text(encoding="utf-8")
        raw_texts[fname] = text
        data = yaml.safe_load(text)
        assert isinstance(data, dict), f"{fname} did not parse to a YAML mapping"
        parsed[fname] = data
        # Zero hardcoded secret leaks in workflow files (allow regex/docs patterns, forbid real KGAT_ tokens)
        assert scan_text_for_secrets(text) == [], f"Secret pattern detected in {fname}"

    def _on_block(wf: dict) -> dict:
        # PyYAML parses unquoted `on:` as boolean True
        return wf.get("on") if "on" in wf else wf[True]

    dl = parsed["download_top10.yml"]
    bo = parsed["build_and_optimize.yml"]
    ss = parsed["submit_and_sync.yml"]
    ci = parsed["ci.yml"]
    pk = parsed["probe_kaggle.yml"]
    sv = parsed["submit_verified_archive.yml"]

    # Exact workflow_run name matching: M1 -> M2 -> M3
    assert dl["name"] == "Download and Analyze Top 10 Kaggle Entries"
    assert bo["name"] == "Build and Optimize Submission"
    assert ss["name"] == "Submit Best Archive and Sync Repo"

    bo_on = _on_block(bo)
    # The M1 -> M2 hand-off is by explicit dispatch, not `workflow_run`: the job
    # condition only admits `workflow_dispatch`/`push`, so a `workflow_run`
    # trigger produced nothing but "skipped" runs. The workflow still resolves the
    # newest successful M1 run by name, which is the contract that matters.
    assert "workflow_run" not in bo_on
    assert "workflow_dispatch" in bo_on
    assert f'--workflow "{dl["name"]}"' in raw_texts["build_and_optimize.yml"]

    ss_on = _on_block(ss)
    assert ss_on["workflow_run"]["workflows"] == [bo["name"]]
    assert "completed" in ss_on["workflow_run"]["types"]
    assert f'--workflow "{bo["name"]}"' in raw_texts["submit_and_sync.yml"]

    # Artifact & release handoff name alignment
    assert "name: top10-bundle" in raw_texts["download_top10.yml"]
    assert "name: top10-bundle" in raw_texts["build_and_optimize.yml"]
    assert "name: verification-summary" in raw_texts["build_and_optimize.yml"]
    assert "name: verification-summary" in raw_texts["submit_and_sync.yml"]
    assert "candidate-${SHA12}" in raw_texts["build_and_optimize.yml"]
    assert "-m vqcc.build_handoff" in raw_texts["submit_and_sync.yml"]

    # Arena always-submit pipeline: explicit dispatch, uploads, token only via the
    # masked kaggle_token dispatch input or the repository secret (never literal).
    ar = parsed["arena_submit_pipeline.yml"]
    assert ar["name"] == "Arena Submit Pipeline"
    ar_on = _on_block(ar)
    assert "workflow_dispatch" in ar_on and "workflow_run" not in ar_on
    ar_raw = raw_texts["arena_submit_pipeline.yml"]
    assert "python -m vqcc.arena_submit" in ar_raw
    assert "name: arena-submission" in ar_raw
    # token wiring must be env-level, from the secrets context, optionally behind
    # the masked kaggle_token input — and never a literal token
    assert re.search(
        r"KAGGLE_API_TOKEN: \$\{\{ (inputs\.kaggle_token \|\| )?secrets\.KAGGLE_API_TOKEN \}\}",
        ar_raw,
    )
    assert re.search(r"KGAT_[0-9a-f]{32}", ar_raw) is None
    assert 'python-version: "3.13"' in ar_raw

    # Python 3.13 setup on all kickmix/verifier/pipeline workflows
    for fname in (
        "download_top10.yml",
        "build_and_optimize.yml",
        "chemistry_challenger.yml",
        "submit_and_sync.yml",
        "arena_submit_pipeline.yml",
        "probe_kaggle.yml",
    ):
        jobs = parsed[fname]["jobs"]
        for job_name, job_cfg in jobs.items():
            assert job_cfg["runs-on"] == "ubuntu-latest", f"{fname}:{job_name} must run on ubuntu-latest"
            py_steps = [
                s for s in job_cfg["steps"] if str(s.get("uses", "")).startswith("actions/setup-python@")
            ]
            assert py_steps, f"{fname}:{job_name} missing actions/setup-python"
            assert str(py_steps[0]["with"]["python-version"]) == "3.13"

    ci_unit = ci["jobs"]["unit-tests"]
    assert "3.13" in [str(v) for v in ci_unit["strategy"]["matrix"]["python-version"]]
    ci_int = ci["jobs"]["integration-tests"]
    int_py = [s for s in ci_int["steps"] if str(s.get("uses", "")).startswith("actions/setup-python@")]
    assert str(int_py[0]["with"]["python-version"]) == "3.13"

    # KAGGLE_API_TOKEN passed strictly via the secrets context (optionally behind
    # the masked kaggle_token dispatch-input fallback), never a literal token
    for fname in (
        "download_top10.yml",
        "build_and_optimize.yml",
        "chemistry_challenger.yml",
        "submit_and_sync.yml",
        "probe_kaggle.yml",
    ):
        assert "secrets.KAGGLE_API_TOKEN" in raw_texts[fname]
        # no literal Kaggle token may ever be committed (the scanner regex above
        # legitimately contains the KGAT_ prefix, so match the full token shape)
        assert re.search(r"KGAT_[0-9a-f]{32}", raw_texts[fname]) is None

    # Permissions & concurrency declarations
    assert dl["permissions"] == {"contents": "write", "actions": "write"}
    assert bo["permissions"] == {"contents": "write", "actions": "write"}
    assert ss["permissions"] == {"contents": "write", "actions": "read"}
    assert ci["permissions"] == {"contents": "read"}

    # The explicit archive submitter is dispatch-only and must never echo the token
    sv_on = _on_block(sv)
    assert set(sv_on) == {"workflow_dispatch"}, "submit_verified_archive must not auto-trigger"
    assert sv["permissions"] == {"contents": "write"}
    assert "secrets.KAGGLE_API_TOKEN" in raw_texts["submit_verified_archive.yml"]
    assert re.search(r"KGAT_[0-9a-f]{32}", raw_texts["submit_verified_archive.yml"]) is None
    for line in raw_texts["submit_verified_archive.yml"].splitlines():
        if "echo" in line and ("${KAGGLE_API_TOKEN" in line or "$KAGGLE_API_TOKEN" in line):
            raise AssertionError("submit workflow must not echo the KAGGLE_API_TOKEN value")

    # The read-only Kaggle probe must never echo or persist the bearer token
    assert pk["permissions"] == {"contents": "write"}
    assert "KAGGLE_API_TOKEN" in raw_texts["probe_kaggle.yml"]
    for line in raw_texts["probe_kaggle.yml"].splitlines():
        if "echo" in line and ("${KAGGLE_API_TOKEN" in line or "$KAGGLE_API_TOKEN" in line):
            raise AssertionError("probe workflow must not echo the KAGGLE_API_TOKEN value")

    # `submit_and_sync.yml` must keep a repository-wide lock: it commits to main and
    # consumes a daily Kaggle slot, so two runs must never overlap.
    conc = parsed["submit_and_sync.yml"].get("concurrency")
    assert conc == {"group": "repo-sync-main", "cancel-in-progress": False}
    # `download_top10.yml` is also dispatched from research branches, where it
    # publishes branch artifacts instead of syncing main; its lock is therefore
    # scoped to the ref so a crowded main group cannot evict a branch download.
    conc = parsed["download_top10.yml"].get("concurrency")
    assert conc == {"group": "repo-sync-${{ github.ref }}", "cancel-in-progress": False}

    # Harvest + build/verify/submit workflows: Python 3.13, secret indirection, permissions
    harvest = parsed["harvest_top10.yml"]
    bvs = parsed["build_verify_submit.yml"]
    for fname, wf in (("harvest_top10.yml", harvest), ("build_verify_submit.yml", bvs)):
        for job_name, job_cfg in wf["jobs"].items():
            assert job_cfg["runs-on"] == "ubuntu-latest", f"{fname}:{job_name} must run on ubuntu-latest"
            py_steps = [
                s for s in job_cfg["steps"] if str(s.get("uses", "")).startswith("actions/setup-python@")
            ]
            assert py_steps, f"{fname}:{job_name} missing actions/setup-python"
            assert str(py_steps[0]["with"]["python-version"]) == "3.13"
        assert "secrets.KAGGLE_API_TOKEN" in raw_texts[fname]
        # never interpolate the secret into a run: line — env wiring only, either
        # the plain secret or the masked kaggle_token input with secret fallback
        assert re.search(
            r"KAGGLE_API_TOKEN: \$\{\{ (inputs\.kaggle_token \|\| )?secrets\.KAGGLE_API_TOKEN \}\}",
            raw_texts[fname],
        )
    assert harvest["permissions"] == {"contents": "write", "actions": "write"}
    assert bvs["permissions"] == {"contents": "write", "actions": "write"}
    assert "vqcc.harvest" in raw_texts["harvest_top10.yml"]
    assert "vqcc.portfolio_rank" in raw_texts["build_verify_submit.yml"]
    assert "vqcc.arena_submit" in raw_texts["build_verify_submit.yml"]
    assert "vqcc.select_submission" in raw_texts["build_verify_submit.yml"]


def test_build_and_optimize_workflow_round3_contracts() -> None:
    """Verify Round 3 concurrency, smart dqi-first backfill, and Python 3.13 integration test wiring."""
    bo_path = REPO_ROOT / ".github" / "workflows" / "build_and_optimize.yml"
    bo_raw = bo_path.read_text(encoding="utf-8")
    bo = yaml.safe_load(bo_raw)
    assert isinstance(bo, dict)
    assert scan_text_for_secrets(bo_raw) == []

    # Event-scoped concurrency: workflow_run/push share 'main-auto', workflow_dispatch/schedule stay isolated via run_id
    conc = bo.get("concurrency")
    assert conc == {
        "group": "build-and-optimize-${{ (github.event_name == 'push' || github.event_name == 'workflow_run') && 'main-auto' || github.run_id }}",
        "cancel-in-progress": True,
    }

    steps = bo["jobs"]["build-and-optimize"]["steps"]
    backfill_step = next(
        s for s in steps if isinstance(s, dict) and s.get("name") == "Download competition binaries & backfill missing SOTA candidates"
    )
    bf_run = backfill_step["run"]
    assert 'if not pool["dqi"] or not pool["invsqrt"] or not pool["dfthcsos"]:' in bf_run
    assert 'manifest_path="artifacts/_backfill_manifest.json"' in bf_run
    assert "download_aux_sources=False" in bf_run
    assert "download_aux_sources=True" in bf_run
    assert "aux_max_seconds=90.0" in bf_run
    assert "aux_max_kernels=3" in bf_run
    assert "aux_max_datasets=3" in bf_run
    # Backfill must run fast top-10 kernel fetch BEFORE bounded aux fallback
    assert bf_run.index("download_aux_sources=False") < bf_run.index("download_aux_sources=True")

    test_step = next(
        s for s in steps if isinstance(s, dict) and s.get("name") == "Run unit & Python 3.13 integration tests"
    )
    assert 'PYTHONPATH=src pytest -v -m "not integration" tests/' in test_step["run"]
    assert 'PYTHONPATH=src:downloads/competition/verifiers pytest -v -m "integration" tests/' in test_step["run"]

    # A branch dispatch can run the selective challenger without merging it first.
    dispatch_inputs = bo[True]["workflow_dispatch"]["inputs"]
    assert dispatch_inputs["challenger_mode"]["type"] == "boolean"
    checkout_step = next(s for s in steps if isinstance(s, dict) and s.get("name") == "Checkout repository")
    assert checkout_step["with"]["ref"] == "${{ github.event_name == 'workflow_dispatch' && github.ref_name || 'main' }}"
    challenger_step = next(
        s for s in steps if isinstance(s, dict) and s.get("name") == "Run selective chemistry-parts challenger"
    )
    assert challenger_step["if"] == "inputs.challenger_mode"
    assert "python -m vqcc.chemistry_challenger" in challenger_step["run"]
    assert "--skip-competition-download" in challenger_step["run"]
    regular_build_step = next(
        s for s in steps if isinstance(s, dict) and s.get("name") == "Build, optimize, and multi-salt verify submission.zip"
    )
    assert regular_build_step["if"] == "${{ !inputs.challenger_mode }}"
    require_step = next(
        s for s in steps if isinstance(s, dict) and s.get("name") == "Require a verified challenger improvement"
    )
    assert "refusing to trigger submission" in require_step["run"]


def test_workspace_state_schema_and_readme_sync_status() -> None:
    """Validate repository state/best_submission.json schema, README SYNC_STATUS, and .gitignore."""
    state_path = REPO_ROOT / "state" / "best_submission.json"
    assert state_path.is_file()
    raw_state = json.loads(state_path.read_text(encoding="utf-8"))

    required_keys = {
        "competition",
        "best_kaggle_score",
        "best_kaggle_ref",
        "best_local_worst_salt_gm_score",
        "best_local_default_salt_gm_score",
        "best_submission_sha256",
        "best_release_tag",
        "last_checked_utc",
        "history",
    }
    assert required_keys.issubset(raw_state.keys())
    assert raw_state["competition"] == COMPETITION_SLUG
    assert isinstance(raw_state["best_kaggle_score"], (int, float))
    assert isinstance(raw_state["best_local_worst_salt_gm_score"], (int, float))
    assert isinstance(raw_state["best_local_default_salt_gm_score"], (int, float))
    assert isinstance(raw_state["history"], list)

    loaded = load_state(state_path)
    assert loaded["competition"] == COMPETITION_SLUG

    readme_path = REPO_ROOT / "README.md"
    assert readme_path.is_file()
    readme = readme_path.read_text(encoding="utf-8")
    assert "SYNC_STATUS" in readme
    assert SYNC_STATUS_START in readme
    assert SYNC_STATUS_END in readme
    assert scan_text_for_secrets(readme) == []

    gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
    for ignored in (".kaggle/", ".env", "*.kmb", "*.npz", "*.fcidump", "submission.zip", "downloads/", "artifacts/"):
        assert ignored in gitignore


def test_round5_submit_and_sync_workflow_timeout_and_reconciliation_e2e(tmp_path: Path) -> None:
    """Round 5: submit_and_sync.yml uses 60m timeout / --poll-timeout 2400 and reconciles timed-out COMPLETE records."""
    ss_path = REPO_ROOT / ".github" / "workflows" / "submit_and_sync.yml"
    ss_raw = ss_path.read_text(encoding="utf-8")
    ss = yaml.safe_load(ss_raw)
    assert ss["jobs"]["submit-and-sync"]["timeout-minutes"] == 60
    assert "--poll-timeout 2400" in ss_raw

    # End-to-end M2 -> M3 reconciliation when Kaggle already scored a timed-out upload
    m2_root = tmp_path / "m2_reconcile"
    kickmix_dir = m2_root / "downloads" / "competition" / "kickmix"
    verifiers_dir = m2_root / "downloads" / "competition" / "verifiers"
    kickmix_dir.mkdir(parents=True)
    verifiers_dir.mkdir(parents=True)

    c_dir = m2_root / "downloads" / "top10" / "01_u__k" / "output"
    dft_dir = c_dir / "dfthcsos"
    dft_dir.mkdir(parents=True)
    (c_dir / "invsqrt.kmb").write_bytes(b"INV_R5")
    (c_dir / "dqi.kmb").write_bytes(b"DQI_R5")
    (dft_dir / "submission.npz").write_bytes(_make_npz_bytes())
    (dft_dir / "angle_k_0.kmb").write_bytes(b"ANG0_R5")

    manifest_path = m2_root / "analysis" / "top10_manifest.json"
    manifest_path.parent.mkdir(parents=True)
    manifest_path.write_text(json.dumps({"entries": []}), encoding="utf-8")

    runner = VerifierRunner(
        paths=VerifierPaths(kickmix_dir=kickmix_dir, verifiers_dir=verifiers_dir),
        work_dir=m2_root,
        executor=_make_verifier_executor(),
    )
    summary = build_and_verify_submission(
        work_dir=m2_root,
        manifest_path=manifest_path,
        out_zip="artifacts/submission.zip",
        summary_out="artifacts/verification_summary.json",
        verifier_runner=runner,
        salts=("", "private-1"),
        run_optimizers=False,
    )
    zip_p = m2_root / "artifacts" / "submission.zip"
    sum_p = m2_root / "artifacts" / "verification_summary.json"
    state_p = m2_root / "state" / "best_submission.json"
    save_state_atomic(
        state_p,
        {
            "competition": COMPETITION_SLUG,
            "best_kaggle_score": 28.09535,
            "best_kaggle_ref": 58437783,
            "best_local_worst_salt_gm_score": 28.09535,
            "best_local_default_salt_gm_score": 28.09535,
            "best_submission_sha256": None,
            "best_release_tag": None,
            "last_checked_utc": "2026-12-06T12:00:00Z",
            "history": [],
        },
    )

    now = datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc)
    live_scored = KaggleSubmissionRecord(
        ref=59482755,
        status="COMPLETE",
        public_score=summary["worst_salt_gm_score"],
        private_score=None,
        date_utc=now,
        description=f"vqcc sha256={summary['submission_zip_sha256'][:12]}",
    )
    client = _FakeSubmissionClient([live_scored], [])
    dec, rec = run_submission_guard(
        summary_path=sum_p,
        submission_zip_path=zip_p,
        state_path=state_p,
        client=client,
        now_fn=lambda: now,
    )
    assert len(client.submitted_files) == 0
    assert dec.reason == "reconciled_existing_submission"
    assert rec == live_scored
    st = load_state(state_p)
    assert st["best_submission_sha256"] == summary["submission_zip_sha256"]
    assert st["best_kaggle_ref"] == 59482755
