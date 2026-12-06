"""Tests for vqcc.build_submission."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from vqcc.build_submission import (
    build_and_verify_submission,
    discover_candidate_pool,
    pack_submission_zip,
    stage_submission_dir,
)
from vqcc.submission_guard import VerificationSummary
from vqcc.verifier_runner import CommandOutput, VerifierPaths, VerifierRunner


def _make_dfth_dir(path: Path, npz_bytes: bytes, angle_bytes: list[bytes]) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    (path / "submission.npz").write_bytes(npz_bytes)
    for k, b in enumerate(angle_bytes):
        (path / f"angle_k_{k}.kmb").write_bytes(b)
    return path


def test_discover_candidate_pool_deduplicates_properly(tmp_path: Path) -> None:
    inv1 = tmp_path / "downloads" / "top10" / "01_a" / "output" / "invsqrt.kmb"
    inv1.parent.mkdir(parents=True)
    inv1.write_bytes(b"INV_A")

    dqi1 = tmp_path / "downloads" / "datasets" / "ds1" / "dqi.kmb"
    dqi1.parent.mkdir(parents=True)
    dqi1.write_bytes(b"DQI_A")

    # Same submission.npz bytes, DIFFERENT angle_k_0.kmb -> must NOT deduplicate together
    dft1 = _make_dfth_dir(tmp_path / "downloads" / "top10" / "01_a" / "output" / "dfthcsos", b"NPZ1", [b"ANG0_A"])
    dft2 = _make_dfth_dir(tmp_path / "downloads" / "top10" / "02_b" / "output" / "dfthcsos", b"NPZ1", [b"ANG0_B"])

    manifest = {
        "entries": [
            {
                "rank": 1,
                "ref": "user/a",
                "extracted_candidates": {
                    "invsqrt": [{"path": "downloads/top10/01_a/output/invsqrt.kmb"}],
                    "dqi": [],
                    "dfthcsos": [{"dir": "downloads/top10/01_a/output/dfthcsos"}],
                },
            }
        ]
    }
    m_path = tmp_path / "analysis" / "top10_manifest.json"
    m_path.parent.mkdir(parents=True)
    m_path.write_text(json.dumps(manifest), encoding="utf-8")

    pool = discover_candidate_pool(tmp_path, manifest_path=m_path)
    assert len(pool["invsqrt"]) == 1
    assert len(pool["dqi"]) == 1
    assert len(pool["dfthcsos"]) == 2
    assert {c.path for c in pool["dfthcsos"]} == {dft1.resolve(), dft2.resolve()}


def test_stage_purges_stale_angles_and_packs_valid_zip(tmp_path: Path) -> None:
    inv = tmp_path / "inv.kmb"
    dqi = tmp_path / "dqi.kmb"
    inv.write_bytes(b"INV")
    dqi.write_bytes(b"DQI")
    dft_src = _make_dfth_dir(tmp_path / "src_dft", b"NPZ", [b"A0", b"A1"])

    stage = tmp_path / "stage"
    (stage / "dfthcsos").mkdir(parents=True)
    # Plant stale angle_k_2.kmb and angle_k_99.kmb
    (stage / "dfthcsos" / "angle_k_2.kmb").write_bytes(b"STALE2")
    (stage / "dfthcsos" / "angle_k_99.kmb").write_bytes(b"STALE99")

    stage_submission_dir(stage, invsqrt_path=inv, dqi_path=dqi, dfthcsos_dir=dft_src)
    assert not (stage / "dfthcsos" / "angle_k_2.kmb").exists()
    assert not (stage / "dfthcsos" / "angle_k_99.kmb").exists()

    out_zip = pack_submission_zip(stage, tmp_path / "artifacts" / "submission.zip")
    with zipfile.ZipFile(out_zip, "r") as zf:
        assert sorted(zf.namelist()) == [
            "dfthcsos/angle_k_0.kmb",
            "dfthcsos/angle_k_1.kmb",
            "dfthcsos/submission.npz",
            "dqi.kmb",
            "invsqrt.kmb",
        ]


def test_build_and_verify_submission_selects_private_salt_robust_candidate(tmp_path: Path) -> None:
    kick = tmp_path / "downloads" / "competition" / "kickmix"
    ver = tmp_path / "downloads" / "competition" / "verifiers"
    kick.mkdir(parents=True)
    ver.mkdir(parents=True)

    # Create 2 DQI candidates: dqi_fragile (cheaper on default salt, fails private-1)
    # and dqi_robust (slightly higher cost, passes all salts with 0 failures)
    c_dir = tmp_path / "downloads" / "top10" / "01_user__kern" / "output"
    c_dir.mkdir(parents=True)
    inv_p = c_dir / "invsqrt.kmb"
    inv_p.write_bytes(b"INV_GOOD")
    dqi_fragile = c_dir / "dqi_fragile.kmb"
    dqi_fragile.write_bytes(b"DQI_FRAGILE")
    dqi_robust = c_dir / "dqi_robust.kmb"
    dqi_robust.write_bytes(b"DQI_ROBUST")
    dft_dir = _make_dfth_dir(c_dir / "dfthcsos", b"NPZ_GOOD", [b"A0", b"A1"])

    m_path = tmp_path / "analysis" / "top10_manifest.json"
    m_path.parent.mkdir(parents=True)
    m_path.write_text(json.dumps({"entries": []}), encoding="utf-8")

    def fake_exec(cmd, cwd, env, timeout_s):
        script = cmd[1]
        target = Path(cmd[2])
        salt = cmd[cmd.index("--salt") + 1] if "--salt" in cmd else ""
        if "verify_submission_invsqrt.py" in script:
            return CommandOutput(
                0,
                json.dumps({"status": "PASS", "score": 55000.0, "num_qubits": 36, "circuit_sha256": "i1"}),
                "",
                0.05,
            )
        if "verify_submission_dqi.py" in script:
            content = target.read_bytes()
            if content == b"DQI_FRAGILE":
                fails = 0 if salt == "" else 1
                return CommandOutput(
                    0,
                    json.dumps(
                        {
                            "status": "PASS",
                            "score": 270000000000.0,
                            "num_qubits": 890,
                            "value_errors": fails,
                            "phase_errors": 0,
                            "circuit_sha256": "df",
                        }
                    ),
                    "",
                    0.05,
                )
            return CommandOutput(
                0,
                json.dumps(
                    {
                        "status": "PASS",
                        "score": 280000000000.0,
                        "num_qubits": 890,
                        "value_errors": 0,
                        "phase_errors": 0,
                        "circuit_sha256": "dr",
                    }
                ),
                "",
                0.05,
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
                    "submission_sha256": "sub1",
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
            0.05,
        )

    runner = VerifierRunner(
        paths=VerifierPaths(kickmix_dir=kick, verifiers_dir=ver),
        work_dir=tmp_path,
        executor=fake_exec,
    )
    summary = build_and_verify_submission(
        work_dir=tmp_path,
        manifest_path=m_path,
        out_zip="artifacts/submission.zip",
        summary_out="artifacts/verification_summary.json",
        verifier_runner=runner,
        salts=("", "private-1", "private-2"),
        run_optimizers=False,
    )

    assert summary["all_salts_pass"] is True
    assert summary["worst_salt_gm_score"] > 35.36103
    assert "dqi_robust.kmb" in summary["candidate_provenance"]["dqi"] or (
        (tmp_path / "artifacts" / "submission.zip").is_file()
    )
    with zipfile.ZipFile(tmp_path / "artifacts" / "submission.zip", "r") as zf:
        assert zf.read("dqi.kmb") == b"DQI_ROBUST"

    # Verify M3 submission_guard compatibility
    parsed = VerificationSummary.from_file(
        tmp_path / "artifacts" / "verification_summary.json",
        submission_zip_path=tmp_path / "artifacts" / "submission.zip",
    )
    assert parsed.all_salts_pass is True


def test_stage_submission_dir_refuses_raw_kmx_copy_without_kickmix(tmp_path: Path) -> None:
    from vqcc.build_submission import BuildSubmissionError

    inv_kmx = tmp_path / "invsqrt.kmx"
    dqi_kmb = tmp_path / "dqi.kmb"
    inv_kmx.write_text("X q0\n", encoding="utf-8")
    dqi_kmb.write_bytes(b"DQI")
    dft_src = _make_dfth_dir(tmp_path / "src_dft", b"NPZ", [b"A0"])

    with pytest.raises(BuildSubmissionError, match="Cannot convert"):
        stage_submission_dir(
            tmp_path / "stage",
            invsqrt_path=inv_kmx,
            dqi_path=dqi_kmb,
            dfthcsos_dir=dft_src,
            kickmix_dir=tmp_path / "nonexistent_kickmix",
        )


def test_build_submission_validates_stage_a_shot_multiples_and_workflow_flag(tmp_path: Path) -> None:
    import yaml

    with pytest.raises(ValueError, match="multiple of 64"):
        build_and_verify_submission(work_dir=tmp_path, stage_a_shots_x=1)
    with pytest.raises(ValueError, match="multiple of 256"):
        build_and_verify_submission(work_dir=tmp_path, stage_a_dqi_shots=100)

    wf_path = Path(".github/workflows/build_and_optimize.yml")
    wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
    run_block = "\n".join(
        step.get("run", "")
        for step in wf["jobs"]["build-and-optimize"]["steps"]
        if isinstance(step, dict)
    )
    assert "--stage-a-shots-x 64" in run_block
    assert "--stage-a-shots-x 1" not in run_block
