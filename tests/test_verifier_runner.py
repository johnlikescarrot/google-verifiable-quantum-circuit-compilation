"""Tests for vqcc.verifier_runner."""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import pytest

from vqcc import REF_COST, TARGET_GM_SCORE
from vqcc.verifier_runner import (
    CommandOutput,
    VerifierPaths,
    VerifierRunner,
    check_dfthcsos_margins,
    compute_gm_score,
    extract_verifier_json,
    write_verification_summary,
)


def _write_fake_submission_zip(zip_path: Path) -> Path:
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("invsqrt.kmb", b"KMB_INVSQRT")
        zf.writestr("dqi.kmb", b"KMB_DQI")
        zf.writestr("dfthcsos/angle_k_0.kmb", b"KMB_ANGLE_0")
        zf.writestr("dfthcsos/submission.npz", b"NPZ_FAKE")
    return zip_path


def test_extract_verifier_json_handles_noisy_logs() -> None:
    stdout = (
        "[12:00:00] Loading FCIDUMP...\n"
        '{"partial": 1}\n'
        '{\n  "status": "PASS",\n  "score": 12345.6,\n  "num_qubits": 36\n}\n'
    )
    payload = extract_verifier_json(stdout, "warning: minor")
    assert payload["status"] == "PASS"
    assert payload["score"] == 12345.6


def test_compute_gm_score_matches_official_formula() -> None:
    costs = {
        "invsqrt": 60127.7864,
        "dqi": 305021730621.0,
        "dfthcsos": 244258787.4325,
    }
    gm = compute_gm_score(costs)
    expected = (
        (REF_COST["invsqrt"] / costs["invsqrt"])
        * (REF_COST["dqi"] / costs["dqi"])
        * (REF_COST["dfthcsos"] / costs["dfthcsos"])
    ) ** (1.0 / 3.0)
    assert gm == pytest.approx(expected, rel=1e-12)
    assert gm == pytest.approx(33.62520, abs=1e-4)
    assert compute_gm_score({"invsqrt": 0.0, "dqi": 1.0, "dfthcsos": 1.0}) == 0.0


def test_check_dfthcsos_margins_enforces_strict_floors() -> None:
    # Exact verified metrics of SOTA 2324e5f4 must PASS strict_margins=True
    sota_2324e5f4_metrics = {
        "error_1": 0.0199995000069118,
        "error_2": 0.0199995000018993,
        "E_gap": 3.914898000082758,
        "Lambda": 282.425,
        "lambda_eff": 46.8615,
    }
    passed, reasons = check_dfthcsos_margins(
        sota_2324e5f4_metrics, {"angles_qubits": 128}, strict_margins=True
    )
    assert passed is True
    assert reasons == []

    # Tight error_1 above 0.0199999 (but below raw 0.020) FAILS strict_margins=True, PASSES strict_margins=False
    tight_e1 = dict(sota_2324e5f4_metrics, error_1=0.01999995)
    passed_e1, reasons_e1 = check_dfthcsos_margins(
        tight_e1, {"angles_qubits": 128}, strict_margins=True
    )
    assert passed_e1 is False
    assert any("error_1" in r for r in reasons_e1)
    assert check_dfthcsos_margins(tight_e1, {"angles_qubits": 128}, strict_margins=False)[0] is True

    # Tight E_gap below 3.91489800001 (but above raw 3.914898) FAILS strict_margins=True, PASSES strict_margins=False
    tight_egap = dict(sota_2324e5f4_metrics, E_gap=3.914898000005)
    passed_gap, reasons_gap = check_dfthcsos_margins(
        tight_egap, {"angles_qubits": 128}, strict_margins=True
    )
    assert passed_gap is False
    assert any("E_gap" in r for r in reasons_gap)
    assert check_dfthcsos_margins(tight_egap, {"angles_qubits": 128}, strict_margins=False)[0] is True

    # Tight error_2 and Lambda floors also enforced under strict_margins=True
    tight_e2 = dict(sota_2324e5f4_metrics, error_2=0.01999995)
    assert check_dfthcsos_margins(tight_e2, {"angles_qubits": 128}, strict_margins=True)[0] is False
    tight_lam = dict(sota_2324e5f4_metrics, Lambda=49.000005)
    assert check_dfthcsos_margins(tight_lam, {"angles_qubits": 128}, strict_margins=True)[0] is False

    # Exceeding 128-qubit cap on ANGLE_k fails
    passed_q, reasons_q = check_dfthcsos_margins(
        sota_2324e5f4_metrics, {"angles_qubits": 129}, strict_margins=True
    )
    assert passed_q is False
    assert any("128" in r for r in reasons_q)


def test_verifier_runner_cli_flags_pythonpath_cwd_and_summary(tmp_path: Path) -> None:
    kick = tmp_path / "downloads" / "competition" / "kickmix"
    ver = tmp_path / "downloads" / "competition" / "verifiers"
    kick.mkdir(parents=True)
    ver.mkdir(parents=True)

    calls: list[tuple[list[str], Path, dict[str, str]]] = []

    def fake_exec(cmd, cwd, env, timeout_s):
        calls.append((list(cmd), cwd, env))
        script = cmd[1]
        salt = cmd[cmd.index("--salt") + 1] if "--salt" in cmd else ""
        if "verify_submission_invsqrt.py" in script:
            return CommandOutput(
                0,
                json.dumps(
                    {
                        "status": "PASS",
                        "score": 55000.0 if not salt else 55100.0,
                        "num_qubits": 36,
                        "toffoli_equivalent": 1520.0,
                        "toffoli_count": 1400.0,
                        "rotation_count": 32,
                        "circuit_sha256": "abc123",
                    }
                ),
                "",
                0.1,
            )
        if "verify_submission_dqi.py" in script:
            return CommandOutput(
                0,
                json.dumps(
                    {
                        "status": "PASS",
                        "score": 280000000000.0,
                        "num_qubits": 890,
                        "toffoli_count": 310000.0,
                        "value_errors": 0,
                        "phase_errors": 0,
                        "circuit_sha256": "def456",
                    }
                ),
                "",
                0.1,
            )
        return CommandOutput(
            0,
            json.dumps(
                {
                    "status": "PASS",
                    "score": 230000000.0,
                    "num_qubits": 405,
                    "toffoli_count": 12800.0,
                    "lambda_eff": 46.85,
                    "submission_sha256": "sub789",
                    "resources": {"angles_qubits": 128},
                    "metrics": {
                        "error_1": 0.01999,
                        "error_2": 0.01999,
                        "E_gap": 3.91491,
                        "Lambda": 282.4,
                        "lambda_eff": 46.85,
                    },
                }
            ),
            "",
            0.1,
        )

    runner = VerifierRunner(
        paths=VerifierPaths(kickmix_dir=kick, verifiers_dir=ver, python_executable="python3.13"),
        work_dir=tmp_path,
        executor=fake_exec,
        max_workers=4,
    )
    zip_path = _write_fake_submission_zip(tmp_path / "artifacts" / "submission.zip" if False else tmp_path / "submission.zip")
    summary = runner.verify_submission_zip(
        zip_path,
        salts=("", "private-1"),
        candidate_provenance={"invsqrt": "test", "dqi": "test", "dfthcsos": "test"},
    )
    assert summary["all_salts_pass"] is True
    assert summary["salts_tested"] == ["", "private-1"]
    assert summary["default_salt"]["gm_score"] > TARGET_GM_SCORE
    assert summary["worst_salt_gm_score"] <= summary["default_salt"]["gm_score"]
    assert summary["default_salt"]["dfthcsos"]["error_1"] == 0.01999
    assert summary["default_salt"]["dfthcsos"]["lambda_raw"] == 282.4
    assert len(calls) == 6
    for cmd, cwd, env in calls:
        assert cwd == ver.resolve()
        assert str(kick.resolve()) in env["PYTHONPATH"]
        assert str(ver.resolve()) in env["PYTHONPATH"]
        assert cmd[0] == "python3.13"

    # Verify schema compatibility with M3 submission_guard.VerificationSummary
    summary_path = write_verification_summary(summary, tmp_path / "verification_summary.json")
    from vqcc.submission_guard import VerificationSummary

    parsed = VerificationSummary.from_file(summary_path, submission_zip_path=zip_path)
    assert parsed.all_salts_pass is True
    assert parsed.worst_salt_gm_score == pytest.approx(summary["worst_salt_gm_score"])


def test_verifier_runner_rejects_dqi_nonzero_failed_shots(tmp_path: Path) -> None:
    kick = tmp_path / "kickmix"
    ver = tmp_path / "verifiers"
    kick.mkdir()
    ver.mkdir()

    def fake_exec(cmd, cwd, env, timeout_s):
        if "verify_submission_dqi.py" in cmd[1]:
            return CommandOutput(
                0,
                json.dumps(
                    {
                        "status": "PASS",
                        "score": 306423123329.0,
                        "num_qubits": 900,
                        "value_errors": 1,
                        "phase_errors": 0,
                    }
                ),
                "",
                0.1,
            )
        return CommandOutput(0, json.dumps({"status": "PASS", "score": 1.0}), "", 0.1)

    runner = VerifierRunner(
        paths=VerifierPaths(kickmix_dir=kick, verifiers_dir=ver),
        work_dir=tmp_path,
        executor=fake_exec,
    )
    dqi_file = tmp_path / "dqi.kmb"
    dqi_file.write_bytes(b"DQI")
    res = runner.verify_dqi(dqi_file, require_zero_failures=True)
    assert res["status"] == "FAIL"
    assert res["failed_shots"] == 1


def test_verifier_runner_handles_zero_budget_exhaustion_without_keyerror(tmp_path: Path) -> None:
    kick = tmp_path / "kickmix"
    ver = tmp_path / "verifiers"
    kick.mkdir()
    ver.mkdir()
    dft = tmp_path / "dfthcsos"
    dft.mkdir()
    (dft / "submission.npz").write_bytes(b"NPZ")
    inv = tmp_path / "invsqrt.kmb"
    dqi = tmp_path / "dqi.kmb"
    inv.write_bytes(b"INV")
    dqi.write_bytes(b"DQI")

    runner = VerifierRunner(
        paths=VerifierPaths(kickmix_dir=kick, verifiers_dir=ver),
        work_dir=tmp_path,
        executor=lambda *a: CommandOutput(0, '{"status":"PASS","score":1.0}', "", 0.0),
    )
    summary = runner.verify_portfolio(
        invsqrt_path=inv,
        dqi_path=dqi,
        dfthcsos_dir=dft,
        salts=("", "private-1"),
        total_budget_s=0.0,
    )
    assert summary["all_salts_pass"] is False
    assert summary["worst_salt_gm_score"] == 0.0
    assert summary["default_salt"]["gm_score"] == 0.0
    assert summary["default_salt"]["invsqrt"]["status"] == "SKIPPED"


@pytest.mark.integration
def test_kickmix_integration_sample_dfthcsos_math() -> None:
    if sys.version_info[:2] != (3, 13):
        pytest.skip("kickmix.so requires Python 3.13")
    paths = VerifierPaths.discover(".")
    if not (paths.kickmix_dir / "kickmix.so").is_file():
        pytest.skip("competition kickmix.so not present")
    runner = VerifierRunner(paths=paths)
    sample_dft = Path("downloads/competition/sample_submission/dfthcsos")
    if not sample_dft.is_dir():
        pytest.skip("sample_submission/dfthcsos not present")
    # The competition download can land partial sample data under Kaggle API
    # rate limits; only exercise the math wiring on a complete family.
    angle_files = sorted(sample_dft.glob("angle_k_*.kmb"))
    contiguous = (
        len(angle_files) > 0
        and [p.name for p in angle_files]
        == [f"angle_k_{i}.kmb" for i in range(len(angle_files))]
        and all(p.stat().st_size > 0 for p in angle_files)
    )
    if not contiguous or not (sample_dft / "submission.npz").is_file():
        pytest.skip("sample_submission/dfthcsos incomplete (partial competition download)")
    ver_root = Path("downloads/competition/verifiers")
    if not (ver_root / "dfthcsos" / "scoreinfra").is_dir():
        pytest.skip("dfthcsos scoreinfra sources not present in the cached bundle")
    res = runner.verify_dfthcsos(sample_dft, shots_per_address=2, strict_margins=False)
    assert res["status"] == "PASS"
    assert res["num_qubits"] == 730


def test_verify_portfolio_and_zip_use_task_weighted_timeouts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    kick = tmp_path / "kickmix"
    ver = tmp_path / "verifiers"
    kick.mkdir()
    ver.mkdir()
    dft = tmp_path / "dfthcsos"
    dft.mkdir()
    (dft / "submission.npz").write_bytes(b"NPZ")
    (dft / "angle_k_0.kmb").write_bytes(b"ANG0")
    inv = tmp_path / "invsqrt.kmb"
    dqi = tmp_path / "dqi.kmb"
    inv.write_bytes(b"INV")
    dqi.write_bytes(b"DQI")
    sub_zip = _write_fake_submission_zip(tmp_path / "submission.zip")

    # Deterministic monotonic clock so remaining == total_budget_s on salt 0
    monkeypatch.setattr("vqcc.verifier_runner.time.monotonic", lambda: 1000.0)

    recorded_timeouts: list[tuple[str, str, float]] = []

    def fake_exec(cmd, cwd, env, timeout_s):
        script = cmd[1]
        salt = cmd[cmd.index("--salt") + 1] if "--salt" in cmd else ""
        if "verify_submission_invsqrt.py" in script:
            recorded_timeouts.append(("invsqrt", salt, float(timeout_s)))
            return CommandOutput(0, json.dumps({"status": "PASS", "score": 60000.0}), "", 0.0)
        if "verify_submission_dqi.py" in script:
            recorded_timeouts.append(("dqi", salt, float(timeout_s)))
            return CommandOutput(
                0,
                json.dumps({"status": "PASS", "score": 300e9, "value_errors": 0, "phase_errors": 0}),
                "",
                0.0,
            )
        recorded_timeouts.append(("dfthcsos", salt, float(timeout_s)))
        return CommandOutput(
            0,
            json.dumps(
                {
                    "status": "PASS",
                    "score": 240e6,
                    "resources": {"angles_qubits": 128},
                    "metrics": {
                        "error_1": 0.0199995,
                        "error_2": 0.0199995,
                        "E_gap": 3.91489800008,
                        "Lambda": 282.4,
                        "lambda_eff": 46.86,
                    },
                }
            ),
            "",
            0.0,
        )

    runner = VerifierRunner(
        paths=VerifierPaths(kickmix_dir=kick, verifiers_dir=ver),
        work_dir=tmp_path,
        executor=fake_exec,
    )

    runner.verify_portfolio(
        invsqrt_path=inv,
        dqi_path=dqi,
        dfthcsos_dir=dft,
        salts=("", "private-1", "private-2", "private-3"),
        total_budget_s=5400.0,
    )
    salt0 = {task: t for task, s, t in recorded_timeouts if s == ""}
    # salt_budget = 5400 / 4 = 1350.0 -> (0.55, 0.35, 0.10)
    assert salt0["invsqrt"] == pytest.approx(1350.0 * 0.55)  # 742.5s > 600s
    assert salt0["dqi"] == pytest.approx(1350.0 * 0.35)      # 472.5s
    assert salt0["dfthcsos"] == pytest.approx(1350.0 * 0.10) # 135.0s

    recorded_timeouts.clear()
    runner.verify_submission_zip(
        sub_zip,
        salts=("", "private-1", "private-2", "private-3"),
        total_budget_s=5400.0,
    )
    zip_salt0 = {task: t for task, s, t in recorded_timeouts if s == ""}
    assert zip_salt0["invsqrt"] == pytest.approx(742.5)
    assert zip_salt0["dqi"] == pytest.approx(472.5)
    assert zip_salt0["dfthcsos"] == pytest.approx(135.0)

    # Verify min=60.0 floor and max caps (3600/5400/1800)
    recorded_timeouts.clear()
    runner.verify_portfolio(
        invsqrt_path=inv,
        dqi_path=dqi,
        dfthcsos_dir=dft,
        salts=("",),
        total_budget_s=200.0,
    )
    small = {task: t for task, _, t in recorded_timeouts}
    assert small["invsqrt"] == pytest.approx(110.0)
    assert small["dqi"] == pytest.approx(70.0)
    assert small["dfthcsos"] == pytest.approx(60.0)  # clamped at min 60s

    recorded_timeouts.clear()
    runner.verify_portfolio(
        invsqrt_path=inv,
        dqi_path=dqi,
        dfthcsos_dir=dft,
        salts=("",),
        total_budget_s=25000.0,
    )
    capped = {task: t for task, _, t in recorded_timeouts}
    assert capped["invsqrt"] == pytest.approx(3600.0)
    assert capped["dqi"] == pytest.approx(5400.0)
    assert capped["dfthcsos"] == pytest.approx(1800.0)


def test_verify_dfthcsos_records_margin_buffer_without_failing() -> None:
    """An official PASS must never be downgraded by the repo's refit buffer.

    Regression: `verify_dfthcsos(strict_margins=True)` turned the self-imposed
    REFIT_MARGIN_* buffer (error <= 0.0199999) into a hard FAIL, even though the
    official verifier had already accepted the archive (real limit: error < 0.020).
    Every realistic public factorization sits at 0.01999999996, so the whole
    component pool was discarded and the solve loop fell back to a 28.27 archive.
    """
    metrics = {
        "error_1": 0.019999999960002852,
        "error_2": 0.01999999996231642,
        "E_gap": 3.9148985,
        "Lambda": 49.0005,
        "lambda_eff": 46.86,
    }
    resources = {"angles_qubits": 128}

    ok, reasons = check_dfthcsos_margins(metrics, resources, strict_margins=True)
    assert ok is False and reasons

    payload = {"status": "PASS", "score": 244258787.4, "metrics": metrics, "resources": resources}
    runner = VerifierRunner.__new__(VerifierRunner)
    runner.work_dir = Path(".").resolve()
    runner.paths = VerifierPaths(Path("."), Path("."), "python")
    runner.executor = None
    runner.max_workers = None
    runner._run_script = lambda *a, **k: (payload, 0.1)  # type: ignore[assignment]

    res = runner.verify_dfthcsos(Path("."), strict_margins=True)
    assert res["status"] == "PASS"
    assert res["cost"] == 244258787.4
    assert res["margin_buffer_ok"] is False
    assert res["error_1"] == metrics["error_1"]
