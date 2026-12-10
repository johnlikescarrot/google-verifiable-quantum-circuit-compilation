from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from vqcc import loader_sweep
from vqcc.loader_sweep import LoaderSweepError, baseline_dfthcsos_cost, extract_submission_zip
from vqcc.optimizers import OptimizerResult


def _write_archive(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("invsqrt.kmb", b"invsqrt")
        archive.writestr("dqi.kmb", b"dqi")
        archive.writestr("dfthcsos/submission.npz", b"npz")
        archive.writestr("dfthcsos/angle_k_0.kmb", b"angle")


def _baseline_summary(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "per_salt": {
                    "": {"dfthcsos_cost": 244_258_991.93},
                    "private-1": {"dfthcsos_cost": 245_000_000.0},
                }
            }
        ),
        encoding="utf-8",
    )


def test_extract_submission_zip_rejects_zip_slip(tmp_path: Path) -> None:
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as handle:
        handle.writestr("../escape", b"bad")
    with pytest.raises(LoaderSweepError, match="unsafe zip entry"):
        extract_submission_zip(archive, tmp_path / "out")


def test_extract_submission_zip_returns_task_paths(tmp_path: Path) -> None:
    archive = tmp_path / "submission.zip"
    _write_archive(archive)
    paths = extract_submission_zip(archive, tmp_path / "out")
    assert paths["invsqrt"].read_bytes() == b"invsqrt"
    assert paths["dqi"].read_bytes() == b"dqi"
    assert (paths["dfthcsos"] / "submission.npz").read_bytes() == b"npz"


def test_baseline_dfthcsos_cost_uses_worst_salt() -> None:
    assert baseline_dfthcsos_cost(
        {"per_salt": {"": {"dfthcsos_cost": 10.0}, "private-1": {"dfthcsos_cost": 12.0}}}
    ) == 12.0
    with pytest.raises(LoaderSweepError, match="no positive"):
        baseline_dfthcsos_cost({"per_salt": {"": {"dfthcsos_cost": None}}})


@pytest.mark.parametrize(("candidate_gm", "published"), [(34.0, True), (33.0, False)])
def test_run_loader_sweep_keeps_words_fixed_and_publishes_only_improvement(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    candidate_gm: float,
    published: bool,
) -> None:
    archive = tmp_path / "submission.zip"
    baseline = tmp_path / "baseline.json"
    _write_archive(archive)
    _baseline_summary(baseline)
    calls: dict[str, object] = {}

    class FakeRunner:
        paths = SimpleNamespace(kickmix_dir=tmp_path / "kickmix", verifiers_dir=tmp_path / "verifiers")

        def verify_submission_zip(self, zip_path, **kwargs):
            calls["verify"] = kwargs
            return {
                "all_salts_pass": True,
                "worst_salt_gm_score": candidate_gm,
                "submission_zip_sha256": hashlib.sha256(Path(zip_path).read_bytes()).hexdigest(),
                "submission_zip_bytes": Path(zip_path).stat().st_size,
                "per_salt": {},
            }

    def fake_optimize(input_dir, output_dir, **kwargs):
        calls["optimizer"] = kwargs
        output_dir.mkdir(parents=True)
        (output_dir / "submission.npz").write_bytes((input_dir / "submission.npz").read_bytes())
        (output_dir / "angle_k_0.kmb").write_bytes((input_dir / "angle_k_0.kmb").read_bytes())
        return OptimizerResult(
            task="dfthcsos",
            improved=True,
            input_path=str(input_dir),
            output_path=str(output_dir),
            baseline_cost=245_000_000.0,
            optimized_cost=240_000_000.0,
            metrics={"anf": {"status": "ok"}},
        )

    monkeypatch.setattr(loader_sweep, "optimize_dfthcsos", fake_optimize)
    report = loader_sweep.run_loader_sweep(
        tmp_path,
        archive,
        baseline,
        tmp_path / "run",
        verifier_runner=FakeRunner(),
        incumbent_gm=33.625,
    )

    optimizer = calls["optimizer"]
    assert optimizer["run_gauge"] is False
    assert optimizer["run_refit"] is False
    assert optimizer["run_loader_cleanup"] is False
    assert optimizer["run_compact_refactor"] is False
    assert optimizer["run_brot_sweep"] is False
    assert optimizer["run_collapse_sweep"] is False
    assert optimizer["run_anf_compiler"] is True
    assert optimizer["run_loader_jsweep"] is True
    assert report["published"] is published
    assert report["worst_salt_gm_score"] == candidate_gm
    assert Path(report["submission_zip"]).is_file()
    summary = json.loads((tmp_path / "run/verification_summary.json").read_text())
    assert summary["loader_sweep"]["fixed_words"] is True
    assert summary["loader_sweep"]["brot_candidates"] == []
    assert summary["monotonic_gate"]["passed"] is published


def test_brot_candidates_opt_into_the_word_width_sweep(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`brot_candidates` is the only switch that trades word precision for cost.

    `analysis/LOADER_FRONTIER.md` prices `brot` 7->5 as the single measured lever
    that, combined with a `dqi` width cut, clears 35.66331. The sweep must reach
    `optimize_dfthcsos` when asked for it, and must report that the words moved
    so a coarser candidate can never be described as a fixed-word result.
    """
    archive = tmp_path / "submission.zip"
    baseline = tmp_path / "baseline.json"
    _write_archive(archive)
    _baseline_summary(baseline)
    calls: dict[str, object] = {}

    class FakeRunner:
        paths = SimpleNamespace(
            kickmix_dir=tmp_path / "kickmix", verifiers_dir=tmp_path / "verifiers"
        )

        def verify_submission_zip(self, zip_path, **kwargs):
            return {
                "all_salts_pass": True,
                "worst_salt_gm_score": 34.45,
                "submission_zip_sha256": hashlib.sha256(
                    Path(zip_path).read_bytes()
                ).hexdigest(),
                "submission_zip_bytes": Path(zip_path).stat().st_size,
                "per_salt": {},
            }

    def fake_optimize(input_dir, output_dir, **kwargs):
        calls["optimizer"] = kwargs
        output_dir.mkdir(parents=True)
        (output_dir / "submission.npz").write_bytes(
            (input_dir / "submission.npz").read_bytes()
        )
        (output_dir / "angle_k_0.kmb").write_bytes(
            (input_dir / "angle_k_0.kmb").read_bytes()
        )
        return OptimizerResult(
            task="dfthcsos",
            improved=True,
            input_path=str(input_dir),
            output_path=str(output_dir),
            baseline_cost=2.44259e8,
            optimized_cost=2.27121e8,
            metrics={"brot": {"status": "ok"}},
        )

    monkeypatch.setattr(loader_sweep, "optimize_dfthcsos", fake_optimize)
    report = loader_sweep.run_loader_sweep(
        tmp_path,
        archive,
        baseline,
        tmp_path / "run-brot",
        verifier_runner=FakeRunner(),
        incumbent_gm=33.625,
        brot_candidates=(6, 5),
    )

    optimizer = calls["optimizer"]
    assert optimizer["run_brot_sweep"] is True
    assert tuple(optimizer["brot_candidates"]) == (6, 5)
    assert report["fixed_words"] is False
    assert report["brot_candidates"] == [6, 5]
