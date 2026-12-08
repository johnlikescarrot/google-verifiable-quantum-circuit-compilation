"""The Λ-candidate assembler must reuse the tested verifier path, not re-implement it."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from vqcc.lambda_candidate import LambdaCandidateError, assemble_lambda_candidate, unpack_archive
from vqcc.verifier_runner import CommandOutput, VerifierPaths, VerifierRunner


def _fake_archive(path: Path) -> Path:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("invsqrt.kmb", b"KMB_INVSQRT")
        zf.writestr("dqi.kmb", b"KMB_DQI")
        zf.writestr("dfthcsos/angle_k_0.kmb", b"KMB_ANGLE_0")
        zf.writestr("dfthcsos/submission.npz", b"NPZ_OLD")
    return path


def _fake_refit_dir(root: Path) -> Path:
    refit = root / "refit"
    (refit).mkdir(parents=True)
    (refit / "submission.npz").write_bytes(b"NPZ_REFIT")
    (refit / "angle_k_0.kmb").write_bytes(b"KMB_ANGLE_0")
    return refit


def _runner(tmp_path: Path, *, dfth_pass: bool = True, salt_fail: set[str] | None = None) -> VerifierRunner:
    kick = tmp_path / "kickmix"
    ver = tmp_path / "verifiers"
    kick.mkdir(exist_ok=True)
    ver.mkdir(exist_ok=True)
    salt_fail = salt_fail or set()

    def fake_exec(cmd, cwd, env, timeout_s):  # noqa: ANN001
        script = str(cmd[1])
        salt = ""
        if "--salt" in cmd:
            salt = cmd[cmd.index("--salt") + 1]
        if "verify_submission_invsqrt.py" in script:
            return CommandOutput(0, json.dumps({"status": "PASS", "score": 55000.0, "num_qubits": 36}), "", 0.1)
        if "verify_submission_dqi.py" in script:
            return CommandOutput(0, json.dumps({"status": "PASS", "score": 2.8e11, "num_qubits": 890}), "", 0.1)
        status = "PASS" if dfth_pass and salt not in salt_fail else "FAIL"
        return CommandOutput(
            0,
            json.dumps(
                {
                    "status": status,
                    "score": 2.3e8 if status == "PASS" else 0.0,
                    "num_qubits": 405,
                    "lambda_eff": 46.85,
                    "metrics": {
                        "error_1": 0.01999,
                        "error_2": 0.01999,
                        "E_gap": 3.91491,
                        "Lambda": 282.4,
                        "lambda_eff": 46.85,
                    },
                }
            ),
            "" if status == "PASS" else "dfthcsos gate failed",
            0.1,
        )

    return VerifierRunner(
        paths=VerifierPaths(kickmix_dir=kick, verifiers_dir=ver, python_executable="python3.13"),
        work_dir=tmp_path,
        executor=fake_exec,
    )


def test_unpack_archive_locates_all_members(tmp_path: Path) -> None:
    archive = _fake_archive(tmp_path / "submission.zip")
    parts = unpack_archive(archive, tmp_path / "work")
    assert parts["invsqrt"].read_bytes() == b"KMB_INVSQRT"
    assert parts["dqi"].read_bytes() == b"KMB_DQI"
    assert (parts["dfthcsos"] / "submission.npz").is_file()


def test_unpack_archive_rejects_incomplete_archive(tmp_path: Path) -> None:
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad, "w") as zf:
        zf.writestr("invsqrt.kmb", b"x")
    with pytest.raises(LambdaCandidateError, match="must contain"):
        unpack_archive(bad, tmp_path / "work")


def test_unpack_archive_rejects_zip_slip(tmp_path: Path) -> None:
    bad = tmp_path / "slip.zip"
    with zipfile.ZipFile(bad, "w") as zf:
        zf.writestr("../evil.txt", b"x")
        zf.writestr("invsqrt.kmb", b"x")
        zf.writestr("dqi.kmb", b"x")
        zf.writestr("dfthcsos/submission.npz", b"x")
    with pytest.raises(LambdaCandidateError, match="unsafe"):
        unpack_archive(bad, tmp_path / "work")


def test_assembler_packs_and_verifies_all_salts(tmp_path: Path) -> None:
    archive = _fake_archive(tmp_path / "submission.zip")
    refit = _fake_refit_dir(tmp_path)
    out_zip = tmp_path / "out" / "submission.zip"
    summary_out = tmp_path / "out" / "summary.json"
    summary = assemble_lambda_candidate(
        archive=archive,
        refit_dfthcsos=refit,
        out_zip=out_zip,
        salts=["", "private-1"],
        work_dir=tmp_path / "work",
        summary_out=summary_out,
        runner=_runner(tmp_path),
    )
    assert summary["all_salts_pass"] is True
    assert summary["status"] == "verified"
    assert summary["salts_tested"] == ["", "private-1"]
    assert summary["probe"]["status"] == "PASS"
    assert out_zip.is_file()
    with zipfile.ZipFile(out_zip) as zf:
        assert zf.read("dfthcsos/submission.npz") == b"NPZ_REFIT"
        assert zf.read("invsqrt.kmb") == b"KMB_INVSQRT"
    written = json.loads(summary_out.read_text())
    assert written["all_salts_pass"] is True
    assert written["worst_salt_gm_score"] > 30.0


def test_assembler_rejects_when_the_refit_fails_the_official_gate(tmp_path: Path) -> None:
    archive = _fake_archive(tmp_path / "submission.zip")
    refit = _fake_refit_dir(tmp_path)
    summary = assemble_lambda_candidate(
        archive=archive,
        refit_dfthcsos=refit,
        out_zip=tmp_path / "out" / "submission.zip",
        salts=[""],
        work_dir=tmp_path / "work",
        summary_out=tmp_path / "out" / "summary.json",
        runner=_runner(tmp_path, dfth_pass=False),
    )
    assert summary["status"] == "rejected"
    assert summary["stage"] == "dfthcsos_verifier"
    assert summary["all_salts_pass"] is False


def test_assembler_rejects_when_one_salt_fails(tmp_path: Path) -> None:
    archive = _fake_archive(tmp_path / "submission.zip")
    refit = _fake_refit_dir(tmp_path)
    summary = assemble_lambda_candidate(
        archive=archive,
        refit_dfthcsos=refit,
        out_zip=tmp_path / "out" / "submission.zip",
        salts=["", "private-1"],
        work_dir=tmp_path / "work",
        summary_out=tmp_path / "out" / "summary.json",
        runner=_runner(tmp_path, salt_fail={"private-1"}),
    )
    assert summary["status"] == "rejected"
    assert summary["all_salts_pass"] is False
    assert summary["per_salt"]["private-1"]["all_pass"] is False
    assert json.loads((tmp_path / "out" / "summary.json").read_text())["status"] == "rejected"


def test_assembler_requires_a_refit_submission(tmp_path: Path) -> None:
    refit = tmp_path / "empty_refit"
    refit.mkdir()
    with pytest.raises(LambdaCandidateError, match="no submission.npz"):
        assemble_lambda_candidate(
            archive=_fake_archive(tmp_path / "submission.zip"),
            refit_dfthcsos=refit,
            out_zip=tmp_path / "out.zip",
            work_dir=tmp_path / "work",
            runner=_runner(tmp_path),
        )
