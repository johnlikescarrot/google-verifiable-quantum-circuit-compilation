"""Unit tests for the live-history reconciler (no network, no token)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from vqcc.reconcile_state import reconcile
from vqcc.submission_guard import KaggleSubmissionRecord

NOW = datetime(2026, 12, 8, 5, 0, tzinfo=timezone.utc)


def _rec(ref, status, score=None, description="", err=None):
    return KaggleSubmissionRecord(
        ref=ref,
        status=status,
        public_score=score,
        private_score=None,
        date_utc=datetime(2026, 12, 8, 4, 39, tzinfo=timezone.utc),
        description=description,
        error_description=err,
    )


def _write(tmp_path: Path, payload: dict) -> Path:
    p = tmp_path / "state" / "best_submission.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload), encoding="utf-8")
    return p


def test_poll_failed_row_is_repaired_from_live_history(tmp_path: Path) -> None:
    """The 2026-12-08 regression: accepted upload recorded as poll_failed/None."""
    path = _write(
        tmp_path,
        {
            "best_kaggle_score": 33.6252,
            "best_kaggle_ref": 59500120,
            "best_local_worst_salt_gm_score": 33.62502,
            "history": [
                {
                    "ref": 59500120,
                    "status": "COMPLETE",
                    "public_score": 33.6252,
                    "local_worst_salt_gm_score": 33.62502,
                    "sha256": "aaa",
                },
                {
                    "ref": 59526548,
                    "status": "poll_failed",
                    "public_score": None,
                    "local_worst_salt_gm_score": 33.6250192,
                    "sha256": "bbb",
                },
            ],
        },
    )

    out = reconcile(
        state_path=path,
        competition="c",
        records=[_rec(59500120, "COMPLETE", 33.6252), _rec(59526548, "COMPLETE", 33.6252)],
        now=NOW,
    )

    state = out["state"]
    row = [r for r in state["history"] if r["ref"] == 59526548][0]
    assert row["status"] == "COMPLETE"
    assert row["public_score"] == 33.6252
    assert state["last_checked_utc"] == "2026-12-08T05:00:00Z"
    assert any("public_score" in c for c in out["changes"])


def test_best_score_only_moves_forward_from_live_completed_scores(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        {
            "best_kaggle_score": 33.6252,
            "best_kaggle_ref": 1,
            "history": [{"ref": 1, "status": "COMPLETE", "public_score": 33.6252}],
        },
    )

    out = reconcile(
        state_path=path,
        competition="c",
        records=[_rec(1, "COMPLETE", 33.6252), _rec(2, "COMPLETE", 34.5)],
        now=NOW,
    )

    assert out["state"]["best_kaggle_score"] == 34.5
    assert out["state"]["best_kaggle_ref"] == 2
    assert any(r["ref"] == 2 for r in out["state"]["history"])


def test_pending_submission_is_not_recorded_and_never_scored(tmp_path: Path) -> None:
    path = _write(tmp_path, {"best_kaggle_score": 33.0, "history": []})
    out = reconcile(
        state_path=path,
        competition="c",
        records=[_rec(7, "PENDING", None)],
        now=NOW,
    )
    assert out["state"]["history"] == []
    assert out["state"]["best_kaggle_score"] == 33.0


def test_reconcile_is_idempotent(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        {
            "best_kaggle_score": 33.6252,
            "best_kaggle_ref": 1,
            "history": [{"ref": 1, "status": "COMPLETE", "public_score": 33.6252}],
        },
    )
    records = [_rec(1, "COMPLETE", 33.6252)]
    first = reconcile(state_path=path, competition="c", records=records, now=NOW)
    path.write_text(json.dumps(first["state"]), encoding="utf-8")
    second = reconcile(state_path=path, competition="c", records=records, now=NOW)
    assert second["changes"] == []
    assert second["state"]["best_kaggle_score"] == 33.6252


def test_error_submission_keeps_its_reason_without_a_score(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        {"history": [{"ref": 9, "status": "pending", "public_score": None}]},
    )
    out = reconcile(
        state_path=path,
        competition="c",
        records=[_rec(9, "ERROR", None, err="invsqrt.kmb is invalid")],
        now=NOW,
    )
    row = out["state"]["history"][0]
    assert row["status"] == "ERROR"
    assert row["public_score"] is None
    assert "invsqrt" in (row.get("error") or "")
