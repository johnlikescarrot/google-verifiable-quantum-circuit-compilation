"""Tests for vqcc.verifier_runner."""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import pytest

from vqcc import REF_COST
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
    ok_metrics = {
        "error_1": 0.019994,
        "error_2": 0.019994,
        "E_gap": 3.914901,
        "Lambda": 49.0002,
        "lambda_eff": 46.86,
    }
    passed, reasons = check_dfthcsos_margins(
        ok_metrics, {"angles_qubits": 128}, strict_margins=True
    )
    assert passed is True
    assert reasons == []

    # Tight boundary that passes raw 0.020 but fails strict 0.019995 private-salt margin
    tight_metrics = dict(ok_metrics, error_1=0.019999)
    passed_strict, reasons_strict = check_dfthcsos_margins(
        tight_metrics, {"angles_qubits": 128}, strict_margins=True
    )
    assert passed_strict is False
    assert any("error_1" in r for r in reasons_strict)

    # Exceeding 128-qubit cap on ANGLE_k fails
    passed_q, reasons_q = check_dfthcsos_margins(
        ok_metrics, {"angles_qubits": 129}, strict_margins=True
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
    assert summary["default_salt"]["gm_score"] > 35.36103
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
    res = runner.verify_dfthcsos(sample_dft, shots_per_address=2, strict_margins=False)
    assert res["status"] == "PASS"
    assert res["num_qubits"] == 730
