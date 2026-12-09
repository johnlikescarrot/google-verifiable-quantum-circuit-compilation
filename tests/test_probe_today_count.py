"""The daily-quota counter must always describe *today*, never a cached yesterday.

Regression for a real, score-losing bug observed on 2026-12-09: ``my_submissions``
was carried forward through a rate-limited probe window, so the committed
``probe/kaggle_state.json`` still carried ``today_utc: 2026-12-08`` and
``today_count: 5``.  Every reader that reads those fields as "submissions used
today" (the score ledger, the submission guard, the workflows' own shell gates)
then believed the account was at 5/5 on a day when nothing had been submitted,
and an upload could be skipped for a quota that did not exist.

Counters are derived data: they are recomputed from ``items`` and the current UTC
date, and they are recomputed again when a section is carried forward.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from vqcc import probe_kaggle


def _utc(date_iso: str) -> datetime:
    return datetime.fromisoformat(date_iso + "T12:00:00+00:00")


def test_recount_today_ignores_a_stale_committed_counter() -> None:
    stale = {
        "count": 15,
        "today_utc": "2026-12-08",
        "today_count": 5,
        "items": [
            {"ref": 1, "date": "2026-12-08T04:27:30Z", "status": "complete"},
            {"ref": 2, "date": "2026-12-08T04:24:01Z", "status": "complete"},
            {"ref": 3, "date": "2026-12-07T17:00:46Z", "status": "complete"},
        ],
    }
    out = probe_kaggle.recount_today(stale, _utc("2026-12-09"))
    assert out["today_utc"] == "2026-12-09"
    assert out["today_count"] == 0
    assert out["today_refs"] == []
    # The append-only history itself must survive untouched.
    assert out["count"] == 15
    assert len(out["items"]) == 3
    # The stale object is not mutated in place.
    assert stale["today_count"] == 5


def test_recount_today_counts_real_uploads_on_the_current_day() -> None:
    payload = {
        "count": 2,
        "today_utc": "2026-12-08",
        "today_count": 5,
        "items": [
            {"ref": 10, "date": "2026-12-09T01:00:00Z"},
            {"ref": 11, "date": "2026-12-09T02:00:00Z"},
            {"ref": 9, "date": "2026-12-08T04:00:00Z"},
        ],
    }
    out = probe_kaggle.recount_today(payload, _utc("2026-12-09"))
    assert out["today_count"] == 2
    assert out["today_refs"] == [10, 11]


def test_recount_today_leaves_a_payload_without_items_alone() -> None:
    # No evidence -> the recorded numbers are all we have; do not invent zeros.
    out = probe_kaggle.recount_today({"count": 1, "today_utc": "2026-12-08", "today_count": 5})
    assert out["today_count"] == 5
    assert out["today_utc"] == "2026-12-08"


def test_recount_today_passes_through_an_error_payload() -> None:
    err = {"__error__": "HTTP 429"}
    assert probe_kaggle.recount_today(err) == err


def test_merge_reports_recounts_a_carried_forward_section() -> None:
    yesterday = "2026-12-08"
    previous = {
        "probed_at_utc": f"{yesterday}T11:41:57+00:00",
        "my_submissions": {
            "count": 2,
            "today_utc": yesterday,
            "today_count": 5,
            "items": [
                {"ref": 1, "date": f"{yesterday}T04:00:00Z"},
                {"ref": 2, "date": f"{yesterday}T05:00:00Z"},
            ],
        },
    }
    current = {
        "probed_at_utc": "2026-12-09T14:17:52+00:00",
        "my_submissions": {"__error__": "HTTP 429"},
        "leaderboard": {"count": 1, "top": []},
    }
    merged = probe_kaggle.merge_reports(previous, current)
    assert merged["degraded"] is True
    assert "my_submissions" in merged["carried_forward_from"]
    # Carried *history*, but a counter that describes today.
    assert merged["my_submissions"]["count"] == 2
    assert merged["my_submissions"]["today_utc"] == datetime.now(timezone.utc).date().isoformat()
    assert merged["my_submissions"]["today_count"] == 0


def test_merge_reports_is_json_serialisable_and_stable() -> None:
    prev = json.loads(json.dumps({"my_submissions": {"items": [], "today_count": 0}}))
    cur = {"probed_at_utc": "2026-12-09T00:00:00+00:00", "my_submissions": {"__error__": "x"}}
    merged = probe_kaggle.merge_reports(prev, cur)
    json.dumps(merged)  # must not raise


def test_probe_my_submissions_records_the_counted_refs(monkeypatch) -> None:
    today = datetime.now(timezone.utc).date().isoformat()
    payload = [
        {"ref": 7, "date": f"{today}T01:00:00Z", "status": "complete", "publicScore": "33.62520"},
        {"ref": 6, "date": "2026-01-01T01:00:00Z", "status": "complete", "publicScore": "1.0"},
    ]

    class _Session:
        def get(self, url, params=None, timeout=None):  # noqa: ANN001, D401 - test double
            class _Resp:
                status_code = 200
                text = ""

                @staticmethod
                def json():
                    return payload

            return _Resp()

    out = probe_kaggle.probe_my_submissions(_Session())
    assert out["today_count"] == 1
    assert out["today_refs"] == [7]
    assert out["today_utc"] == today


def test_duplicate_refusal_is_success_not_failure(monkeypatch, tmp_path):
    """An already-scored archive is a policy no-op, so the CLI must exit 0.

    Run 48324695279 (2026-12-09) selected a release archive whose SHA-256 was
    already on the board, `submit_archive` correctly refused to spend a slot, and
    the CLI still exited non-zero -- which made the workflow report a red
    "Submit" step for a deliberate, correct refusal.
    """
    from vqcc import arena_submit

    zip_path = tmp_path / "submission.zip"
    zip_path.write_bytes(b"PK\x03\x04 not really a zip")
    state_path = tmp_path / "state.json"
    out_path = tmp_path / "result.json"

    def _fake_submit(**kwargs):  # noqa: ANN003, ANN202 - test double
        return {
            "status": "skipped_duplicate",
            "submitted": False,
            "error": "archive sha256 deadbeef0000 was already submitted (refs [1])",
        }

    monkeypatch.setenv("KAGGLE_API_TOKEN", "KGAT_" + "0" * 32)
    monkeypatch.setattr(arena_submit, "submit_archive", _fake_submit)
    argv = [
        "--zip", str(zip_path),
        "--state", str(state_path),
        "--out", str(out_path),
    ]
    assert arena_submit.main(argv) == 0
    assert json.loads(out_path.read_text())["status"] == "skipped_duplicate"


class _RateLimitedHistory:
    """A client whose ``list_submissions`` is 429 while ``submit_file`` works."""

    def __init__(self) -> None:
        self.submitted_with: list[str] = []

    def list_submissions(self, competition):  # noqa: ANN001, D401 - test double
        raise RuntimeError("Kaggle REST list_submissions failed with HTTP 429")

    def submit_file(self, file_path, message, competition):  # noqa: ANN001, D401
        from vqcc.submission_guard import SubmitReceipt

        self.submitted_with.append(str(file_path))
        return SubmitReceipt(ref=777, transport="fake")


def _verified_archive(tmp_path):
    import json
    from pathlib import Path

    from vqcc import arena_submit

    zip_path = Path(tmp_path) / "submission.zip"
    zip_path.write_bytes(b"PK\x03\x04fake")
    summary = Path(tmp_path) / "verification_summary.json"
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
    state = Path(tmp_path) / "state.json"
    state.write_text("{}", encoding="utf-8")
    return zip_path, summary, state


def test_rate_limited_history_refuses_when_guards_are_required(tmp_path) -> None:
    import pytest

    from vqcc import arena_submit

    zip_path, summary, state = _verified_archive(tmp_path)
    with pytest.raises(arena_submit.ArenaSubmitError) as excinfo:
        arena_submit.submit_archive(
            zip_path=zip_path,
            summary_path=summary,
            state_path=state,
            client=_RateLimitedHistory(),
            poll_timeout_s=0.1,
        )
    assert "rate-limited" in str(excinfo.value)


def test_rate_limited_history_still_uploads_when_guards_are_overridden(tmp_path) -> None:
    """The upload must not depend on an unrelated, rate-limited read endpoint.

    2026-12-09: three consecutive always-submit runs exited 1 with
    "competition_submissions' is rate-limited" without ever offering the archive
    to competition_submit, which is a separate endpoint with a separate limit.
    """
    from vqcc import arena_submit

    zip_path, summary, state = _verified_archive(tmp_path)
    client = _RateLimitedHistory()
    result = arena_submit.submit_archive(
        zip_path=zip_path,
        summary_path=summary,
        state_path=state,
        client=client,
        poll_timeout_s=0.1,
        allow_duplicate=True,
        ignore_quota=True,
    )
    assert result["submitted"] is True
    assert result["submission_ref"] == 777
    assert result["submission_history_source"] == "unavailable"
    assert "429" in result["submission_history_error"]
    assert client.submitted_with == [str(zip_path)]


def test_failed_upload_still_writes_a_result_file(tmp_path, monkeypatch) -> None:
    """A failure must leave a machine-readable record, not just a red step.

    2026-12-09: every failed always-submit run wrote *no* submission_result.json,
    so the reason for the failure was lost with the (unretrievable) logs.
    """
    from vqcc import arena_submit

    out = tmp_path / "result.json"

    def _boom(**kwargs):  # noqa: ANN003, ANN202 - test double
        raise RuntimeError("All Kaggle submission transports failed (rest=invalid archive)")

    monkeypatch.setenv("KAGGLE_API_TOKEN", "KGAT_" + "0" * 32)
    monkeypatch.setattr(arena_submit, "submit_archive", _boom)
    argv = [
        "--zip", str(tmp_path / "submission.zip"),
        "--state", str(tmp_path / "state.json"),
        "--out", str(out),
        "--dry-run",
    ]
    assert arena_submit.main(argv) == 1
    data = json.loads(out.read_text())
    assert data["submitted"] is False
    assert "invalid archive" in data["error"]
    assert data["status"] == "exception"


def test_system_exit_from_kaggle_authenticate_falls_back_to_rest(monkeypatch, tmp_path) -> None:
    """kaggle>=2.2 `authenticate()` calls exit(1); that must not kill the upload.

    It is a ``SystemExit`` (a ``BaseException``), so every ``except Exception`` in
    the upload path skipped it. Four always-submit runs on 2026-12-09 died this
    way with no error text, no result file and no fallback transport attempt.
    """
    import pytest

    from vqcc.submission_guard import (
        KaggleSubmissionClient,
        SubmissionGuardError,
        SubmitReceipt,
    )

    client = KaggleSubmissionClient(token="KGAT_" + "0" * 32)

    def _auth_then_exit():
        raise SystemExit(1)

    monkeypatch.setattr(client, "_build_kaggle_api", _auth_then_exit)
    monkeypatch.setattr(
        client,
        "_sdk_submit_file",
        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("sdk unavailable")),
    )
    monkeypatch.setattr(
        client,
        "_rest_resumable_submit_file",
        lambda *a, **k: SubmitReceipt(ref=4242, transport="rest"),
    )
    archive = tmp_path / "submission.zip"
    archive.write_bytes(b"PK\x03\x04fake")
    receipt = client.submit_file(archive, "test", "some-competition")
    assert receipt.ref == 4242
    assert receipt.transport == "rest"


def test_system_exit_is_reported_when_every_transport_fails(monkeypatch, tmp_path) -> None:
    import pytest

    from vqcc.submission_guard import KaggleSubmissionClient, SubmissionGuardError

    client = KaggleSubmissionClient(token="KGAT_" + "0" * 32)

    def _boom(*a, **k):  # noqa: ANN002, ANN003, ANN202
        raise SystemExit(1)

    monkeypatch.setattr(client, "_build_kaggle_api", _boom)
    monkeypatch.setattr(client, "_sdk_submit_file", _boom)
    monkeypatch.setattr(client, "_rest_resumable_submit_file", _boom)
    archive = tmp_path / "submission.zip"
    archive.write_bytes(b"PK\x03\x04fake")
    with pytest.raises(SubmissionGuardError) as excinfo:
        client.submit_file(archive, "test", "some-competition")
    assert "SystemExit" in str(excinfo.value)


def test_kaggle_client_authenticate_reports_a_system_exit_clearly(monkeypatch) -> None:
    """A rejected token must surface as one actionable line, not a help page.

    The 2026-12-09 download diagnostics recorded four identical passes of the
    kaggle CLI help text ('kaggle auth login ... export KAGGLE_API_TOKEN=...')
    because ``KaggleApi.authenticate()`` exits the process instead of raising.
    """
    import pytest

    from vqcc.kaggle_client import KaggleClient

    monkeypatch.setenv("KAGGLE_API_TOKEN", "KGAT_" + "0" * 32)

    class _Api:
        def authenticate(self):  # noqa: ANN202, D401 - test double
            raise SystemExit(1)

    import sys
    import types

    fake_client_mod = types.ModuleType("kaggle.api.kaggle_api_extended")
    fake_client_mod.KaggleApi = lambda *a, **k: _Api()
    fake_pkg = types.ModuleType("kaggle.api")
    fake_pkg.kaggle_api_extended = fake_client_mod
    monkeypatch.setitem(sys.modules, "kaggle", types.ModuleType("kaggle"))
    monkeypatch.setitem(sys.modules, "kaggle.api", fake_pkg)
    monkeypatch.setitem(sys.modules, "kaggle.api.kaggle_api_extended", fake_client_mod)
    client = KaggleClient.__new__(KaggleClient)
    client.api = None
    with pytest.raises(RuntimeError) as excinfo:
        KaggleClient.authenticate(client)
    message = str(excinfo.value)
    assert "SystemExit" in message
    assert "KAGGLE_API_TOKEN was rejected" in message
