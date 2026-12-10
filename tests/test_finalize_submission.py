"""Tests for the idempotent submission finalizer."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vqcc import finalize_submission as fin


def _summary(tmp_path: Path, *, gm: float, sha: str, ok: bool = True) -> Path:
    p = tmp_path / "verification_summary.json"
    p.write_text(
        json.dumps(
            {
                "all_salts_pass": ok,
                "worst_salt_gm_score": gm,
                "submission_zip_sha256": sha,
                "default_salt": {"gm_score": gm},
            }
        ),
        encoding="utf-8",
    )
    return p


def _zip(tmp_path: Path, name: str = "submission.zip", payload: bytes = b"archive") -> Path:
    p = tmp_path / name
    p.write_bytes(payload)
    return p


def test_sha256_file(tmp_path):
    p = _zip(tmp_path, payload=b"abc")
    assert fin.sha256_file(p) == fin.sha256_file(p)
    assert len(fin.sha256_file(p)) == 64


def test_apply_summary_accepts_matching_archive(tmp_path):
    z = _zip(tmp_path)
    sha = fin.sha256_file(z)
    cand = fin.Candidate(source="local", zip_path=z, sha256=sha)
    fin.apply_summary(cand, fin.read_summary(_summary(tmp_path, gm=34.0, sha=sha)))
    assert cand.verified
    assert cand.worst_salt_gm == pytest.approx(34.0)


def test_apply_summary_rejects_mismatched_archive(tmp_path):
    z = _zip(tmp_path)
    cand = fin.Candidate(source="local", zip_path=z, sha256=fin.sha256_file(z))
    fin.apply_summary(cand, fin.read_summary(_summary(tmp_path, gm=34.0, sha="deadbeef" * 8)))
    assert not cand.verified
    assert cand.worst_salt_gm is None
    assert "does not match" in cand.notes[0]


def test_apply_summary_without_all_salts_pass_is_not_verified(tmp_path):
    z = _zip(tmp_path)
    sha = fin.sha256_file(z)
    cand = fin.Candidate(source="local", zip_path=z, sha256=sha)
    fin.apply_summary(cand, fin.read_summary(_summary(tmp_path, gm=34.0, sha=sha, ok=False)))
    assert not cand.verified
    assert cand.worst_salt_gm == pytest.approx(34.0)


def test_parse_release_body_reads_the_published_record():
    rec = fin.parse_release_body(
        "sha256=38c9c78a3a5d worst_salt_gm=33.62501924877879 kaggle_ref=59500120"
    )
    assert rec["worst_salt_gm_score"] == pytest.approx(33.62501924877879)
    assert rec["sha256_prefix"] == "38c9c78a3a5d"
    assert "all_salts_pass" not in rec

    rec2 = fin.parse_release_body(
        "Automated build candidate 8744fbde8247 | worst_salt_gm_score=33.62502 | all_salts_pass=True"
    )
    assert rec2["worst_salt_gm_score"] == pytest.approx(33.62502)
    assert rec2["all_salts_pass"] is True


def test_parse_release_body_ignores_free_text():
    assert fin.parse_release_body("Gap analysis: current GM 33.62502 -> target 35.60678") == {}


def test_rank_prefers_verified_then_gm():
    def _z(name: str) -> Path:
        p = Path.cwd() / f".rank_{name}.zip"
        p.write_bytes(name.encode())
        return p

    low_verified = fin.Candidate(source="a", zip_path=_z("a"), sha256="a" * 64,
                                 worst_salt_gm=10.0, all_salts_pass=True)
    high_unverified = fin.Candidate(source="b", zip_path=_z("b"), sha256="b" * 64,
                                    worst_salt_gm=40.0, all_salts_pass=False)
    high_verified = fin.Candidate(source="c", zip_path=_z("c"), sha256="c" * 64,
                                  worst_salt_gm=20.0, all_salts_pass=True)
    try:
        ranked = sorted([low_verified, high_unverified, high_verified],
                        key=lambda c: c.rank_key(), reverse=True)
        assert [c.source for c in ranked] == ["c", "a", "b"]
    finally:
        for name in "abc":
            (Path.cwd() / f".rank_{name}.zip").unlink(missing_ok=True)


def test_decide_skips_when_nothing_beats_the_recorded_score():
    # 1.8e-4 apart: far inside the measured local-verifier optimism (0.0512).
    cand = fin.Candidate(source="release:t", tag="t", worst_salt_gm=33.62502, all_salts_pass=True)
    out = fin.decide([cand], state={"best_kaggle_score": 33.62520})
    assert not out["upload"]
    assert "does not clear the recorded" in out["reason"]


def test_decide_refuses_the_archive_that_actually_lost_0_051_on_kaggle():
    """The 2026-12-10 regression: local 33.62513 -> Kaggle 33.57394.

    That archive verified 1.1e-4 *better* than the incumbent yet scored 0.051
    worse, so a local GM that only equals the incumbent's Kaggle score must not
    be uploaded.
    """

    cand = fin.Candidate(source="release:apex-ee58ebd46329", tag="apex-ee58ebd46329",
                         worst_salt_gm=33.6251325343872, all_salts_pass=True)
    out = fin.decide([cand], state={"best_kaggle_score": 33.62520})
    assert not out["upload"]
    assert "does not clear the recorded" in out["reason"]


def test_decide_refuses_a_sub_rounding_band_shortfall():
    cand = fin.Candidate(source="release:t", tag="t", worst_salt_gm=33.6, all_salts_pass=True)
    out = fin.decide([cand], state={"best_kaggle_score": 33.6252})
    assert not out["upload"]
    assert "regress" in out["reason"]


def test_decide_uploads_a_real_improvement():
    cand = fin.Candidate(source="release:t", tag="t", worst_salt_gm=35.9, all_salts_pass=True)
    out = fin.decide([cand], state={"best_kaggle_score": 33.62520})
    assert out["upload"]
    assert "staging release:t" in out["reason"]


def test_decide_refuses_an_unverified_archive():
    cand = fin.Candidate(source="release:t", tag="t", worst_salt_gm=40.0, all_salts_pass=False)
    out = fin.decide([cand], state={"best_kaggle_score": 33.6})
    assert not out["upload"]
    assert "unverified" in out["reason"]


def test_decide_refuses_a_regression():
    cand = fin.Candidate(source="release:t", tag="t", worst_salt_gm=20.0, all_salts_pass=True)
    out = fin.decide([cand], state={"best_kaggle_score": 33.62520})
    assert not out["upload"]
    assert "regress" in out["reason"]


def test_decide_allow_equal_overrides_the_no_gain_guard():
    cand = fin.Candidate(source="release:t", tag="t", worst_salt_gm=33.62502, all_salts_pass=True)
    out = fin.decide([cand], state={"best_kaggle_score": 33.62520}, allow_equal=True)
    assert out["upload"]


def test_decide_uploads_when_nothing_is_recorded_yet():
    cand = fin.Candidate(source="release:t", tag="t", worst_salt_gm=33.62502, all_salts_pass=True)
    out = fin.decide([cand], state={})
    assert out["upload"]


def test_apply_state_history_promotes_a_kaggle_confirmed_archive():
    cand = fin.Candidate(source="release:t", tag="t")
    cand.sha256 = "ab" * 32
    state = {
        "history": [
            {"sha256": "cd" * 32, "status": "COMPLETE", "public_score": 33.0},
            {"sha256": "ab" * 32, "status": "COMPLETE", "public_score": 33.6252},
        ]
    }
    fin.apply_state_history(cand, state)
    assert cand.kaggle_confirmed_score == pytest.approx(33.6252)
    assert cand.verified


def test_apply_state_history_ignores_non_complete_rows():
    cand = fin.Candidate(source="release:t", tag="t")
    cand.sha256 = "ab" * 32
    fin.apply_state_history(cand, {"history": [{"sha256": "ab" * 32, "status": "ERROR"}]})
    assert cand.kaggle_confirmed_score is None
    assert not cand.verified


def test_materialise_stages_local_archive_and_summary(tmp_path):
    src_dir = tmp_path / "build"
    src_dir.mkdir()
    z = _zip(src_dir)
    sha = fin.sha256_file(z)
    side = _summary(src_dir, gm=34.5, sha=sha)
    cand = fin.Candidate(source="local", zip_path=z, summary_path=side, sha256=sha)
    out_zip = tmp_path / "out" / "submission.zip"
    out_sum = tmp_path / "out" / "verification_summary.json"
    fin.materialise(cand, out_zip, out_sum)
    assert out_zip.read_bytes() == b"archive"
    assert out_sum.is_file()
    assert json.loads(out_sum.read_text())["worst_salt_gm_score"] == pytest.approx(34.5)


def test_materialise_rejects_a_digest_mismatch(tmp_path):
    src_dir = tmp_path / "build"
    src_dir.mkdir()
    z = _zip(src_dir)
    cand = fin.Candidate(source="local", zip_path=z, sha256="00" * 32)
    with pytest.raises(fin.FinalizeError):
        fin.materialise(cand, tmp_path / "out.zip", None)


def test_main_returns_3_when_there_is_nothing_to_do(tmp_path, capsys):
    rc = fin.main(
        [
            "--artifacts",
            str(tmp_path / "empty"),
            "--no-scan-releases",
            "--state",
            str(tmp_path / "state.json"),
            "--report",
            str(tmp_path / "report.json"),
        ]
    )
    assert rc == 3
    assert json.loads((tmp_path / "report.json").read_text())["upload"] is False


def test_main_stages_the_winner(tmp_path):
    build = tmp_path / "artifacts"
    build.mkdir()
    z = _zip(build)
    sha = fin.sha256_file(z)
    _summary(build, gm=35.7, sha=sha)
    report = tmp_path / "report.json"
    rc = fin.main(
        [
            "--artifacts",
            str(build),
            "--no-scan-releases",
            "--state",
            str(tmp_path / "state.json"),
            "--out",
            str(build / "staged" / "submission.zip"),
            "--summary-out",
            str(build / "staged" / "verification_summary.json"),
            "--report",
            str(report),
        ]
    )
    assert rc == 0
    data = json.loads(report.read_text())
    assert data["upload"] is True
    assert data["staged"]["sha256"] == sha


# --------------------------------------------------------------------------- #
# Session contract: always submit the highest-scoring archive, and always
# produce the deliverable even when the guard declines to upload.
# --------------------------------------------------------------------------- #
def test_decide_force_upload_overrides_the_no_gain_guard():
    cand = fin.Candidate(source="release:t", tag="t", worst_salt_gm=33.62502, all_salts_pass=True)
    out = fin.decide([cand], state={"best_kaggle_score": 33.62520}, force_upload=True)
    assert out["upload"] is True
    assert out["forced"] is True
    assert "forced upload" in out["reason"]


def test_decide_force_upload_overrides_a_regression_guard():
    cand = fin.Candidate(source="release:t", tag="t", worst_salt_gm=20.0, all_salts_pass=True)
    out = fin.decide([cand], state={"best_kaggle_score": 33.62520}, force_upload=True)
    assert out["upload"] is True


def test_decide_force_upload_still_refuses_an_unverified_archive():
    cand = fin.Candidate(source="release:t", tag="t", worst_salt_gm=40.0, all_salts_pass=False)
    out = fin.decide([cand], state={"best_kaggle_score": 33.6}, force_upload=True)
    assert out["upload"] is False
    assert "unverified" in out["reason"]


def test_decide_force_upload_still_refuses_when_there_is_no_candidate():
    out = fin.decide([], state={"best_kaggle_score": 33.6}, force_upload=True)
    assert out["upload"] is False
    assert "no usable submission.zip" in out["reason"]


def test_main_stages_the_deliverable_even_when_the_guard_declines(tmp_path):
    """A run must leave a submission.zip on disk even when nothing is uploaded."""
    build = tmp_path / "artifacts"
    build.mkdir()
    z = _zip(build)
    sha = fin.sha256_file(z)
    _summary(build, gm=33.62502, sha=sha)
    out = build / "staged" / "submission.zip"
    report = tmp_path / "report.json"
    rc = fin.main(
        [
            "--artifacts", str(build),
            "--no-scan-releases",
            "--state", str(tmp_path / "state.json"),
            "--out", str(out),
            "--summary-out", str(build / "staged" / "verification_summary.json"),
            "--report", str(report),
        ]
    )
    assert rc == 0  # nothing recorded yet -> uploads
    assert out.is_file()
    assert json.loads(report.read_text())["upload"] is True


def test_main_stages_even_when_guard_says_nothing_to_gain(tmp_path):
    build = tmp_path / "artifacts"
    build.mkdir()
    z = _zip(build)
    sha = fin.sha256_file(z)
    _summary(build, gm=33.62502, sha=sha)
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"best_kaggle_score": 33.62520, "best_submission_sha256": sha}))
    out = build / "staged" / "submission.zip"
    report = tmp_path / "report.json"
    rc = fin.main(
        [
            "--artifacts", str(build),
            "--no-scan-releases",
            "--state", str(state),
            "--out", str(out),
            "--summary-out", str(build / "staged" / "verification_summary.json"),
            "--report", str(report),
        ]
    )
    assert rc == 3  # nothing to upload
    assert out.is_file(), "the deliverable must exist even when the upload is skipped"
    assert json.loads(report.read_text())["staged"]["sha256"] == sha


def test_main_force_upload_returns_zero_and_stages(tmp_path):
    build = tmp_path / "artifacts"
    build.mkdir()
    z = _zip(build)
    sha = fin.sha256_file(z)
    _summary(build, gm=33.62502, sha=sha)
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"best_kaggle_score": 33.62520}))
    out = build / "staged" / "submission.zip"
    report = tmp_path / "report.json"
    rc = fin.main(
        [
            "--artifacts", str(build),
            "--no-scan-releases",
            "--state", str(state),
            "--out", str(out),
            "--summary-out", str(build / "staged" / "verification_summary.json"),
            "--report", str(report),
            "--force-upload",
        ]
    )
    assert rc == 0
    assert out.is_file()
    payload = json.loads(report.read_text())
    assert payload["upload"] is True and payload["forced"] is True


def test_discover_releases_fetches_summary_asset_even_when_body_has_record(tmp_path, monkeypatch):
    """Regression: a Release whose body already carries worst_salt_gm used to
    skip the summary-asset download, so `materialise` had no summary to stage
    and arena_submit refused the upload with 'A full Stage B
    verification_summary.json is required before upload'."""
    releases = [
        {
            "tag": "candidate-ee58ebd46329",
            "created_at": "2026-12-10T03:00:00Z",
            "body": (
                "Automated build candidate ee58ebd46329 | "
                "worst_salt_gm_score=33.62513 | all_salts_pass=True"
            ),
            "assets": {
                "submission.zip": {"id": 1},
                "verification_summary.json": {"id": 2},
            },
        }
    ]
    monkeypatch.setattr(fin, "list_releases", lambda repo, limit=60: releases)
    downloaded: list[int] = []

    def fake_download(repo, asset_id, dest, *, api=None):
        downloaded.append(asset_id)
        Path(dest).write_text(
            json.dumps(
                {
                    "all_salts_pass": True,
                    "worst_salt_gm_score": 33.62513,
                    "submission_zip_sha256": "ab" * 32,
                }
            ),
            encoding="utf-8",
        )
        return Path(dest)

    monkeypatch.setattr(fin, "download_asset", fake_download)
    cands = fin.discover_releases(tmp_path)
    assert len(cands) == 1
    cand = cands[0]
    assert downloaded == [2]
    assert cand.summary_path is not None and cand.summary_path.is_file()
    assert cand.worst_salt_gm == pytest.approx(33.62513)
    assert cand.all_salts_pass is True
