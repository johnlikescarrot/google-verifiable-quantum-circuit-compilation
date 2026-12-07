"""Tests for `vqcc.arena_submit` (always-submit Kaggle path)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pytest

from vqcc import arena_submit
from vqcc.submission_guard import KaggleSubmissionRecord, SubmitReceipt


@dataclass
class FakeClient:
    records: list[KaggleSubmissionRecord]
    submitted: bool = False
    fail: bool = False

    def list_submissions(self, competition: str):  # noqa: D401 - protocol stub
        return list(self.records)

    def submit_file(self, file_path: Path, message: str, competition: str):
        if self.fail:
            raise RuntimeError("boom")
        self.submitted = True
        return SubmitReceipt(ref=1234, transport="fake")


def _record(ref: int, score: float | None = None, status: str = "complete") -> KaggleSubmissionRecord:
    return KaggleSubmissionRecord(
        ref=ref,
        status=status,
        public_score=score,
        private_score=None,
        date_utc=datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc),
        description="",
        error_description=None,
        file_name="submission.zip",
    )


def _setup(tmp_path: Path, *records: KaggleSubmissionRecord, today: int = 0):
    zip_path = tmp_path / "submission.zip"
    zip_path.write_bytes(b"PK\x03\x04fake")
    summary = tmp_path / "verification_summary.json"
    summary.write_text(
        json.dumps({"worst_salt_gm_score": 33.62502, "default_salt": {"gm_score": 33.62502}}),
        encoding="utf-8",
    )
    state = tmp_path / "best_submission.json"
    state.write_text(json.dumps({"competition": "c", "history": []}), encoding="utf-8")
    client = FakeClient(records=list(records))
    return zip_path, summary, state, client


def test_dry_run_does_not_submit(tmp_path: Path):
    zip_path, summary, state, client = _setup(tmp_path)
    out = arena_submit.submit_archive(
        zip_path=zip_path, summary_path=summary, state_path=state, dry_run=True, client=client
    )
    assert out["submitted"] is False
    assert out["status"] == "dry_run"
    assert client.submitted is False
    assert out["sha256"] == arena_submit.compute_file_sha256(zip_path)


def test_quota_guard_blocks_when_full(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    zip_path, summary, state, client = _setup(tmp_path)
    monkeypatch.setattr(
        arena_submit, "summarize_live_submissions", lambda records, now: (33.0, 1, 5)
    )
    out = arena_submit.submit_archive(
        zip_path=zip_path, summary_path=summary, state_path=state, client=client
    )
    assert out["status"] == "skipped_quota"
    assert client.submitted is False


def test_successful_submit_records_state(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    zip_path, summary, state, client = _setup(tmp_path, _record(1, 33.0))
    monkeypatch.setattr(
        arena_submit, "summarize_live_submissions", lambda records, now: (33.0, 1, 1)
    )
    terminal = _record(1234, 35.5)
    monkeypatch.setattr(
        arena_submit, "poll_submission_until_terminal", lambda *a, **k: terminal
    )
    out = arena_submit.submit_archive(
        zip_path=zip_path, summary_path=summary, state_path=state, client=client
    )
    assert out["submitted"] is True
    assert out["submission_ref"] == 1234
    assert out["public_score"] == 35.5
    assert client.submitted is True
    saved = json.loads(state.read_text(encoding="utf-8"))
    assert saved["best_kaggle_score"] == 35.5
    assert saved["best_kaggle_ref"] == 1234
    assert saved["history"][-1]["ref"] == 1234


def test_submit_failure_is_reported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    zip_path, summary, state, client = _setup(tmp_path)
    client.fail = True
    monkeypatch.setattr(
        arena_submit, "summarize_live_submissions", lambda records, now: (None, None, 0)
    )
    out = arena_submit.submit_archive(
        zip_path=zip_path, summary_path=summary, state_path=state, client=client
    )
    assert out["submitted"] is False
    assert out["status"] == "submit_failed"
    assert "boom" in (out["error"] or "")


def test_poll_failure_is_reported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    zip_path, summary, state, client = _setup(tmp_path)
    monkeypatch.setattr(
        arena_submit, "summarize_live_submissions", lambda records, now: (None, None, 0)
    )

    def _raise(*_a, **_k):
        raise RuntimeError("timeout")

    monkeypatch.setattr(arena_submit, "poll_submission_until_terminal", _raise)
    out = arena_submit.submit_archive(
        zip_path=zip_path, summary_path=summary, state_path=state, client=client
    )
    assert out["submitted"] is True
    assert out["status"] == "poll_failed"


def test_missing_archive_raises(tmp_path: Path):
    with pytest.raises(arena_submit.ArenaSubmitError):
        arena_submit.submit_archive(
            zip_path=tmp_path / "nope.zip",
            summary_path=None,
            state_path=tmp_path / "s.json",
            client=FakeClient(records=[]),
        )


def test_already_submitted_archive_is_not_reuploaded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Idempotence: re-uploading the identical archive must not burn quota."""
    zip_path, summary, state, client = _setup(tmp_path)
    sha12 = arena_submit.compute_file_sha256(zip_path)[:12]

    dup = KaggleSubmissionRecord(
        ref=59482755,
        status="complete",
        public_score=33.6252,
        private_score=None,
        date_utc=datetime(2026, 12, 7, 7, 58, tzinfo=timezone.utc),
        description=f"vqcc worst_salt=33.62502 default=33.62502 sha256={sha12}",
        error_description=None,
        file_name="submission.zip",
    )
    client = FakeClient(records=[dup])
    monkeypatch.setattr(
        arena_submit, "summarize_live_submissions", lambda records, now: (33.6252, 59482755, 0)
    )
    out = arena_submit.submit_archive(
        zip_path=zip_path, summary_path=summary, state_path=state, client=client
    )
    assert out["submitted"] is False
    assert out["status"] == "already_submitted"
    assert out["submission_ref"] == 59482755
    assert client.submitted is False
