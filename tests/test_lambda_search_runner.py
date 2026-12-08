"""The workflow runner must fail loudly but never abort the job."""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from vqcc.tools import lambda_search_runner as runner


def test_unpack_finds_dfthcsos_dir(tmp_path: Path) -> None:
    z = tmp_path / "submission.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("dfthcsos/submission.npz", b"x")
        zf.writestr("dfthcsos/angle_k_0.kmb", b"x")
        zf.writestr("dfthcsos/angle_k_1.kmb", b"x")
        zf.writestr("invsqrt.kmb", b"x")
    out = tmp_path / "unpacked"
    info = runner.unpack_archive(z, out)
    assert info["angles"] == 2
    assert Path(info["dfthcsos_dir"]).name == "dfthcsos"


def test_unpack_without_npz_raises(tmp_path: Path) -> None:
    z = tmp_path / "empty.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("readme.txt", "x")
    with pytest.raises(FileNotFoundError, match="submission.npz"):
        runner.unpack_archive(z, tmp_path / "out")


def test_verify_candidate_skips_without_staging(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert runner.verify_candidate()["status"] == "skipped"


def test_bundle_reports_present_when_files_exist(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    for rel in (
        "downloads/competition/verifiers/dfthcsos/verify.py",
        "downloads/competition/verifiers/dfthcsos/FeMoCo76o113e.fcidump",
        "downloads/competition/kickmix/kickmix.so",
    ):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x")
    assert runner.fetch_bundle() == {"status": "present"}


def test_main_unknown_stage_returns_2(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)
    assert runner.main(["nonsense"]) == 2


def test_main_records_traceback_and_returns_1(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)

    def _boom(*_a, **_k):
        raise RuntimeError("boom")

    monkeypatch.setattr(runner, "run_search", _boom)
    (tmp_path / "artifacts").mkdir()
    (tmp_path / "artifacts/lambda_inputs.json").write_text(json.dumps({"dfthcsos_dir": "x"}))
    assert runner.main(["search"]) == 1
    assert "RuntimeError: boom" in capsys.readouterr().out


def test_fetch_bundle_retries_then_reports(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    calls = {"n": 0}

    class FakeClient:
        def __init__(self, **_kw):
            pass

        def download_competition_essentials(self, **_kw):
            calls["n"] += 1
            raise RuntimeError("429")

    monkeypatch.setattr("vqcc.kaggle_client.KaggleClient", FakeClient)
    monkeypatch.setattr(runner.time, "sleep", lambda _s: None)
    res = runner.fetch_bundle()
    assert res["status"] == "failed"
    assert "429" in res["error"]
    assert calls["n"] == 3
