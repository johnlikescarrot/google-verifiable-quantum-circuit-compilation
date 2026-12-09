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
