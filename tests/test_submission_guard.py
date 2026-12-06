"""Unit tests for vqcc.submission_guard."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from vqcc.submission_guard import (
    DEFAULT_POLL_INTERVAL_S,
    KaggleSubmissionClient,
    KaggleSubmissionRecord,
    MAX_DAILY_SUBMISSIONS,
    MIN_SUBMISSION_DELTA,
    MissingTokenError,
    SubmissionFailedError,
    SubmissionGuardError,
    SubmissionMissingFromHistoryError,
    SubmissionTimeoutError,
    SubmitReceipt,
    TARGET_GM_SCORE,
    VerificationSummary,
    default_state,
    evaluate_submission_guard,
    parse_optional_float,
    run_submission_guard,
)


def _write_dummy_zip(path: Path, content: bytes = b"PK\x03\x04dummy-submission") -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return hashlib.sha256(content).hexdigest()


def _write_summary(
    path: Path,
    *,
    sha256: str,
    zip_bytes: int | None = None,
    worst_salt: float = 35.5,
    default_gm: float = 35.6,
    all_salts_pass: bool = True,
    per_salt: dict | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at_utc": "2026-12-06T14:00:00Z",
        "submission_zip_path": "artifacts/submission.zip",
        "submission_zip_sha256": sha256,
        "submission_zip_bytes": zip_bytes,
        "salts_tested": ["", "private-1", "private-2", "private-3"],
        "all_salts_pass": all_salts_pass,
        "default_salt": {"gm_score": default_gm},
        "per_salt": per_salt
        or {
            "": {"gm_score": default_gm, "all_pass": all_salts_pass},
            "private-1": {"gm_score": worst_salt, "all_pass": all_salts_pass},
        },
        "worst_salt_gm_score": worst_salt,
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


class FakeSubmissionClient:
    """In-memory mock of Kaggle submission history and upload/poll lifecycle."""

    def __init__(self, polls: list[list[KaggleSubmissionRecord]]) -> None:
        self.polls = list(polls)
        self.list_calls = 0
        self.submitted: list[tuple[Path, str, str]] = []
        self.submit_receipt = SubmitReceipt(ref=None, transport="mock")

    def list_submissions(self, competition: str) -> list[KaggleSubmissionRecord]:
        idx = min(self.list_calls, len(self.polls) - 1)
        self.list_calls += 1
        return list(self.polls[idx])

    def submit_file(
        self, file_path: Path, message: str, competition: str
    ) -> SubmitReceipt:
        self.submitted.append((file_path, message, competition))
        return self.submit_receipt


def test_client_requires_kaggle_api_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("KAGGLE_API_TOKEN", raising=False)
    with pytest.raises(MissingTokenError):
        KaggleSubmissionClient()


def test_client_rest_bearer_fallback_without_username(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("KAGGLE_USERNAME", raising=False)
    zip_path = tmp_path / "submission.zip"
    _write_dummy_zip(zip_path)

    client = KaggleSubmissionClient(token="KGAT_fake_unit_test_token_123456")

    # Simulate KaggleApi failing because KAGGLE_USERNAME is missing, and kagglesdk absent.
    monkeypatch.setattr(
        client,
        "_build_kaggle_api",
        MagicMock(side_effect=ValueError("Missing KAGGLE_USERNAME")),
    )
    monkeypatch.setattr(
        client,
        "_build_kagglesdk_client",
        MagicMock(side_effect=ImportError("kagglesdk missing")),
    )

    mock_requests = MagicMock()
    list_resp = MagicMock(status_code=200)
    list_resp.json.return_value = [
        {
            "ref": 58437783,
            "status": "complete",
            "publicScore": "28.09535",
            "date": "2026-12-05T10:00:00Z",
            "description": "baseline",
        }
    ]
    start_resp = MagicMock(status_code=200)
    start_resp.json.return_value = {
        "createUrl": "https://upload.example/resumable",
        "token": "blob-tok-1",
    }
    put_resp = MagicMock(status_code=200)
    submit_resp = MagicMock(status_code=200, content=b'{"ref": 58440001}')
    submit_resp.json.return_value = {"ref": 58440001, "message": "ok"}

    mock_requests.get.return_value = list_resp
    mock_requests.post.side_effect = [start_resp, submit_resp]
    mock_requests.put.return_value = put_resp
    monkeypatch.setitem(sys.modules, "requests", mock_requests)

    records = client.list_submissions("google-verifiable-quantum-circuit-compilation")
    assert len(records) == 1
    assert records[0].ref == 58437783
    assert records[0].status == "COMPLETE"
    assert records[0].public_score == pytest.approx(28.09535)

    receipt = client.submit_file(
        zip_path, "test submit", "google-verifiable-quantum-circuit-compilation"
    )
    assert receipt.transport == "rest_bearer_resumable"
    assert receipt.ref == 58440001
    assert (
        mock_requests.get.call_args.kwargs["headers"]["Authorization"]
        == "Bearer KGAT_fake_unit_test_token_123456"
    )


def test_verification_summary_validates_sha_and_per_salt(tmp_path: Path) -> None:
    zip_path = tmp_path / "submission.zip"
    sha = _write_dummy_zip(zip_path, b"archive-bytes-v1")
    summary_path = tmp_path / "verification_summary.json"

    _write_summary(
        summary_path,
        sha256=sha,
        zip_bytes=zip_path.stat().st_size,
        all_salts_pass=True,
        per_salt={
            "": {"gm_score": 35.4, "all_pass": True},
            "private-1": {"gm_score": 35.1, "all_pass": False},
        },
    )
    summary = VerificationSummary.from_file(summary_path, zip_path)
    assert summary.all_salts_pass is False

    _write_summary(summary_path, sha256="0" * 64)
    with pytest.raises(SubmissionGuardError, match="SHA-256 does not match"):
        VerificationSummary.from_file(summary_path, zip_path)


def test_guard_rejects_failed_duplicate_and_non_monotonic(tmp_path: Path) -> None:
    now = datetime(2026, 12, 6, 15, 0, tzinfo=timezone.utc)
    state = default_state()
    state["best_local_worst_salt_gm_score"] = 34.0
    state["best_submission_sha256"] = "abc123"

    # 1. Failed salts
    bad_summary = VerificationSummary(
        all_salts_pass=False,
        worst_salt_gm_score=36.0,
        default_salt_gm_score=36.1,
        submission_zip_sha256="def456",
    )
    dec = evaluate_submission_guard(bad_summary, state, [], now)
    assert dec.approved is False
    assert dec.reason == "verification_failed"

    # 2. Duplicate sha256
    dup_summary = VerificationSummary(
        all_salts_pass=True,
        worst_salt_gm_score=36.0,
        default_salt_gm_score=36.1,
        submission_zip_sha256="abc123",
    )
    dec = evaluate_submission_guard(dup_summary, state, [], now)
    assert dec.approved is False
    assert dec.reason == "duplicate_sha256"

    # 3. Non-monotonic worst salt score
    reg_summary = VerificationSummary(
        all_salts_pass=True,
        worst_salt_gm_score=33.99,
        default_salt_gm_score=35.5,
        submission_zip_sha256="def456",
    )
    dec = evaluate_submission_guard(reg_summary, state, [], now)
    assert dec.approved is False
    assert dec.reason == "not_monotonic_improvement"


def test_guard_quota_reservation_rules() -> None:
    now = datetime(2026, 12, 6, 15, 0, tzinfo=timezone.utc)
    yesterday = datetime(2026, 12, 5, 23, 0, tzinfo=timezone.utc)

    state = default_state()
    state["best_local_worst_salt_gm_score"] = 34.000
    state["best_submission_sha256"] = "prevsha"

    def _rec(ref: int, dt: datetime) -> KaggleSubmissionRecord:
        return KaggleSubmissionRecord(
            ref=ref,
            status="COMPLETE",
            public_score=34.0,
            private_score=None,
            date_utc=dt,
            description="",
        )

    # 3 submissions today + 1 yesterday => remaining_slots = 2 (in reserve zone)
    records_3_today = [
        _rec(1, yesterday),
        _rec(2, now),
        _rec(3, now),
        _rec(4, now),
    ]

    # Small delta (< 0.005) and <= 35.36103 => blocked by reserve
    small_gain = VerificationSummary(
        all_salts_pass=True,
        worst_salt_gm_score=34.002,
        default_salt_gm_score=34.01,
        submission_zip_sha256="newsha1",
    )
    dec = evaluate_submission_guard(small_gain, state, records_3_today, now)
    assert dec.todays_submissions == 3
    assert dec.remaining_slots == 2
    assert dec.approved is False
    assert dec.reason == "quota_reserved"

    # Overridable via force_reserve
    dec_forced = evaluate_submission_guard(
        small_gain, state, records_3_today, now, force_reserve=True
    )
    assert dec_forced.approved is True

    # Allowed when delta >= MIN_SUBMISSION_DELTA (0.005)
    big_gain = VerificationSummary(
        all_salts_pass=True,
        worst_salt_gm_score=34.006,
        default_salt_gm_score=34.1,
        submission_zip_sha256="newsha2",
    )
    assert (
        evaluate_submission_guard(big_gain, state, records_3_today, now).approved
        is True
    )

    # Allowed when > TARGET_GM_SCORE (35.36103) even if delta < 0.005
    state_near_target = dict(state, best_local_worst_salt_gm_score=TARGET_GM_SCORE)
    above_target = VerificationSummary(
        all_salts_pass=True,
        worst_salt_gm_score=TARGET_GM_SCORE + 0.001,
        default_salt_gm_score=TARGET_GM_SCORE + 0.01,
        submission_zip_sha256="newsha3",
    )
    assert (
        evaluate_submission_guard(
            above_target, state_near_target, records_3_today, now
        ).approved
        is True
    )

    # Exhausted (5 today) => always blocked even with force_reserve
    records_5_today = [_rec(10 + i, now) for i in range(MAX_DAILY_SUBMISSIONS)]
    dec_exhausted = evaluate_submission_guard(
        above_target, state_near_target, records_5_today, now, force_reserve=True
    )
    assert dec_exhausted.approved is False
    assert dec_exhausted.reason == "daily_quota_exhausted"


def test_run_submission_guard_submits_polls_and_updates_state(tmp_path: Path) -> None:
    zip_path = tmp_path / "artifacts" / "submission.zip"
    sha = _write_dummy_zip(zip_path, b"winning-submission-archive")
    summary_path = tmp_path / "artifacts" / "verification_summary.json"
    _write_summary(
        summary_path,
        sha256=sha,
        zip_bytes=zip_path.stat().st_size,
        worst_salt=35.41,
        default_gm=35.48,
    )

    state_path = tmp_path / "state" / "best_submission.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(default_state()), encoding="utf-8")
    decision_path = tmp_path / "artifacts" / "submission_decision.json"

    now = datetime(2026, 12, 6, 16, 0, tzinfo=timezone.utc)
    baseline = KaggleSubmissionRecord(
        ref=58437783,
        status="COMPLETE",
        public_score=28.09535,
        private_score=None,
        date_utc=datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc),
        description="baseline",
    )
    pending = KaggleSubmissionRecord(
        ref=58440100,
        status="PENDING",
        public_score=None,
        private_score=None,
        date_utc=now,
        description=f"vqcc sha256={sha[:12]}",
    )
    complete = KaggleSubmissionRecord(
        ref=58440100,
        status="COMPLETE",
        public_score=35.45123,
        private_score=None,
        date_utc=now,
        description=f"vqcc sha256={sha[:12]}",
    )

    client = FakeSubmissionClient(
        polls=[
            [baseline],  # pre-submit live check
            [baseline, pending],  # poll 1
            [baseline, complete],  # poll 2
        ]
    )

    clock = [0.0]

    def _sleep(sec: float) -> None:
        clock[0] += sec

    decision, completed = run_submission_guard(
        summary_path=summary_path,
        submission_zip_path=zip_path,
        state_path=state_path,
        client=client,
        decision_out_path=decision_path,
        poll_interval_s=0.1,
        now_fn=lambda: now,
        sleep_fn=_sleep,
        monotonic_fn=lambda: clock[0],
    )

    assert decision.approved is True
    assert completed is not None
    assert completed.ref == 58440100
    assert len(client.submitted) == 1

    saved = json.loads(state_path.read_text(encoding="utf-8"))
    assert saved["best_kaggle_score"] == pytest.approx(35.45123)
    assert saved["best_kaggle_ref"] == 58440100
    assert saved["best_local_worst_salt_gm_score"] == pytest.approx(35.41)
    assert saved["best_local_default_salt_gm_score"] == pytest.approx(35.48)
    assert saved["best_submission_sha256"] == sha
    assert len(saved["history"]) == 1
    assert saved["history"][0]["status"] == "COMPLETE"

    dec_json = json.loads(decision_path.read_text(encoding="utf-8"))
    assert dec_json["submitted"] is True
    assert dec_json["kaggle_public_score"] == pytest.approx(35.45123)


def test_run_submission_guard_fails_loudly_on_kaggle_error(tmp_path: Path) -> None:
    zip_path = tmp_path / "artifacts" / "submission.zip"
    sha = _write_dummy_zip(zip_path, b"bad-magic-bytes")
    summary_path = tmp_path / "artifacts" / "verification_summary.json"
    _write_summary(
        summary_path,
        sha256=sha,
        zip_bytes=zip_path.stat().st_size,
        worst_salt=35.41,
        default_gm=35.48,
    )
    state_path = tmp_path / "state" / "best_submission.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(default_state()), encoding="utf-8")

    now = datetime(2026, 12, 6, 16, 0, tzinfo=timezone.utc)
    baseline = KaggleSubmissionRecord(
        ref=58437783,
        status="COMPLETE",
        public_score=28.09535,
        private_score=None,
        date_utc=datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc),
        description="baseline",
    )
    errored = KaggleSubmissionRecord(
        ref=58440101,
        status="ERROR",
        public_score=None,
        private_score=None,
        date_utc=now,
        description=f"vqcc sha256={sha[:12]}",
        error_description="Invalid magic bytes",
    )

    client = FakeSubmissionClient(polls=[[baseline], [baseline, errored]])
    with pytest.raises(SubmissionFailedError, match="Invalid magic bytes"):
        run_submission_guard(
            summary_path=summary_path,
            submission_zip_path=zip_path,
            state_path=state_path,
            client=client,
            poll_interval_s=0.01,
            now_fn=lambda: now,
            sleep_fn=lambda _: None,
        )

    # State must NOT record the failed submission as best_submission_sha256
    saved = json.loads(state_path.read_text(encoding="utf-8"))
    assert saved["best_submission_sha256"] is None
    assert saved["best_kaggle_score"] == pytest.approx(28.09535)


def test_run_submission_guard_fails_on_missing_history_and_timeout(
    tmp_path: Path,
) -> None:
    zip_path = tmp_path / "artifacts" / "submission.zip"
    sha = _write_dummy_zip(zip_path, b"valid-archive")
    summary_path = tmp_path / "artifacts" / "verification_summary.json"
    _write_summary(
        summary_path,
        sha256=sha,
        zip_bytes=zip_path.stat().st_size,
        worst_salt=35.41,
        default_gm=35.48,
    )
    state_path = tmp_path / "state" / "best_submission.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(default_state()), encoding="utf-8")

    now = datetime(2026, 12, 6, 16, 0, tzinfo=timezone.utc)
    baseline = KaggleSubmissionRecord(
        ref=58437783,
        status="COMPLETE",
        public_score=28.09535,
        private_score=None,
        date_utc=datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc),
        description="baseline",
    )

    # Case 1: missing from history completely
    clock1 = [0.0]
    client_missing = FakeSubmissionClient(polls=[[baseline], [baseline]])
    with pytest.raises(SubmissionMissingFromHistoryError):
        run_submission_guard(
            summary_path=summary_path,
            submission_zip_path=zip_path,
            state_path=state_path,
            client=client_missing,
            poll_timeout_s=0.05,
            poll_interval_s=0.02,
            now_fn=lambda: now,
            sleep_fn=lambda s: clock1.__setitem__(0, clock1[0] + s),
            monotonic_fn=lambda: clock1[0],
        )

    # Case 2: stuck PENDING beyond timeout
    clock2 = [0.0]
    pending = KaggleSubmissionRecord(
        ref=58440200,
        status="PENDING",
        public_score=None,
        private_score=None,
        date_utc=now,
        description=f"vqcc sha256={sha[:12]}",
    )
    client_pending = FakeSubmissionClient(polls=[[baseline], [baseline, pending]])
    with pytest.raises(SubmissionTimeoutError):
        run_submission_guard(
            summary_path=summary_path,
            submission_zip_path=zip_path,
            state_path=state_path,
            client=client_pending,
            poll_timeout_s=0.05,
            poll_interval_s=0.02,
            now_fn=lambda: now,
            sleep_fn=lambda s: clock2.__setitem__(0, clock2[0] + s),
            monotonic_fn=lambda: clock2[0],
        )


def test_parse_optional_float_rejects_non_finite_and_summary_checks_bytes(
    tmp_path: Path,
) -> None:
    for bad in (float("inf"), float("-inf"), float("nan"), "inf", "-inf", "Infinity", "nan"):
        assert parse_optional_float(bad) is None
    assert parse_optional_float("35.5") == pytest.approx(35.5)

    zip_path = tmp_path / "submission.zip"
    sha = _write_dummy_zip(zip_path, b"exact-22-byte-payload!")
    summary_path = tmp_path / "verification_summary.json"

    # Reject non-finite worst_salt_gm_score
    summary_path.write_text(
        json.dumps(
            {
                "all_salts_pass": True,
                "worst_salt_gm_score": "inf",
                "default_salt": {"gm_score": 35.5},
                "submission_zip_sha256": sha,
                "submission_zip_bytes": len(b"exact-22-byte-payload!"),
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(SubmissionGuardError, match="worst_salt_gm_score"):
        VerificationSummary.from_file(summary_path, zip_path)

    # Reject non-finite default_salt.gm_score
    summary_path.write_text(
        json.dumps(
            {
                "all_salts_pass": True,
                "worst_salt_gm_score": 35.4,
                "default_salt": {"gm_score": "Infinity"},
                "submission_zip_sha256": sha,
                "submission_zip_bytes": len(b"exact-22-byte-payload!"),
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(SubmissionGuardError, match="default_salt.gm_score"):
        VerificationSummary.from_file(summary_path, zip_path)

    # Reject mismatched submission_zip_bytes
    summary_path.write_text(
        json.dumps(
            {
                "all_salts_pass": True,
                "worst_salt_gm_score": 35.4,
                "default_salt": {"gm_score": 35.5},
                "submission_zip_sha256": sha,
                "submission_zip_bytes": 99999,
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(SubmissionGuardError, match="byte size does not match"):
        VerificationSummary.from_file(summary_path, zip_path)


def test_client_submit_file_falls_back_on_empty_ref_or_failure_message(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    zip_path = tmp_path / "submission.zip"
    _write_dummy_zip(zip_path)
    client = KaggleSubmissionClient(token="KGAT_fake_unit_test_token_123456")

    fake_api = MagicMock()
    # KaggleApi returns a response with ref=None and failure message without raising
    fake_api.competition_submit.return_value = SimpleNamespace(
        ref=None, message="Could not submit to competition"
    )
    monkeypatch.setattr(client, "_build_kaggle_api", lambda: fake_api)
    monkeypatch.setattr(
        client,
        "_sdk_submit_file",
        MagicMock(return_value=SubmitReceipt(ref=58449999, transport="kagglesdk_resumable")),
    )

    receipt = client.submit_file(
        zip_path, "msg", "google-verifiable-quantum-circuit-compilation"
    )
    assert receipt.transport == "kagglesdk_resumable"
    assert receipt.ref == 58449999

    # Also test ref=0 triggers fallback, and if all transports fail, raises SubmissionGuardError
    fake_api.competition_submit.return_value = SimpleNamespace(
        ref=0, message="Successfully submitted"
    )
    monkeypatch.setattr(
        client,
        "_sdk_submit_file",
        MagicMock(side_effect=RuntimeError("sdk failed")),
    )
    monkeypatch.setattr(
        client,
        "_rest_resumable_submit_file",
        MagicMock(side_effect=RuntimeError("rest failed")),
    )
    with pytest.raises(SubmissionGuardError, match="All Kaggle submission transports failed"):
        client.submit_file(
            zip_path, "msg", "google-verifiable-quantum-circuit-compilation"
        )


def test_client_retries_on_http_429_and_succeeds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    zip_path = tmp_path / "submission.zip"
    _write_dummy_zip(zip_path)
    sleeps: list[float] = []
    secret = "KGAT_secret_token_must_not_leak_999"
    client = KaggleSubmissionClient(
        token=secret,
        sleep_fn=sleeps.append,
        max_retries=4,
        retry_base_delay_s=5.0,
        retry_max_delay_s=30.0,
    )

    # Force REST fallback for list_submissions and test HTTP 429 -> 200 retry with Retry-After
    monkeypatch.setattr(
        client,
        "_build_kaggle_api",
        MagicMock(side_effect=ValueError("Missing KAGGLE_USERNAME")),
    )
    monkeypatch.setattr(
        client,
        "_build_kagglesdk_client",
        MagicMock(side_effect=ImportError("kagglesdk missing")),
    )

    mock_requests = MagicMock()
    resp_429 = MagicMock(status_code=429, headers={"Retry-After": "9"})
    resp_ok_list = MagicMock(status_code=200)
    resp_ok_list.json.return_value = [
        {
            "ref": 58441000,
            "status": "complete",
            "publicScore": "35.40000",
            "date": "2026-12-06T12:00:00Z",
            "description": "retried",
        }
    ]
    mock_requests.get.side_effect = [resp_429, resp_ok_list]

    start_429 = MagicMock(status_code=429, headers={})
    start_ok = MagicMock(status_code=200)
    start_ok.json.return_value = {"createUrl": "https://upload.example/r", "token": "tok"}
    put_503 = MagicMock(status_code=503, headers={})
    put_ok = MagicMock(status_code=200)
    submit_ok = MagicMock(status_code=200, content=b'{"ref": 58441001}')
    submit_ok.json.return_value = {"ref": 58441001, "message": "ok"}

    mock_requests.post.side_effect = [start_429, start_ok, submit_ok]
    mock_requests.put.side_effect = [put_503, put_ok]
    monkeypatch.setitem(sys.modules, "requests", mock_requests)

    records = client.list_submissions("google-verifiable-quantum-circuit-compilation")
    assert len(records) == 1
    assert records[0].ref == 58441000
    assert sleeps == [9.0]

    receipt = client.submit_file(
        zip_path, "retry submit", "google-verifiable-quantum-circuit-compilation"
    )
    assert receipt.ref == 58441001
    assert receipt.transport == "rest_bearer_resumable"
    assert sleeps == [9.0, 5.0, 5.0]

    # Also test KaggleApi transient 429 retry succeeds without falling back
    fake_api = MagicMock()
    err_429 = RuntimeError(f"429 Too Many Requests token={secret}")
    fake_api.competition_submit.side_effect = [
        err_429,
        SimpleNamespace(ref=58441002, message="Successfully submitted"),
    ]
    monkeypatch.setattr(client, "_build_kaggle_api", lambda: fake_api)
    api_receipt = client.submit_file(
        zip_path, "api retry", "google-verifiable-quantum-circuit-compilation"
    )
    assert api_receipt.transport == "kaggle_api"
    assert api_receipt.ref == 58441002
    assert sleeps == [9.0, 5.0, 5.0, 5.0]

    # Verify exhausted retries redact token in raised SubmissionGuardError
    fake_api.competition_submit.side_effect = RuntimeError(f"HTTP 429 token={secret}")
    with pytest.raises(SubmissionGuardError) as exc_info:
        client.submit_file(
            zip_path, "fail", "google-verifiable-quantum-circuit-compilation"
        )
    assert secret not in str(exc_info.value)
    assert "[REDACTED]" in str(exc_info.value)
