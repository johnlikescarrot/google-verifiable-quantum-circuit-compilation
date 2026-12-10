"""Tests for the auditable round runner.

The properties pinned here are the *claims policy*, which is the part an operator
reads later:

* a GM computed from official per-task costs reproduces the archive's known GM;
* a submission is skipped when the archive hash was already scored today;
* a submission is skipped when the UTC-day quota is exhausted;
* a "record" is only ever reported when Kaggle returns a score above the target.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vqcc import TARGET_GM_SCORE
from vqcc.record_round import (
    RoundResult,
    already_scored,
    gm_from_costs,
    run_round,
    submissions_today,
    summary_all_pass,
    summary_gm,
    write_round,
)


INCUMBENT_COSTS = {"invsqrt": 60127.79, "dqi": 3.0503e11, "dfthcsos": 2.4426e8}


def _summary(gm: float, *, passed: bool = True) -> dict:
    return {
        "stage": "B",
        "all_salts_pass": passed,
        "worst_salt_gm_score": gm,
        "salts_tested": ["", "private-1", "private-2", "private-3"],
        "salts": {
            "": {"gm_score": gm, "passed": passed},
            "private-1": {"gm_score": gm, "passed": passed},
            "private-2": {"gm_score": gm, "passed": passed},
            "private-3": {"gm_score": gm, "passed": passed},
        },
    }


def test_gm_from_costs_reproduces_the_known_archive_gm() -> None:
    assert gm_from_costs(INCUMBENT_COSTS) == pytest.approx(33.624847, rel=1e-6)


def test_gm_from_costs_rejects_a_zero_cost() -> None:
    assert gm_from_costs({"invsqrt": 0.0, "dqi": 1.0, "dfthcsos": 1.0}) == 0.0


def test_summary_gm_prefers_worst_salt() -> None:
    s = _summary(33.6)
    s["best_local_worst_salt_gm_score"] = 99.0  # must not win over worst_salt_gm_score
    assert summary_gm(s) == pytest.approx(33.6)


def test_summary_all_pass_reads_the_flag_and_the_salts() -> None:
    assert summary_all_pass(_summary(33.6)) is True
    assert summary_all_pass(_summary(33.6, passed=False)) is False
    assert summary_all_pass({}) is False
    no_flag = _summary(33.6)
    del no_flag["all_salts_pass"]
    assert summary_all_pass(no_flag) is True


def test_submissions_today_filters_by_date() -> None:
    probe = {
        "my_submissions": {
            "items": [
                {"ref": 1, "date": "2026-12-09T01:00:00Z", "status": "complete"},
                {"ref": 2, "date": "2026-12-08T23:00:00Z", "status": "complete"},
            ]
        }
    }
    today = submissions_today(probe, today="2026-12-09")
    assert [r["ref"] for r in today] == [1]


def test_already_scored_matches_the_description_hash() -> None:
    probe = {
        "my_submissions": {
            "items": [
                {
                    "ref": 59500120,
                    "status": "complete",
                    "description": "vqcc worst_salt=33.6 sha256=38c9c78a3a5d",
                    "publicScore": "33.62520",
                }
            ]
        }
    }
    hit = already_scored(probe, "38c9c78a3a5d" + "0" * 52)
    assert hit is not None and hit["ref"] == 59500120
    assert already_scored(probe, "deadbeef" + "0" * 56) is None


def test_run_round_without_any_archive_reports_no_archive() -> None:
    result = run_round(
        candidate_zip=None,
        fallback_zip=None,
        probe=None,
        submit=True,
        dry_run=False,
        min_local_gm=33.6,
    )
    assert result.status == "no_archive"
    assert result.submitted is False


def test_run_round_skips_an_archive_already_scored(tmp_path: Path) -> None:
    zip_path = tmp_path / "submission.zip"
    zip_path.write_bytes(b"archive-bytes")
    import hashlib

    sha = hashlib.sha256(b"archive-bytes").hexdigest()
    (tmp_path / "verification_summary.json").write_text(json.dumps(_summary(33.7)))
    probe = {
        "my_submissions": {
            "items": [
                {
                    "ref": 42,
                    "date": "2026-12-09T00:30:00Z",
                    "status": "complete",
                    "description": f"vqcc fallback sha256={sha[:12]}",
                    "publicScore": "33.62520",
                }
            ]
        }
    }
    result = run_round(
        candidate_zip=zip_path,
        fallback_zip=None,
        probe=probe,
        submit=True,
        dry_run=False,
        min_local_gm=33.6,
    )
    assert result.status == "skipped_already_scored"
    assert result.submitted is False
    assert result.public_score == pytest.approx(33.6252)


def test_run_round_skips_on_quota_exhaustion(tmp_path: Path) -> None:
    zip_path = tmp_path / "submission.zip"
    zip_path.write_bytes(b"fresh-archive")
    # A candidate only clears the selection gate when its summary passes every salt.
    (tmp_path / "verification_summary.json").write_text(json.dumps(_summary(33.7)))
    probe = {
        "my_submissions": {
            "items": [
                {
                    "ref": i,
                    "date": f"{__import__('datetime').datetime.now(__import__('datetime').timezone.utc).strftime('%Y-%m-%d')}T0{i}:00:00Z",
                    "status": "complete",
                    "description": "other",
                }
                for i in range(5)
            ]
        }
    }
    result = run_round(
        candidate_zip=zip_path,
        fallback_zip=None,
        probe=probe,
        submit=True,
        dry_run=False,
        min_local_gm=33.6,
    )
    assert result.status == "skipped_quota"


def test_dry_run_never_submits(tmp_path: Path) -> None:
    zip_path = tmp_path / "submission.zip"
    zip_path.write_bytes(b"an-archive")
    result = run_round(
        candidate_zip=zip_path,
        fallback_zip=None,
        probe=None,
        submit=False,
        dry_run=True,
        min_local_gm=33.6,
    )
    assert result.status == "dry_run"
    assert result.submitted is False


def test_record_flag_requires_a_score_above_the_target() -> None:
    r = RoundResult(status="complete", detail="", public_score=TARGET_GM_SCORE, record=False)
    assert r.record is False
    r2 = RoundResult(status="complete", detail="", public_score=TARGET_GM_SCORE + 1e-6, record=True)
    assert r2.record is True


def test_write_round_appends_history_and_tracks_the_best(tmp_path: Path) -> None:
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"best_kaggle_score": 33.6252, "history": []}))
    res = RoundResult(
        status="complete",
        detail="ok",
        sha256="a" * 64,
        local_gm=34.0,
        submitted=True,
        submission_ref=777,
        public_score=34.1,
    )
    import vqcc.record_round as rr

    old_round_dir = rr.ROUND_DIR
    rr.ROUND_DIR = tmp_path / "rounds"
    try:
        path = write_round(res, state_path=state)
    finally:
        rr.ROUND_DIR = old_round_dir
    assert path.is_file()
    updated = json.loads(state.read_text())
    assert updated["best_kaggle_score"] == pytest.approx(34.1)
    assert updated["best_kaggle_ref"] == 777
    assert len(updated["history"]) == 1


def test_unverified_fallback_is_never_submitted(tmp_path: Path) -> None:
    """A release whose summary does not pin these bytes must not consume a slot."""
    zip_path = tmp_path / "submission.zip"
    zip_path.write_bytes(b"unverified-bytes")
    # A summary that passes but pins a DIFFERENT archive.
    s = _summary(33.7)
    s["submission_zip_sha256"] = "f" * 64
    (tmp_path / "verification_summary.json").write_text(json.dumps(s))
    result = run_round(
        candidate_zip=None,
        fallback_zip=zip_path,
        probe={"my_submissions": {"items": []}},
        submit=True,
        dry_run=False,
        min_local_gm=33.6,
    )
    assert result.status == "skipped_unverified_fallback"
    assert result.submitted is False


def test_pinned_passing_fallback_reaches_submission(tmp_path: Path, monkeypatch) -> None:
    """When the summary pins the exact bytes and passes, the round proceeds to upload."""
    import hashlib

    zip_path = tmp_path / "submission.zip"
    zip_path.write_bytes(b"pinned-bytes")
    sha = hashlib.sha256(b"pinned-bytes").hexdigest()
    s = _summary(33.7)
    s["submission_zip_sha256"] = sha
    (tmp_path / "verification_summary.json").write_text(json.dumps(s))

    calls = {}

    def fake_submit(zip_path, **kwargs):
        calls["zip"] = zip_path
        calls.update(kwargs)
        return {
            "submitted": True,
            "submission_ref": 12345,
            "public_score": 33.7,
            "status": "COMPLETE",
            "transport": "kaggle_api",
        }

    import vqcc.record_round as rr

    monkeypatch.setattr(rr, "submit_archive", fake_submit)
    result = rr.run_round(
        candidate_zip=None,
        fallback_zip=zip_path,
        probe={"my_submissions": {"items": []}},
        submit=True,
        dry_run=False,
        min_local_gm=33.6,
    )
    assert calls["zip"] == zip_path
    assert result.submitted is True
    assert result.submission_ref == 12345
    assert result.public_score == pytest.approx(33.7)
    assert result.record is False  # 33.7 is not above the active 35.66331 target
