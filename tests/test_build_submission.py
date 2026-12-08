"""Tests for vqcc.build_submission."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from vqcc import TARGET_GM_SCORE
from vqcc import build_submission as bsm
from vqcc.build_submission import (
    CandidateItem,
    _select_best_joint_portfolio,
    build_and_verify_submission,
    discover_candidate_pool,
    pack_submission_zip,
    seed_pool_from_releases,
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


def test_joint_portfolio_selection_optimizes_worst_salt_gm() -> None:
    def candidate(task: str, label: str) -> CandidateItem:
        return CandidateItem(task, Path(label), label, label)

    def result(cost: float) -> dict[str, object]:
        return {"status": "PASS", "cost": cost}

    inv_a = candidate("invsqrt", "inv-a")
    inv_b = candidate("invsqrt", "inv-b")
    dqi_x = candidate("dqi", "dqi-x")
    dqi_y = candidate("dqi", "dqi-y")
    dft = candidate("dfthcsos", "dft")

    # Per-task minimax would choose inv-b (worst cost 3) and dqi-y (worst cost 3),
    # producing a worst-salt cost product of 6. The joint optimum is inv-a + dqi-x:
    # their opposing salt profiles yield a product of 4 on both salts.
    selected, diagnostics = _select_best_joint_portfolio(
        {
            "invsqrt": [
                (inv_a, {"": result(1.0), "private-1": result(4.0)}),
                (inv_b, {"": result(2.0), "private-1": result(3.0)}),
            ],
            "dqi": [
                (dqi_x, {"": result(4.0), "private-1": result(1.0)}),
                (dqi_y, {"": result(3.0), "private-1": result(2.0)}),
            ],
            "dfthcsos": [(dft, {"": result(1.0), "private-1": result(1.0)})],
        },
        salts=("", "private-1"),
    )

    assert selected == {"invsqrt": inv_a, "dqi": dqi_x, "dfthcsos": dft}
    assert diagnostics["selection_status"] == "selected"
    assert diagnostics["combinations_scored"] == 4
    assert diagnostics["selected_worst_salt_gm_score"] is not None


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
    assert summary["worst_salt_gm_score"] > TARGET_GM_SCORE
    assert summary["portfolio_selection"]["selection_status"] == "selected"
    assert summary["portfolio_selection"]["selected_worst_salt_gm_score"] == pytest.approx(
        summary["worst_salt_gm_score"]
    )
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


def _setup_pipeline_workspace(
    tmp_path: Path,
    *,
    with_sample: bool = True,
    top10_inv_pass: bool = True,
) -> tuple[Path, VerifierRunner, list[tuple[str, str, str]]]:
    kick = tmp_path / "downloads" / "competition" / "kickmix"
    ver = tmp_path / "downloads" / "competition" / "verifiers"
    kick.mkdir(parents=True, exist_ok=True)
    ver.mkdir(parents=True, exist_ok=True)

    c_dir = tmp_path / "downloads" / "top10" / "01_user__kern" / "output"
    c_dir.mkdir(parents=True, exist_ok=True)
    (c_dir / "invsqrt.kmb").write_bytes(b"INV_TOP10")
    (c_dir / "dqi.kmb").write_bytes(b"DQI_TOP10")
    _make_dfth_dir(c_dir / "dfthcsos", b"NPZ_TOP10", [b"ANG_TOP10"])

    if with_sample:
        s_dir = tmp_path / "downloads" / "competition" / "sample_submission"
        s_dir.mkdir(parents=True, exist_ok=True)
        (s_dir / "invsqrt.kmb").write_bytes(b"INV_SAMPLE")
        (s_dir / "dqi.kmb").write_bytes(b"DQI_SAMPLE")
        _make_dfth_dir(s_dir / "dfthcsos", b"NPZ_SAMPLE", [b"ANG_SAMPLE"])

    m_path = tmp_path / "analysis" / "top10_manifest.json"
    m_path.parent.mkdir(parents=True, exist_ok=True)
    m_path.write_text(json.dumps({"entries": []}), encoding="utf-8")

    calls: list[tuple[str, str, str]] = []

    def fake_exec(cmd, cwd, env, timeout_s):
        script = cmd[1]
        target = Path(cmd[2])
        salt = cmd[cmd.index("--salt") + 1] if "--salt" in cmd else ""
        if "verify_submission_invsqrt.py" in script:
            calls.append(("invsqrt", str(target), salt))
            marker = target.read_bytes()
            if marker == b"INV_TOP10" and not top10_inv_pass:
                return CommandOutput(1, json.dumps({"status": "FAIL", "error": "bad top10"}), "", 0.01)
            cost = 58000.0 if marker == b"INV_OPT" else (60000.0 if marker == b"INV_TOP10" else 500000.0)
            return CommandOutput(
                0,
                json.dumps({"status": "PASS", "score": cost, "num_qubits": 36, "circuit_sha256": "inv"}),
                "",
                0.01,
            )
        if "verify_submission_dqi.py" in script:
            calls.append(("dqi", str(target), salt))
            marker = target.read_bytes()
            cost = 290e9 if marker == b"DQI_OPT" else (305e9 if marker == b"DQI_TOP10" else 900e9)
            return CommandOutput(
                0,
                json.dumps(
                    {
                        "status": "PASS",
                        "score": cost,
                        "num_qubits": 890,
                        "value_errors": 0,
                        "phase_errors": 0,
                        "circuit_sha256": "dqi",
                    }
                ),
                "",
                0.01,
            )
        calls.append(("dfthcsos", str(target), salt))
        return CommandOutput(
            0,
            json.dumps(
                {
                    "status": "PASS",
                    "score": 240e6,
                    "num_qubits": 405,
                    "lambda_eff": 46.8,
                    "submission_sha256": "dft",
                    "resources": {"angles_qubits": 128},
                    "metrics": {
                        "error_1": 0.0199995,
                        "error_2": 0.0199995,
                        "E_gap": 3.91489800008,
                        "Lambda": 282.4,
                        "lambda_eff": 46.8,
                    },
                }
            ),
            "",
            0.01,
        )

    runner = VerifierRunner(
        paths=VerifierPaths(kickmix_dir=kick, verifiers_dir=ver),
        work_dir=tmp_path,
        executor=fake_exec,
    )
    return m_path, runner, calls


def test_build_submission_fast_stage_a_skips_sample_submission_when_top10_passes(tmp_path: Path) -> None:
    m_path, runner, calls = _setup_pipeline_workspace(tmp_path, with_sample=True, top10_inv_pass=True)
    summary = build_and_verify_submission(
        work_dir=tmp_path,
        manifest_path=m_path,
        verifier_runner=runner,
        salts=("",),
        run_optimizers=False,
        stage_a_shots_x=64,
    )
    assert summary["all_salts_pass"] is True
    verified_paths = [p for _, p, _ in calls]
    assert not any("sample_submission" in p for p in verified_paths)

    # When top10 invsqrt fails Stage A, sample_submission fallback IS verified
    sub2 = tmp_path / "fallback_case"
    m_path2, runner2, calls2 = _setup_pipeline_workspace(sub2, with_sample=True, top10_inv_pass=False)
    summary2 = build_and_verify_submission(
        work_dir=sub2,
        manifest_path=m_path2,
        verifier_runner=runner2,
        salts=("",),
        run_optimizers=False,
        stage_a_shots_x=64,
    )
    assert summary2["all_salts_pass"] is True
    assert any("sample_submission/invsqrt.kmb" in p for t, p, _ in calls2 if t == "invsqrt")


def test_build_submission_logs_optimizer_errors_and_shares_budget_and_cache(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from vqcc.optimizers import OptimizerResult

    m_path, runner, calls = _setup_pipeline_workspace(tmp_path, with_sample=False)

    # Fix monotonic clock so budget math is exact: total_budget_s=1000 -> reserve=350, slack=100, opt_win=550
    monkeypatch.setattr("vqcc.build_submission.time.monotonic", lambda: 100.0)

    seen_kwargs: dict[str, dict] = {}

    def _failing_invsqrt(in_p, out_p, **kwargs):
        seen_kwargs["invsqrt"] = kwargs
        raise RuntimeError("synthetic invsqrt explosion")

    def _ok_dfthcsos(in_d, out_d, **kwargs):
        seen_kwargs["dfthcsos"] = kwargs
        return OptimizerResult(
            task="dfthcsos",
            improved=False,
            input_path=str(in_d),
            output_path=str(out_d),
            baseline_cost=kwargs["baseline_cost"],
            optimized_cost=kwargs["baseline_cost"],
        )

    def _ok_dqi(in_p, out_p, **kwargs):
        seen_kwargs["dqi"] = kwargs
        Path(out_p).write_bytes(b"DQI_OPT")
        # Pre-populate 4-tuple cache key for Stage B reuse
        from vqcc.verifier_runner import compute_sha256

        opt_sha = compute_sha256(Path(out_p))
        kwargs["full_shot_cache"][("dqi", opt_sha, "", True)] = {
            "task": "dqi",
            "status": "PASS",
            "cost": 290e9,
            "ratio": 1.0,
            "num_qubits": 890,
            "failed_shots": 0,
        }
        return OptimizerResult(
            task="dqi",
            improved=True,
            input_path=str(in_p),
            output_path=str(out_p),
            baseline_cost=kwargs["baseline_cost"],
            optimized_cost=290e9,
            metrics={"selected_variant": "test_opt"},
        )

    monkeypatch.setattr("vqcc.build_submission.optimize_invsqrt", _failing_invsqrt)
    monkeypatch.setattr("vqcc.build_submission.optimize_dfthcsos", _ok_dfthcsos)
    monkeypatch.setattr("vqcc.build_submission.optimize_dqi", _ok_dqi)

    summary = build_and_verify_submission(
        work_dir=tmp_path,
        manifest_path=m_path,
        verifier_runner=runner,
        salts=("",),
        run_optimizers=True,
        total_budget_s=1000.0,
    )
    stderr = capsys.readouterr().err
    assert "[invsqrt] optimizer error:" in stderr
    assert "synthetic invsqrt explosion" in stderr
    assert summary["all_salts_pass"] is True

    diag = summary["optimizer_diagnostics"]
    assert diag["invsqrt"]["status"] == "error"
    assert "synthetic invsqrt explosion" in diag["invsqrt"]["error"]
    assert diag["dfthcsos"]["status"] == "no_improvement"
    assert diag["dqi"]["status"] == "ok"
    assert diag["dqi"]["improved"] is True

    # Verify proportional budget caps: opt_win = 1000 - 350 - 100 = 550
    assert seen_kwargs["invsqrt"]["max_seconds"] == pytest.approx(550.0 * 0.30)
    assert seen_kwargs["dfthcsos"]["max_seconds"] == pytest.approx(550.0 * 0.40)
    assert seen_kwargs["dqi"]["max_seconds"] == pytest.approx(550.0 * 0.30)

    assert seen_kwargs["invsqrt"]["baseline_cost"] == pytest.approx(60000.0)
    assert seen_kwargs["dfthcsos"]["baseline_cost"] == pytest.approx(240e6)
    assert seen_kwargs["dqi"]["baseline_cost"] == pytest.approx(305e9)

    # Verify 4-tuple full_shot_cache sharing across Stage A -> optimizers -> Stage B
    cache = seen_kwargs["dqi"]["full_shot_cache"]
    assert any(k[0] == "invsqrt" and k[2] == "" and k[3] is True for k in cache)
    assert any(k[0] == "dqi" and k[2] == "" and k[3] is True for k in cache)
    assert any(k[0] == "dfthcsos" and k[2] == "" and k[3] is True for k in cache)
    # Stage B must NOT re-verify optimized dqi.kmb because _ok_dqi populated cache[("dqi", sha, "", True)]
    assert not any(t == "dqi" and "optimized/dqi.kmb" in p for t, p, _ in calls)


def test_build_submission_skips_optimizers_under_tight_budget_and_caps_reserve(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    m_path, runner, _ = _setup_pipeline_workspace(tmp_path, with_sample=False)

    # total_budget_s=600 -> reserve=210, slack=60 -> remaining_for_opt = 330 before Stage A.
    # Advance monotonic clock during Stage A by 250s -> opt_win = 80s -> invsqrt/dqi max_seconds = 24s < 30s -> skipped_budget!
    # dfthcsos gets 0.40 * 80 = 32s >= 30s -> runs!
    ticks = [0.0]

    def fake_monotonic() -> float:
        return ticks[0]

    orig_verify_inv = runner.verify_invsqrt

    def slow_verify_inv(*args, **kwargs):
        res = orig_verify_inv(*args, **kwargs)
        ticks[0] = 250.0
        return res

    monkeypatch.setattr("vqcc.build_submission.time.monotonic", fake_monotonic)
    monkeypatch.setattr(runner, "verify_invsqrt", slow_verify_inv)

    called_tasks: list[str] = []
    monkeypatch.setattr(
        "vqcc.build_submission.optimize_invsqrt",
        lambda *a, **kw: called_tasks.append("invsqrt"),
    )
    monkeypatch.setattr(
        "vqcc.build_submission.optimize_dqi",
        lambda *a, **kw: called_tasks.append("dqi"),
    )
    from vqcc.optimizers import OptimizerResult

    def _run_dft(in_d, out_d, **kw):
        called_tasks.append("dfthcsos")
        return OptimizerResult("dfthcsos", False, str(in_d), str(out_d))

    monkeypatch.setattr("vqcc.build_submission.optimize_dfthcsos", _run_dft)

    summary = build_and_verify_submission(
        work_dir=tmp_path,
        manifest_path=m_path,
        verifier_runner=runner,
        salts=("",),
        run_optimizers=True,
        total_budget_s=600.0,
    )
    assert called_tasks == ["dfthcsos"]
    assert summary["optimizer_diagnostics"]["invsqrt"]["status"] == "skipped_budget"
    assert summary["optimizer_diagnostics"]["dqi"]["status"] == "skipped_budget"
    assert summary["optimizer_diagnostics"]["dfthcsos"]["status"] == "no_improvement"

    # Also verify large budget (270 min = 16200s) caps reserve at 5400s and slack at 600s -> opt_win=10200s -> caps (2400, 3000, 2400)
    sub2 = tmp_path / "large_budget"
    m_path2, runner2, _ = _setup_pipeline_workspace(sub2, with_sample=False)
    ticks[0] = 0.0
    monkeypatch.setattr(runner2, "verify_invsqrt", runner2.verify_invsqrt)
    large_caps: dict[str, float] = {}

    def _cap_inv(in_p, out_p, **kw):
        large_caps["invsqrt"] = kw["max_seconds"]
        return OptimizerResult("invsqrt", False, str(in_p), str(out_p))

    def _cap_dft(in_d, out_d, **kw):
        large_caps["dfthcsos"] = kw["max_seconds"]
        return OptimizerResult("dfthcsos", False, str(in_d), str(out_d))

    def _cap_dqi(in_p, out_p, **kw):
        large_caps["dqi"] = kw["max_seconds"]
        return OptimizerResult("dqi", False, str(in_p), str(out_p))

    monkeypatch.setattr("vqcc.build_submission.optimize_invsqrt", _cap_inv)
    monkeypatch.setattr("vqcc.build_submission.optimize_dfthcsos", _cap_dft)
    monkeypatch.setattr("vqcc.build_submission.optimize_dqi", _cap_dqi)

    build_and_verify_submission(
        work_dir=sub2,
        manifest_path=m_path2,
        verifier_runner=runner2,
        salts=("",),
        run_optimizers=True,
        total_budget_s=16200.0,
    )
    assert large_caps == {"invsqrt": 2400.0, "dfthcsos": 3000.0, "dqi": 2400.0}


def test_build_submission_subsampled_stage_a_passes_none_baseline_cost(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Round 5: subsampled Stage A shots must pass baseline_cost=None, while full shots pass exact base_cost."""
    from vqcc.optimizers import OptimizerResult

    # Case 1: CI Stage A flags (shots_x=64 full-shot, dqi_shots=4096 subsampled, dfth_shots=4 subsampled)
    ws1 = tmp_path / "subsampled"
    m_path1, runner1, _ = _setup_pipeline_workspace(ws1, with_sample=False)
    monkeypatch.setattr("vqcc.build_submission.time.monotonic", lambda: 100.0)

    seen_1: dict[str, dict] = {}

    def _rec_inv1(in_p, out_p, **kw):
        seen_1["invsqrt"] = kw
        return OptimizerResult("invsqrt", False, str(in_p), str(out_p))

    def _rec_dft1(in_d, out_d, **kw):
        seen_1["dfthcsos"] = kw
        return OptimizerResult("dfthcsos", False, str(in_d), str(out_d))

    def _rec_dqi1(in_p, out_p, **kw):
        seen_1["dqi"] = kw
        # Snapshot cache BEFORE Stage B runs
        seen_1["cache_keys_during_opt"] = set(kw["full_shot_cache"].keys())
        return OptimizerResult("dqi", False, str(in_p), str(out_p))

    monkeypatch.setattr("vqcc.build_submission.optimize_invsqrt", _rec_inv1)
    monkeypatch.setattr("vqcc.build_submission.optimize_dfthcsos", _rec_dft1)
    monkeypatch.setattr("vqcc.build_submission.optimize_dqi", _rec_dqi1)

    build_and_verify_submission(
        work_dir=ws1,
        manifest_path=m_path1,
        verifier_runner=runner1,
        salts=("",),
        run_optimizers=True,
        total_budget_s=1000.0,
        stage_a_shots_x=64,
        stage_a_dqi_shots=4096,
        stage_a_dfth_shots=4,
    )

    assert seen_1["invsqrt"]["baseline_cost"] == pytest.approx(60000.0)
    assert seen_1["dfthcsos"]["baseline_cost"] is None
    assert seen_1["dqi"]["baseline_cost"] is None
    cache_keys = seen_1["cache_keys_during_opt"]
    assert any(k[0] == "invsqrt" for k in cache_keys)
    assert not any(k[0] == "dqi" for k in cache_keys)
    assert not any(k[0] == "dfthcsos" for k in cache_keys)

    # Case 2: stage_a_shots_x=128 (subsampled) while stage_a_dqi_shots=None & stage_a_dfth_shots=None (full-shot)
    ws2 = tmp_path / "full_dqi_dfth"
    m_path2, runner2, _ = _setup_pipeline_workspace(ws2, with_sample=False)
    seen_2: dict[str, dict] = {}

    monkeypatch.setattr(
        "vqcc.build_submission.optimize_invsqrt",
        lambda in_p, out_p, **kw: seen_2.__setitem__("invsqrt", kw) or OptimizerResult("invsqrt", False, str(in_p), str(out_p)),
    )
    monkeypatch.setattr(
        "vqcc.build_submission.optimize_dfthcsos",
        lambda in_d, out_d, **kw: seen_2.__setitem__("dfthcsos", kw) or OptimizerResult("dfthcsos", False, str(in_d), str(out_d)),
    )
    monkeypatch.setattr(
        "vqcc.build_submission.optimize_dqi",
        lambda in_p, out_p, **kw: seen_2.__setitem__("dqi", kw) or OptimizerResult("dqi", False, str(in_p), str(out_p)),
    )

    build_and_verify_submission(
        work_dir=ws2,
        manifest_path=m_path2,
        verifier_runner=runner2,
        salts=("",),
        run_optimizers=True,
        total_budget_s=1000.0,
        stage_a_shots_x=128,
        stage_a_dqi_shots=None,
        stage_a_dfth_shots=None,
    )

    assert seen_2["invsqrt"]["baseline_cost"] is None
    assert seen_2["dfthcsos"]["baseline_cost"] == pytest.approx(240e6)
    assert seen_2["dqi"]["baseline_cost"] == pytest.approx(305e9)


def _fake_summary(gm: float, ok: bool = True) -> dict:
    return {
        "all_salts_pass": ok,
        "worst_salt_gm_score": gm,
        "submission_zip_path": "artifacts/submission.zip",
        "submission_zip_sha256": "a" * 64,
        "salts_tested": [""],
        "per_salt": {},
        "default_salt": {},
    }


def test_monotonic_gate_rejects_regressed_archive(tmp_path, monkeypatch) -> None:
    """A verified-but-worse archive must never be published as submission.zip."""
    from vqcc import build_submission as bs

    zip_path = tmp_path / "artifacts" / "submission.zip"
    zip_path.parent.mkdir(parents=True)
    zip_path.write_bytes(b"PK-fake-archive")
    summary_path = tmp_path / "artifacts" / "verification_summary.json"

    captured = {}

    def _fake_verify(self, path, **kwargs):
        captured["path"] = path
        return _fake_summary(14.10863)  # the real regressed candidate from run 47869176675

    monkeypatch.setattr(bs.VerifierRunner, "verify_submission_zip", _fake_verify)
    monkeypatch.setattr(bs, "discover_candidate_pool", lambda *a, **k: {
        "invsqrt": [bs.CandidateItem("invsqrt", tmp_path / "i.kmb", "test", "a" * 64)],
        "dqi": [bs.CandidateItem("dqi", tmp_path / "d.kmb", "test", "b" * 64)],
        "dfthcsos": [bs.CandidateItem("dfthcsos", tmp_path / "dft", "test", "c" * 64)],
    })
    # Short-circuit everything before the final pack/verify step.
    monkeypatch.setattr(bs.VerifierRunner, "verify_invsqrt", lambda *a, **k: {"status": "PASS", "cost": 60127.7})
    monkeypatch.setattr(bs.VerifierRunner, "verify_dqi", lambda *a, **k: {"status": "PASS", "cost": 3.05e11})
    monkeypatch.setattr(bs.VerifierRunner, "verify_dfthcsos", lambda *a, **k: {"status": "PASS", "cost": 2.44e8})
    monkeypatch.setattr(bs, "stage_submission_dir", lambda *a, **k: tmp_path)
    monkeypatch.setattr(bs, "pack_submission_zip", lambda stage, out: zip_path)

    summary = bs.build_and_verify_submission(
        work_dir=tmp_path,
        out_zip=zip_path,
        summary_out=summary_path,
        run_optimizers=False,
        incumbent_worst_salt_gm=33.62502,
    )
    assert summary["all_salts_pass"] is True       # it *did* verify
    assert summary["monotonic_gate"]["passed"] is False
    assert summary["published"] is False
    assert not zip_path.exists()                    # never published
    assert (tmp_path / "artifacts" / "submission.zip.rejected").exists()


def test_monotonic_gate_publishes_improvement(tmp_path, monkeypatch) -> None:
    from vqcc import build_submission as bs

    zip_path = tmp_path / "artifacts" / "submission.zip"
    zip_path.parent.mkdir(parents=True)
    zip_path.write_bytes(b"PK-fake-archive")
    monkeypatch.setattr(
        bs.VerifierRunner, "verify_submission_zip", lambda self, path, **k: _fake_summary(33.70)
    )
    monkeypatch.setattr(bs, "discover_candidate_pool", lambda *a, **k: {
        "invsqrt": [bs.CandidateItem("invsqrt", tmp_path / "i.kmb", "test", "a" * 64)],
        "dqi": [bs.CandidateItem("dqi", tmp_path / "d.kmb", "test", "b" * 64)],
        "dfthcsos": [bs.CandidateItem("dfthcsos", tmp_path / "dft", "test", "c" * 64)],
    })
    monkeypatch.setattr(bs.VerifierRunner, "verify_invsqrt", lambda *a, **k: {"status": "PASS", "cost": 60127.7})
    monkeypatch.setattr(bs.VerifierRunner, "verify_dqi", lambda *a, **k: {"status": "PASS", "cost": 3.05e11})
    monkeypatch.setattr(bs.VerifierRunner, "verify_dfthcsos", lambda *a, **k: {"status": "PASS", "cost": 2.44e8})
    monkeypatch.setattr(bs, "stage_submission_dir", lambda *a, **k: tmp_path)
    monkeypatch.setattr(bs, "pack_submission_zip", lambda stage, out: zip_path)

    summary = bs.build_and_verify_submission(
        work_dir=tmp_path,
        out_zip=zip_path,
        summary_out=tmp_path / "artifacts" / "verification_summary.json",
        run_optimizers=False,
        incumbent_worst_salt_gm=33.62502,
        min_gm_margin=0.005,
    )
    assert summary["monotonic_gate"]["passed"] is True
    assert summary["published"] is True
    assert zip_path.exists()


# --------------------------------------------------------------------------- #
# Candidate seeding from verified Release archives
# --------------------------------------------------------------------------- #
def _make_submission_zip(path: Path, *, extra_member: str | None = None) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("invsqrt.kmb", b"INV")
        zf.writestr("dqi.kmb", b"DQI")
        zf.writestr("dfthcsos/submission.npz", b"NPZ")
        for k in range(2):
            zf.writestr(f"dfthcsos/angle_k_{k}.kmb", b"ANG")
        if extra_member:
            zf.writestr(extra_member, b"x")
    return path


def _write_summary(directory: Path, *, gm: float, all_pass: bool = True) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "verification_summary.json"
    target.write_text(
        json.dumps({"worst_salt_gm_score": gm, "all_salts_pass": all_pass}), encoding="utf-8"
    )
    return target


def test_unpack_verified_archive_extracts_only_submission_members(tmp_path: Path) -> None:
    z = _make_submission_zip(tmp_path / "submission.zip", extra_member="notes/readme.txt")
    members = bsm.unpack_verified_archive(z, tmp_path / "out")
    assert members["invsqrt"].endswith("invsqrt.kmb")
    assert members["dqi"].endswith("dqi.kmb")
    assert members["dfthcsos_npz"].endswith("submission.npz")
    assert sorted(k for k in members if k.startswith("angle:")) == [
        "angle:angle_k_0.kmb",
        "angle:angle_k_1.kmb",
    ]
    assert not (tmp_path / "out" / "notes").exists()


def test_unpack_verified_archive_rejects_path_traversal(tmp_path: Path) -> None:
    z = tmp_path / "submission.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("invsqrt.kmb", b"INV")
        zf.writestr("../../escape.kmb", b"BAD")
    with pytest.raises(bsm.BuildSubmissionError):
        bsm.unpack_verified_archive(z, tmp_path / "out")
    assert not (tmp_path.parent / "escape.kmb").exists()


def test_unpack_verified_archive_rejects_incomplete_archive(tmp_path: Path) -> None:
    z = tmp_path / "submission.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("invsqrt.kmb", b"INV")
    with pytest.raises(bsm.BuildSubmissionError):
        bsm.unpack_verified_archive(z, tmp_path / "out")


def test_seed_pool_from_releases_ranks_by_verified_score_not_recency(tmp_path: Path) -> None:
    """Seeding must prefer the best verified Release, not the newest one.

    `solve-*` research Releases are newer but score `28.27`, while
    `candidate-dec6310efcbc` scores `33.62502`.
    """
    good = _make_submission_zip(tmp_path / "src" / "good.zip")
    requested: list[str] = []
    summaries = {"newer-low": 28.27, "older-best": 33.62502, "broken": 0.0, "failing": 33.0}

    def lister():
        return [
            {"tag_name": "no-such-asset", "draft": True, "assets": [{"name": "submission.zip"}]},
            {"tag_name": "nothing", "draft": False, "assets": [{"name": "other.zip"}]},
            {"tag_name": "download-404", "draft": False, "assets": [
                {"name": "submission.zip"}, {"name": "verification_summary.json"}]},
            {"tag_name": "failing", "draft": False, "assets": [
                {"name": "submission.zip"}, {"name": "verification_summary.json"}]},
            {"tag_name": "broken", "draft": False, "assets": [
                {"name": "submission.zip"}, {"name": "verification_summary.json"}]},
            {"tag_name": "newer-low", "draft": False, "assets": [
                {"name": "submission.zip"}, {"name": "verification_summary.json"}]},
            {"tag_name": "older-best", "draft": False, "assets": [
                {"name": "submission.zip"}, {"name": "verification_summary.json"}]},
        ]

    def downloader(tag, asset, directory):
        requested.append(f"{tag}:{asset}")
        if tag == "download-404":
            raise RuntimeError("HTTP 404")
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / asset
        if asset == "verification_summary.json":
            broken = tag == "broken"
            _write_summary(
                directory,
                gm=0.0 if broken else summaries[tag],
                all_pass=(tag != "failing"),
            )
        else:
            target.write_bytes(good.read_bytes())
        return target

    seeded = bsm.seed_pool_from_releases(
        tmp_path,
        max_archives=3,
        release_lister=lister,
        release_downloader=downloader,
    )
    assert [s.tag for s in seeded] == ["older-best", "newer-low"]
    # The 404 release and the failing/broken summaries must never be unpacked.
    assert not any(r.startswith("download-404:submission") for r in requested)
    assert not any(r.startswith("failing:submission") for r in requested)
    assert not any(r.startswith("broken:submission") for r in requested)
    assert len(seeded[0].sha256) == 64
    pool = discover_candidate_pool(
        tmp_path,
        manifest_path=tmp_path / "missing.json",
        extra_dirs=[str(seeded[0].directory)],
        include_sample_submission=False,
    )
    assert pool["invsqrt"] and pool["dqi"] and pool["dfthcsos"]


def test_seed_pool_from_releases_stops_at_max_archives(tmp_path: Path) -> None:
    good = _make_submission_zip(tmp_path / "src" / "good.zip")

    def lister():
        return [
            {
                "tag_name": f"t{i}",
                "draft": False,
                "assets": [{"name": "submission.zip"}, {"name": "verification_summary.json"}],
            }
            for i in range(5)
        ]

    def downloader(tag, asset, directory):
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / asset
        if asset == "verification_summary.json":
            _write_summary(directory, gm=33.0 + int(tag[1:]))
        else:
            target.write_bytes(good.read_bytes())
        return target

    seeded = bsm.seed_pool_from_releases(
        tmp_path, max_archives=2, release_lister=lister, release_downloader=downloader
    )
    assert [s.tag for s in seeded] == ["t4", "t3"]


def test_build_seeds_pool_from_releases_when_a_task_is_missing(tmp_path, monkeypatch) -> None:
    """A rate-limited harvest must degrade to re-verifying the incumbent.

    Run 47983647596 lost the `dfthcsos` candidate to HTTP 429 on the Kaggle
    harvest and fell back to `sample_submission`, scoring GM 14.11 instead of
    33.63. With release seeding on, the missing task must be filled from the
    verified Release instead of the sample submission.
    """
    from vqcc import build_submission as bs

    good = _make_submission_zip(tmp_path / "src" / "good.zip")
    zip_path = tmp_path / "artifacts" / "submission.zip"
    zip_path.parent.mkdir(parents=True)
    zip_path.write_bytes(b"PK-fake")

    seen_extra: list[list[str]] = []

    def _fake_discover(root, *, manifest_path="m", extra_dirs=(), include_sample_submission=True):
        seen_extra.append([str(d) for d in extra_dirs])
        pool = {
            "invsqrt": [bs.CandidateItem("invsqrt", tmp_path / "i.kmb", "downloads/top10:x", "a" * 64)],
            "dqi": [bs.CandidateItem("dqi", tmp_path / "d.kmb", "downloads/top10:x", "b" * 64)],
            "dfthcsos": [],
        }
        if extra_dirs:
            pool["dfthcsos"] = [
                bs.CandidateItem("dfthcsos", tmp_path / "dft", "extra:seeded", "c" * 64)
            ]
        if include_sample_submission:
            pool["dfthcsos"].append(
                bs.CandidateItem("dfthcsos", tmp_path / "sample", "sample_submission", "d" * 64)
            )
        return pool

    monkeypatch.setattr(bs, "discover_candidate_pool", _fake_discover)
    monkeypatch.setattr(bs.VerifierRunner, "verify_submission_zip", lambda self, p, **k: _fake_summary(33.63))
    monkeypatch.setattr(bs.VerifierRunner, "verify_invsqrt", lambda *a, **k: {"status": "PASS", "cost": 60127.7})
    monkeypatch.setattr(bs.VerifierRunner, "verify_dqi", lambda *a, **k: {"status": "PASS", "cost": 3.05e11})
    monkeypatch.setattr(bs.VerifierRunner, "verify_dfthcsos", lambda *a, **k: {"status": "PASS", "cost": 2.44e8})
    monkeypatch.setattr(bs, "stage_submission_dir", lambda *a, **k: tmp_path)
    monkeypatch.setattr(bs, "pack_submission_zip", lambda stage, out: zip_path)

    def _downloader(tag, asset, directory):
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / asset
        if asset == "verification_summary.json":
            _write_summary(directory, gm=33.625)
        else:
            target.write_bytes(good.read_bytes())
        return target

    summary = bs.build_and_verify_submission(
        work_dir=tmp_path,
        out_zip=zip_path,
        summary_out=tmp_path / "artifacts" / "verification_summary.json",
        run_optimizers=False,
        seed_releases=True,
        release_lister=lambda: [
            {
                "tag_name": "candidate-x",
                "draft": False,
                "assets": [{"name": "submission.zip"}, {"name": "verification_summary.json"}],
            }
        ],
        release_downloader=_downloader,
    )
    assert any(seen_extra), "the seeded directory must be added to the pool scan"
    assert any("seeded_releases" in d for d in seen_extra[-1])
    assert summary["published"] is True


def test_build_skips_seeding_when_disabled(tmp_path, monkeypatch) -> None:
    from vqcc import build_submission as bs

    zip_path = tmp_path / "artifacts" / "submission.zip"
    zip_path.parent.mkdir(parents=True)
    zip_path.write_bytes(b"PK-fake")
    called: list[int] = []

    def _fake_discover(root, *, manifest_path="m", extra_dirs=(), include_sample_submission=True):
        called.append(len(extra_dirs))
        return {
            "invsqrt": [bs.CandidateItem("invsqrt", tmp_path / "i.kmb", "t", "a" * 64)],
            "dqi": [bs.CandidateItem("dqi", tmp_path / "d.kmb", "t", "b" * 64)],
            "dfthcsos": [bs.CandidateItem("dfthcsos", tmp_path / "dft", "t", "c" * 64)],
        }

    monkeypatch.setattr(bs, "discover_candidate_pool", _fake_discover)
    monkeypatch.setattr(bs.VerifierRunner, "verify_submission_zip", lambda self, p, **k: _fake_summary(33.63))
    monkeypatch.setattr(bs.VerifierRunner, "verify_invsqrt", lambda *a, **k: {"status": "PASS", "cost": 60127.7})
    monkeypatch.setattr(bs.VerifierRunner, "verify_dqi", lambda *a, **k: {"status": "PASS", "cost": 3.05e11})
    monkeypatch.setattr(bs.VerifierRunner, "verify_dfthcsos", lambda *a, **k: {"status": "PASS", "cost": 2.44e8})
    monkeypatch.setattr(bs, "stage_submission_dir", lambda *a, **k: tmp_path)
    monkeypatch.setattr(bs, "pack_submission_zip", lambda stage, out: zip_path)

    bs.build_and_verify_submission(
        work_dir=tmp_path,
        out_zip=zip_path,
        summary_out=tmp_path / "artifacts" / "verification_summary.json",
        run_optimizers=False,
        seed_releases=False,
        release_lister=lambda: (_ for _ in ()).throw(AssertionError("must not list releases")),
    )
    assert called and called[0] == 0
