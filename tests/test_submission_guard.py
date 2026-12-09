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
    DEFAULT_POLL_TIMEOUT_S,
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
    build_arg_parser,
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

    client = KaggleSubmissionClient(token="KGAT" + "_fake_unit_test_token_123456")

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
        == "Bearer " + "KGAT" + "_fake_unit_test_token_123456"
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

    # Small delta (< 0.005) and <= TARGET_GM_SCORE => blocked by reserve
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

    # Allowed when > TARGET_GM_SCORE (35.60678) even if delta < 0.005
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
    client = KaggleSubmissionClient(token="KGAT" + "_fake_unit_test_token_123456")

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
    secret = "KGAT" + "_secret_token_must_not_leak_999"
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


def test_round5_default_poll_timeout_is_2400() -> None:
    assert DEFAULT_POLL_TIMEOUT_S == 2400.0
    args = build_arg_parser().parse_args([])
    assert args.poll_timeout == 2400.0


def test_round5_find_matching_live_record_filters_and_prioritizes() -> None:
    from vqcc.submission_guard import _find_matching_live_record

    now = datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc)
    sha12 = "40861bdd6de0"

    ignored_records = [
        KaggleSubmissionRecord(
            ref=100,
            status="ERROR",
            public_score=None,
            private_score=None,
            date_utc=now,
            description=f"vqcc sha256={sha12}",
        ),
        KaggleSubmissionRecord(
            ref=101,
            status="CANCELLED",
            public_score=None,
            private_score=None,
            date_utc=now,
            description=f"vqcc sha256={sha12}",
        ),
        KaggleSubmissionRecord(
            ref=102,
            status="FAILED",
            public_score=None,
            private_score=None,
            date_utc=now,
            description=f"vqcc sha256={sha12}",
        ),
        KaggleSubmissionRecord(
            ref=103,
            status="COMPLETE",
            public_score=33.6,
            private_score=None,
            date_utc=now,
            description="vqcc sha256=deadbeef0000",
        ),
    ]
    assert _find_matching_live_record(ignored_records, sha12) is None

    pending_low = KaggleSubmissionRecord(
        ref=104,
        status="PENDING",
        public_score=None,
        private_score=None,
        date_utc=now,
        description=f"vqcc sha256={sha12}",
    )
    pending_high = KaggleSubmissionRecord(
        ref=105,
        status="PENDING",
        public_score=None,
        private_score=None,
        date_utc=now,
        description=f"vqcc sha256={sha12}",
    )
    assert _find_matching_live_record([*ignored_records, pending_low, pending_high], sha12) == pending_high

    complete_older_ref = KaggleSubmissionRecord(
        ref=99,
        status="COMPLETE",
        public_score=33.6252,
        private_score=None,
        date_utc=now,
        description=f"vqcc SHA256={sha12.upper()}",
    )
    assert (
        _find_matching_live_record(
            [*ignored_records, pending_high, complete_older_ref], sha12
        )
        == complete_older_ref
    )


def test_round5_reconciles_matching_complete_live_record_without_submitting(
    tmp_path: Path,
) -> None:
    zip_path = tmp_path / "artifacts" / "submission.zip"
    sha = _write_dummy_zip(zip_path, b"timed-out-archive-bytes")
    summary_path = tmp_path / "artifacts" / "verification_summary.json"
    _write_summary(
        summary_path,
        sha256=sha,
        zip_bytes=zip_path.stat().st_size,
        worst_salt=33.62502,
        default_gm=33.62540,
    )

    state_path = tmp_path / "state" / "best_submission.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    init_state = default_state()
    init_state["best_local_worst_salt_gm_score"] = 28.09535
    init_state["best_kaggle_score"] = 28.09535
    init_state["best_submission_sha256"] = None
    state_path.write_text(json.dumps(init_state), encoding="utf-8")
    decision_path = tmp_path / "artifacts" / "submission_decision.json"

    now = datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc)
    live_complete = KaggleSubmissionRecord(
        ref=59482755,
        status="COMPLETE",
        public_score=33.6252,
        private_score=None,
        date_utc=now,
        description=f"vqcc worst_salt=33.62502 default=33.62540 sha256={sha[:12]}",
    )
    client = FakeSubmissionClient(polls=[[live_complete]])

    decision, completed = run_submission_guard(
        summary_path=summary_path,
        submission_zip_path=zip_path,
        state_path=state_path,
        client=client,
        decision_out_path=decision_path,
        now_fn=lambda: now,
    )

    assert len(client.submitted) == 0
    assert decision.approved is False
    assert decision.reason == "reconciled_existing_submission"
    assert completed == live_complete

    saved = json.loads(state_path.read_text(encoding="utf-8"))
    assert saved["best_submission_sha256"] == sha
    assert saved["best_local_worst_salt_gm_score"] == pytest.approx(33.62502)
    assert saved["best_local_default_salt_gm_score"] == pytest.approx(33.62540)
    assert saved["best_kaggle_score"] == pytest.approx(33.6252)
    assert saved["best_kaggle_ref"] == 59482755
    assert len(saved["history"]) == 1
    assert saved["history"][0]["transport"] == "reconciled_live"
    assert saved["history"][0]["ref"] == 59482755

    dec_json = json.loads(decision_path.read_text(encoding="utf-8"))
    assert dec_json["submitted"] is False
    assert dec_json["dry_run"] is False
    assert dec_json["decision"]["approved"] is False
    assert dec_json["decision"]["reason"] == "reconciled_existing_submission"
    assert dec_json["submission_ref"] == 59482755
    assert dec_json["kaggle_public_score"] == pytest.approx(33.6252)


def test_round5_reconciles_pending_live_record_and_guards_lower_completed_score(
    tmp_path: Path,
) -> None:
    now = datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc)

    # Case A: matching PENDING polls to COMPLETE and beats live_best_kaggle_score -> promotes state without submit_file
    zip_a = tmp_path / "a" / "submission.zip"
    sha_a = _write_dummy_zip(zip_a, b"pending-to-win")
    sum_a = tmp_path / "a" / "verification_summary.json"
    _write_summary(
        sum_a,
        sha256=sha_a,
        zip_bytes=zip_a.stat().st_size,
        worst_salt=35.45,
        default_gm=35.50,
    )
    state_a = tmp_path / "a" / "best_submission.json"
    state_a.parent.mkdir(parents=True, exist_ok=True)
    s_a = default_state()
    s_a["best_local_worst_salt_gm_score"] = 33.62502
    s_a["best_kaggle_score"] = 33.6252
    s_a["best_kaggle_ref"] = 59482755
    s_a["best_submission_sha256"] = "prev_sha_" + "0" * 55
    state_a.write_text(json.dumps(s_a), encoding="utf-8")

    prior_live = KaggleSubmissionRecord(
        ref=59482755,
        status="COMPLETE",
        public_score=33.6252,
        private_score=None,
        date_utc=now,
        description="vqcc sha256=40861bdd6de0",
    )
    pending_a = KaggleSubmissionRecord(
        ref=59500001,
        status="PENDING",
        public_score=None,
        private_score=None,
        date_utc=now,
        description=f"vqcc sha256={sha_a[:12]}",
    )
    complete_a = KaggleSubmissionRecord(
        ref=59500001,
        status="COMPLETE",
        public_score=35.48,
        private_score=None,
        date_utc=now,
        description=f"vqcc sha256={sha_a[:12]}",
    )
    client_a = FakeSubmissionClient(
        polls=[
            [prior_live, pending_a],
            [prior_live, complete_a],
        ]
    )
    clock_a = [0.0]
    dec_a, rec_a = run_submission_guard(
        summary_path=sum_a,
        submission_zip_path=zip_a,
        state_path=state_a,
        client=client_a,
        poll_interval_s=0.05,
        now_fn=lambda: now,
        sleep_fn=lambda s: clock_a.__setitem__(0, clock_a[0] + s),
        monotonic_fn=lambda: clock_a[0],
    )
    assert len(client_a.submitted) == 0
    assert dec_a.approved is False
    assert dec_a.reason == "reconciled_existing_submission"
    assert rec_a == complete_a
    saved_a = json.loads(state_a.read_text(encoding="utf-8"))
    assert saved_a["best_submission_sha256"] == sha_a
    assert saved_a["best_kaggle_score"] == pytest.approx(35.48)
    assert saved_a["best_kaggle_ref"] == 59500001

    # Case B: matching PENDING finishes with score < live_best_kaggle_score -> refuses to overwrite best_submission_sha256
    zip_b = tmp_path / "b" / "submission.zip"
    sha_b = _write_dummy_zip(zip_b, b"pending-stale-lower")
    sum_b = tmp_path / "b" / "verification_summary.json"
    _write_summary(
        sum_b,
        sha256=sha_b,
        zip_bytes=zip_b.stat().st_size,
        worst_salt=34.10,
        default_gm=34.20,
    )
    state_b = tmp_path / "b" / "best_submission.json"
    state_b.parent.mkdir(parents=True, exist_ok=True)
    prev_sha_b = "keep_best_" + "a" * 54
    s_b = default_state()
    s_b["best_local_worst_salt_gm_score"] = 33.62502
    s_b["best_kaggle_score"] = 35.60
    s_b["best_kaggle_ref"] = 59500099
    s_b["best_submission_sha256"] = prev_sha_b
    state_b.write_text(json.dumps(s_b), encoding="utf-8")

    higher_live = KaggleSubmissionRecord(
        ref=59500099,
        status="COMPLETE",
        public_score=35.60,
        private_score=None,
        date_utc=now,
        description="vqcc sha256=ffffffffffff",
    )
    pending_b = KaggleSubmissionRecord(
        ref=59500002,
        status="PENDING",
        public_score=None,
        private_score=None,
        date_utc=now,
        description=f"vqcc sha256={sha_b[:12]}",
    )
    complete_b = KaggleSubmissionRecord(
        ref=59500002,
        status="COMPLETE",
        public_score=34.05,
        private_score=None,
        date_utc=now,
        description=f"vqcc sha256={sha_b[:12]}",
    )
    client_b = FakeSubmissionClient(
        polls=[
            [higher_live, pending_b],
            [higher_live, complete_b],
        ]
    )
    clock_b = [0.0]
    run_submission_guard(
        summary_path=sum_b,
        submission_zip_path=zip_b,
        state_path=state_b,
        client=client_b,
        poll_interval_s=0.05,
        now_fn=lambda: now,
        sleep_fn=lambda s: clock_b.__setitem__(0, clock_b[0] + s),
        monotonic_fn=lambda: clock_b[0],
    )
    assert len(client_b.submitted) == 0
    saved_b = json.loads(state_b.read_text(encoding="utf-8"))
    assert saved_b["best_submission_sha256"] == prev_sha_b
    assert saved_b["best_local_worst_salt_gm_score"] == pytest.approx(33.62502)
    assert saved_b["best_kaggle_score"] == pytest.approx(35.60)


def test_round5_cancelled_or_failed_live_record_triggers_fresh_submit(
    tmp_path: Path,
) -> None:
    zip_path = tmp_path / "artifacts" / "submission.zip"
    sha = _write_dummy_zip(zip_path, b"retry-after-cancelled")
    summary_path = tmp_path / "artifacts" / "verification_summary.json"
    _write_summary(
        summary_path,
        sha256=sha,
        zip_bytes=zip_path.stat().st_size,
        worst_salt=35.55,
        default_gm=35.60,
    )
    state_path = tmp_path / "state" / "best_submission.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(default_state()), encoding="utf-8")

    now = datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc)
    cancelled = KaggleSubmissionRecord(
        ref=59500010,
        status="CANCELLED",
        public_score=None,
        private_score=None,
        date_utc=now,
        description=f"vqcc sha256={sha[:12]}",
    )
    failed = KaggleSubmissionRecord(
        ref=59500011,
        status="FAILED",
        public_score=None,
        private_score=None,
        date_utc=now,
        description=f"vqcc sha256={sha[:12]}",
    )
    fresh_complete = KaggleSubmissionRecord(
        ref=59500012,
        status="COMPLETE",
        public_score=35.58,
        private_score=None,
        date_utc=now,
        description=f"vqcc sha256={sha[:12]}",
    )
    client = FakeSubmissionClient(
        polls=[
            [cancelled, failed],
            [cancelled, failed, fresh_complete],
        ]
    )
    decision, completed = run_submission_guard(
        summary_path=summary_path,
        submission_zip_path=zip_path,
        state_path=state_path,
        client=client,
        poll_interval_s=0.01,
        now_fn=lambda: now,
        sleep_fn=lambda _: None,
    )
    assert len(client.submitted) == 1
    assert decision.approved is True
    assert completed == fresh_complete


# ---------------------------------------------------------------------------
# 2026-12-09: the "always submit" path was dead on GitHub runners
# ---------------------------------------------------------------------------
def test_should_fallback_matches_the_kaggle_cli_login_banner() -> None:
    """`KaggleApi()` raises the CLI *login banner*, not a typed auth error.

    On a runner where only ``KAGGLE_API_TOKEN`` is set, `kaggle` refuses with
    "Authentication required to call the Kaggle API. ... kaggle auth login".
    No needle in the original list matched that text, so `submit_file` treated
    it as a hard failure and the bearer-token transports were never tried.
    """
    client = KaggleSubmissionClient(token="KGAT" + "_fake_unit_test_token_123456")
    banner = (
        "Authentication required to call the Kaggle API.\n\n"
        "First, you will need a Kaggle account. You can sign up at\n"
        "  https://www.kaggle.com/account/login\n\n"
        "  Option A: Environment variable\n"
        "    export KAGGLE_API_TOKEN=xxxxxxxxxxxxxx\n"
        "  Option B: API token file\n"
        "    Save the token to ~/.kaggle/access_token\n"
    )
    assert client._should_fallback(ValueError(banner)) is True
    # A genuine competition-side rejection must still NOT trigger a fallback.
    assert client._should_fallback(RuntimeError("Submission quota exceeded")) is False


def test_submit_file_reaches_the_rest_transport_after_the_login_banner(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    zip_path = tmp_path / "submission.zip"
    _write_dummy_zip(zip_path)
    client = KaggleSubmissionClient(token="KGAT" + "_fake_unit_test_token_123456")
    monkeypatch.setattr(
        client,
        "_build_kaggle_api",
        MagicMock(side_effect=ValueError("Authentication required to call the Kaggle API.")),
    )
    monkeypatch.setattr(
        client,
        "_build_kagglesdk_client",
        MagicMock(side_effect=ImportError("kagglesdk missing")),
    )
    monkeypatch.setattr(
        client,
        "_rest_resumable_submit_file",
        MagicMock(return_value=SubmitReceipt(ref=59599999, transport="rest_bearer_resumable")),
    )
    receipt = client.submit_file(
        zip_path, "msg", "google-verifiable-quantum-circuit-compilation"
    )
    assert receipt.ref == 59599999
    assert receipt.transport == "rest_bearer_resumable"


def test_legacy_basic_headers_are_optional(monkeypatch: pytest.MonkeyPatch) -> None:
    client = KaggleSubmissionClient(token="KGAT" + "_fake_unit_test_token_123456")
    monkeypatch.delenv("KAGGLE_USERNAME", raising=False)
    monkeypatch.delenv("KAGGLE_KEY", raising=False)
    assert client._legacy_basic_headers is None
    monkeypatch.setenv("KAGGLE_USERNAME", "johnlikescarrot")
    monkeypatch.setenv("KAGGLE_KEY", "abc123")
    headers = client._legacy_basic_headers
    assert headers is not None
    import base64

    expected = base64.b64encode(b"johnlikescarrot:abc123").decode()
    assert headers["Authorization"] == "Basic " + expected
