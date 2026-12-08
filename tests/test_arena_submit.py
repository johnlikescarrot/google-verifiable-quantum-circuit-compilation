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
        json.dumps(
            {
                "stage": "B",
                "all_salts_pass": True,
                "salts_tested": ["", "private-1", "private-2", "private-3"],
                "submission_zip_sha256": arena_submit.compute_file_sha256(zip_path),
                "worst_salt_gm_score": 33.62502,
                "default_salt": {"gm_score": 33.62502},
            }
        ),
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


def test_upload_rejects_incomplete_salt_suite(tmp_path: Path):
    zip_path, summary, state, client = _setup(tmp_path)
    data = json.loads(summary.read_text(encoding="utf-8"))
    data["salts_tested"] = ["", "private-1"]
    summary.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(arena_submit.ArenaSubmitError, match="all four required Stage B salts"):
        arena_submit.submit_archive(
            zip_path=zip_path, summary_path=summary, state_path=state, client=client
        )
    assert client.submitted is False


def test_upload_rejects_summary_for_different_archive(tmp_path: Path):
    zip_path, summary, state, client = _setup(tmp_path)
    data = json.loads(summary.read_text(encoding="utf-8"))
    data["submission_zip_sha256"] = "0" * 64
    summary.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(arena_submit.ArenaSubmitError, match="SHA-256 does not match"):
        arena_submit.submit_archive(
            zip_path=zip_path, summary_path=summary, state_path=state, client=client
        )
    assert client.submitted is False


def test_upload_requires_verification_summary(tmp_path: Path):
    zip_path, _summary, state, client = _setup(tmp_path)
    with pytest.raises(arena_submit.ArenaSubmitError, match="Stage B verification_summary"):
        arena_submit.submit_archive(
            zip_path=zip_path, summary_path=None, state_path=state, client=client
        )
    assert client.submitted is False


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


def test_lower_candidate_does_not_replace_best_sha(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    zip_path, summary, state, client = _setup(tmp_path)
    original = "a" * 64
    state.write_text(json.dumps({"best_local_worst_salt_gm_score": 35.0,
                                 "best_submission_sha256": original, "history": []}))
    monkeypatch.setattr(arena_submit, "summarize_live_submissions", lambda *a: (None, None, 0))
    monkeypatch.setattr(arena_submit, "poll_submission_until_terminal", lambda *a, **k: _record(1234, 30.0))
    arena_submit.submit_archive(zip_path=zip_path, summary_path=summary, state_path=state, client=client)
    saved = json.loads(state.read_text())
    assert saved["best_submission_sha256"] == original
    assert saved["best_local_worst_salt_gm_score"] == 35.0


# --------------------------------------------------------------------------- #
# Kaggle rate-limit resilience (HTTP 429)
# --------------------------------------------------------------------------- #
class _Http429(Exception):
    """Stand-in for requests.HTTPError carrying a 429 response."""

    def __init__(self, status: int = 429, retry_after: str | None = None) -> None:
        super().__init__(f"{status} Client Error: Too Many Requests")
        self.response = _Resp(status, retry_after)


class _Resp:
    def __init__(self, status: int, retry_after: str | None = None) -> None:
        self.status_code = status
        self.headers = {"Retry-After": retry_after} if retry_after else {}


def test_rate_limit_backoff_retries_429_then_succeeds():
    sleeps: list[float] = []
    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise _Http429()
        return "ok"

    out = arena_submit.with_rate_limit_backoff(
        flaky, attempts=5, base_delay_s=1.0, sleep_fn=sleeps.append
    )
    assert out == "ok"
    assert calls["n"] == 3
    # exponential growth, both delays bounded
    assert sleeps == [1.0, 2.0]


def test_rate_limit_backoff_honours_retry_after():
    sleeps: list[float] = []

    def flaky():
        raise _Http429(retry_after="120")

    import pytest

    with pytest.raises(_Http429):
        arena_submit.with_rate_limit_backoff(
            flaky, attempts=2, base_delay_s=1.0, max_delay_s=240.0, sleep_fn=sleeps.append
        )
    assert sleeps == [120.0]


def test_rate_limit_backoff_does_not_retry_non_rate_limit_errors():
    calls = {"n": 0}

    def boom():
        calls["n"] += 1
        raise ValueError("invalid zip file")

    import pytest

    with pytest.raises(ValueError):
        arena_submit.with_rate_limit_backoff(boom, attempts=5, sleep_fn=lambda _s: None)
    assert calls["n"] == 1


def test_rate_limit_backoff_caps_delay_and_gives_up():
    sleeps: list[float] = []
    calls = {"n": 0}

    def always_429():
        calls["n"] += 1
        raise _Http429()

    import pytest

    with pytest.raises(_Http429):
        arena_submit.with_rate_limit_backoff(
            always_429,
            attempts=4,
            base_delay_s=10.0,
            max_delay_s=25.0,
            sleep_fn=sleeps.append,
        )
    assert calls["n"] == 4
    assert all(d <= 25.0 for d in sleeps)
    assert sleeps == [10.0, 20.0, 25.0]


def test_is_rate_limit_error_recognises_status_and_message():
    assert arena_submit._is_rate_limit_error(_Http429(429))
    assert arena_submit._is_rate_limit_error(_Http429(503))
    assert arena_submit._is_rate_limit_error(Exception("Too Many Requests"))
    # a bare "rate limit" mention is NOT enough: validation errors must not retry
    assert not arena_submit._is_rate_limit_error(Exception("not a rate limit issue"))
    assert arena_submit._is_rate_limit_error(Exception("HTTP 502 from upstream"))
    assert not arena_submit._is_rate_limit_error(Exception("invalid zip file"))
def test_main_treats_a_spent_quota_as_configurable_exit(tmp_path, monkeypatch) -> None:
    """A spent daily quota must be reportable as success, not as a red run.

    Every `reuse`-mode dispatch on 2026-12-08 ended with 'Process completed with exit
    code 1' while the archive was perfectly valid: Kaggle's 5-per-day limit was already
    reached. The reason was invisible because Actions logs/artifacts were unreachable,
    so the CLI now flags the case explicitly and lets callers choose the exit status.
    """
    from vqcc import arena_submit

    result = {"status": "skipped_quota", "error": "5/5 submissions already used today (UTC)", "submitted": False}
    monkeypatch.setenv("KAGGLE_API_TOKEN", "x")
    monkeypatch.setattr(arena_submit, "submit_archive", lambda **kw: dict(result))

    zip_path = tmp_path / "s.zip"
    zip_path.write_bytes(b"x")
    state = tmp_path / "state.json"
    out = tmp_path / "out.json"
    base = ["--zip", str(zip_path), "--state", str(state), "--out", str(out)]

    assert arena_submit.main(base) == 1
    assert arena_submit.main(base + ["--quota-skip-exit-code", "0"]) == 0
    assert out.is_file() and '"skipped_quota"' in out.read_text()


def test_reconcile_pending_refs_fills_a_rate_limited_score():
    """A poll_failed upload must be scored by a later run, not forgotten."""
    state = {
        "best_kaggle_score": 33.6252,
        "best_kaggle_ref": 59502377,
        "history": [
            {"ref": 59526230, "sha256": "d" * 64, "description": "vqcc", "status": "poll_failed",
             "public_score": None, "local_worst_salt_gm_score": 33.625},
            {"ref": 59502377, "sha256": "e" * 64, "description": "vqcc", "status": "COMPLETE",
             "public_score": 33.6252},
        ],
    }
    records = [
        _record(59502377, 33.6252),
        KaggleSubmissionRecord(
            ref=59526230, status="COMPLETE", public_score=34.5, private_score=None,
            date_utc=datetime(2026, 12, 8, 4, 39, tzinfo=timezone.utc),
            description="vqcc worst_salt=33.62501924877879 sha256=dec6310efcbc",
            error_description=None,
        ),
    ]
    resolved = arena_submit.reconcile_pending_refs(
        state=state, records=records, now=datetime(2026, 12, 8, 5, 0, tzinfo=timezone.utc)
    )
    assert [entry["ref"] for entry in resolved] == [59526230]
    assert resolved[0]["public_score"] == 34.5
    assert resolved[0]["status"] == "COMPLETE"
    assert resolved[0]["resolved_at_utc"] == "2026-12-08T05:00:00Z"
    assert state["best_kaggle_score"] == 34.5
    assert state["best_kaggle_ref"] == 59526230


def test_reconcile_pending_refs_ignores_pending_and_already_scored_entries():
    state = {
        "history": [
            {"ref": 1, "status": "pending", "public_score": None},
            {"ref": 2, "status": "COMPLETE", "public_score": 33.0},
        ]
    }
    records = [_record(1, None, status="pending"), _record(2, 33.0)]
    assert arena_submit.reconcile_pending_refs(
        state=state, records=records, now=datetime(2026, 12, 8, tzinfo=timezone.utc)
    ) == []
    assert state["history"][0]["public_score"] is None


def test_reconcile_pending_refs_tolerates_a_missing_history():
    assert arena_submit.reconcile_pending_refs(
        state={}, records=[_record(1, 33.0)], now=datetime(2026, 12, 8, tzinfo=timezone.utc)
    ) == []


def test_cli_reports_a_missing_token_as_an_error_annotation(tmp_path: Path, monkeypatch, capsys):
    """A dry run must not need Kaggle, and a hard failure must be one annotation."""
    monkeypatch.delenv("KAGGLE_API_TOKEN", raising=False)
    payload = tmp_path / "submission.zip"
    payload.write_bytes(b"PK\x03\x04dummy")
    summary = tmp_path / "summary.json"
    summary.write_text(json.dumps({"all_salts_pass": True, "worst_salt_gm_score": 33.6}))
    code = arena_submit.main([
        "--zip", str(payload),
        "--summary", str(summary),
        "--state", str(tmp_path / "state.json"),
        "--dry-run",
    ])
    assert code == 2
    err = capsys.readouterr().err
    assert err.startswith("::error::")
    assert "KAGGLE_API_TOKEN" in err
    assert "Traceback" not in err
def test_main_treats_a_spent_quota_as_configurable_exit(tmp_path, monkeypatch) -> None:
    """A spent daily quota must be reportable as success, not as a red run.

    Every `reuse`-mode dispatch on 2026-12-08 ended with 'Process completed with exit
    code 1' while the archive was perfectly valid: Kaggle's 5-per-day limit was already
    reached. The reason was invisible because Actions logs/artifacts were unreachable,
    so the CLI now flags the case explicitly and lets callers choose the exit status.
    """
    from vqcc import arena_submit

    result = {"status": "skipped_quota", "error": "5/5 submissions already used today (UTC)", "submitted": False}
    monkeypatch.setenv("KAGGLE_API_TOKEN", "x")
    monkeypatch.setattr(arena_submit, "submit_archive", lambda **kw: dict(result))

    zip_path = tmp_path / "s.zip"
    zip_path.write_bytes(b"x")
    state = tmp_path / "state.json"
    out = tmp_path / "out.json"
    base = ["--zip", str(zip_path), "--state", str(state), "--out", str(out)]

    assert arena_submit.main(base) == 1
    assert arena_submit.main(base + ["--quota-skip-exit-code", "0"]) == 0
    assert out.is_file() and '"skipped_quota"' in out.read_text()
def test_duplicate_archive_is_refused_without_spending_a_slot(tmp_path: Path):
    """2026-12-08 spent 5/5 daily slots on three uploads of one archive.

    Refs 59526230, 59526421 and 59526548 carried the same 33.625 SHA. A repeat
    upload cannot change the score, so it must be refused before the quota check.
    """
    zip_path = tmp_path / "submission.zip"
    zip_path.write_bytes(b"PK\x03\x04fake")
    sha12 = arena_submit.compute_file_sha256(zip_path)[:12]
    summary = tmp_path / "verification_summary.json"
    summary.write_text(
        json.dumps(
            {
                "stage": "B",
                "all_salts_pass": True,
                "salts_tested": ["", "private-1", "private-2", "private-3"],
                "submission_zip_sha256": arena_submit.compute_file_sha256(zip_path),
                "worst_salt_gm_score": 33.62502,
                "default_salt": {"gm_score": 33.62502},
            }
        ),
        encoding="utf-8",
    )
    state = tmp_path / "best_submission.json"
    state.write_text(json.dumps({"competition": "c", "history": []}), encoding="utf-8")

    prior = KaggleSubmissionRecord(
        ref=59526230,
        status="complete",
        public_score=33.6252,
        private_score=None,
        date_utc=datetime.now(timezone.utc),
        description=f"vqcc worst_salt=33.625 sha256={sha12}",
        error_description=None,
        file_name="submission.zip",
    )
    client = FakeClient(records=[prior])
    result = arena_submit.submit_archive(
        zip_path=zip_path,
        summary_path=summary,
        state_path=state,
        client=client,
        poll_timeout_s=0.5,
        poll_interval_s=0.1,
    )
    assert result["status"] == "skipped_duplicate"
    assert result["submitted"] is False
    assert result["already_submitted_refs"] == [59526230]
    assert client.submitted is False

    # The explicit override still uploads (e.g. to re-confirm a score).
    forced = arena_submit.submit_archive(
        zip_path=zip_path,
        summary_path=summary,
        state_path=state,
        client=FakeClient(records=[prior]),
        allow_duplicate=True,
        poll_timeout_s=0.5,
        poll_interval_s=0.1,
    )
    assert forced["submitted"] is True
