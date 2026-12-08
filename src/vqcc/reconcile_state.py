"""Reconcile `state/best_submission.json` with Kaggle's live submission history.

Why this module exists
----------------------
Uploads are asynchronous. `vqcc.arena_submit` submits, then polls until terminal, but a
Kaggle 429/5xx burst during polling can exhaust the poll budget *after* the upload has
already been accepted. The record then keeps a `poll_failed` row with no score, and
`best_kaggle_score` silently stays at the previous value even though the leaderboard moved.

That is exactly what happened on 2026-12-08: submission ref `59526548` was accepted and
scored, but the workflow recorded `poll_failed` with `public_score: None`.

This module is the repair path. It reads the live submission list once, then

* refreshes every history row whose `ref` is now terminal (`COMPLETE`/`ERROR`) with the
  real status, public score and error description,
* appends any completed submission that is missing from the history,
* recomputes `best_kaggle_score` / `best_kaggle_ref` from live completed scores and
  `best_local_worst_salt_gm_score` from the history's local measurements,
* leaves everything else untouched, so it is idempotent and safe to run on every round.

It never invents a score: rows without a live `publicScore` stay unscored.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from vqcc.submission_guard import (
    KaggleSubmissionClient,
    normalize_status,
    poll_submission_until_terminal,
    save_state_atomic,
)

TERMINAL = {"COMPLETE", "ERROR", "CANCELLED"}


def _iso(now: datetime) -> str:
    return now.strftime("%Y-%m-%dT%H:%M:%SZ")


def _as_float(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _as_int(value: Any) -> int | None:
    try:
        if value is None or value == "":
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def reconcile(
    *,
    state_path: Path,
    competition: str,
    records: Sequence[Any],
    now: datetime | None = None,
    extra_poll: bool = False,
    poll_timeout_s: float = 240.0,
    client: KaggleSubmissionClient | None = None,
) -> dict[str, Any]:
    """Merge live Kaggle submissions into the repository state file."""
    now = now or datetime.now(timezone.utc)
    state: dict[str, Any] = {}
    if state_path.is_file():
        state = json.loads(state_path.read_text(encoding="utf-8"))
    history: list[dict[str, Any]] = state.get("history") or []
    if not isinstance(history, list):
        history = []

    live_by_ref: dict[int, Any] = {}
    for rec in records:
        ref = _as_int(getattr(rec, "ref", None))
        if ref is not None:
            live_by_ref[ref] = rec

    changes: list[str] = []

    # 1. Refresh rows we already have.
    for row in history:
        ref = _as_int(row.get("ref"))
        if ref is None or ref not in live_by_ref:
            continue
        rec = live_by_ref[ref]
        status = normalize_status(getattr(rec, "status", None))
        score = _as_float(getattr(rec, "public_score", None))
        err = getattr(rec, "error_description", None)
        if status and status != "UNKNOWN" and row.get("status") != status:
            row["status"] = status
            changes.append(f"ref {ref}: status -> {status}")
        if score is not None and row.get("public_score") != score:
            row["public_score"] = score
            changes.append(f"ref {ref}: public_score -> {score}")
        if err and row.get("error") != err:
            row["error"] = err

    # 2. Append completed submissions the history never captured.
    known = {_as_int(r.get("ref")) for r in history}
    for ref, rec in sorted(live_by_ref.items()):
        if ref in known:
            continue
        status = normalize_status(getattr(rec, "status", None))
        score = _as_float(getattr(rec, "public_score", None))
        if status != "COMPLETE":
            continue
        history.append(
            {
                "ref": ref,
                "sha256": None,
                "description": (getattr(rec, "description", None) or "")[:200] or None,
                "status": status,
                "public_score": score,
                "local_worst_salt_gm_score": None,
                "submitted_at_utc": (
                    rec.date_utc.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                    if getattr(rec, "date_utc", None) is not None
                    else None
                ),
                "source": "reconcile_from_live_history",
            }
        )
        changes.append(f"ref {ref}: recorded COMPLETE score {score}")

    # 3. Optional deep poll of a still-pending ref (bounded; never raises).
    if extra_poll and client is not None:
        pending = [
            _as_int(r.get("ref"))
            for r in history
            if r.get("status") not in TERMINAL and _as_int(r.get("ref")) is not None
        ]
        for ref in pending[-2:]:
            try:
                terminal = poll_submission_until_terminal(
                    client,
                    competition,
                    existing_refs=set(),
                    max_prev_ref=0,
                    expected_ref=ref,
                    expected_message="",
                    timeout_s=poll_timeout_s,
                    initial_interval_s=20.0,
                    max_interval_s=60.0,
                )
            except Exception as exc:  # noqa: BLE001 - reconcile must never fail the build
                print(f"::warning::poll for ref {ref} failed: {type(exc).__name__}: {exc}")
                continue
            if terminal is None:
                continue
            for row in history:
                if _as_int(row.get("ref")) == ref:
                    row["status"] = normalize_status(getattr(terminal, "status", None))
                    row["public_score"] = _as_float(getattr(terminal, "public_score", None))
                    changes.append(f"ref {ref}: deep poll -> {row['status']} {row['public_score']}")

    # 4. Recompute the aggregate claims from live data only.
    completed = [
        r for r in history if r.get("status") == "COMPLETE" and _as_float(r.get("public_score")) is not None
    ]
    if completed:
        best = max(completed, key=lambda r: _as_float(r.get("public_score")) or -1.0)
        best_score = _as_float(best.get("public_score"))
        if state.get("best_kaggle_score") != best_score:
            changes.append(f"best_kaggle_score {state.get('best_kaggle_score')} -> {best_score}")
            state["best_kaggle_score"] = best_score
        if state.get("best_kaggle_ref") != best.get("ref"):
            state["best_kaggle_ref"] = best.get("ref")
        if best.get("sha256") and state.get("best_submission_sha256") != best.get("sha256"):
            state["best_submission_sha256"] = best.get("sha256")

    local_best = [
        _as_float(r.get("local_worst_salt_gm_score"))
        for r in history
        if _as_float(r.get("local_worst_salt_gm_score")) is not None
    ]
    if local_best:
        top_local = max(local_best)
        prev_local = _as_float(state.get("best_local_worst_salt_gm_score")) or 0.0
        if top_local > prev_local:
            state["best_local_worst_salt_gm_score"] = top_local
            changes.append(f"best_local_worst_salt_gm_score -> {top_local}")

    state["history"] = history[-80:]
    state["last_checked_utc"] = _iso(now)
    if changes:
        state["last_reconcile_changes"] = changes[-20:]
    return {"state": state, "changes": changes, "completed": len(completed)}


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Reconcile state/best_submission.json with Kaggle")
    p.add_argument("--state", type=Path, default=Path("state/best_submission.json"))
    p.add_argument("--competition", default="google-verifiable-quantum-circuit-compilation")
    p.add_argument("--out", type=Path, default=None)
    p.add_argument("--extra-poll", action="store_true", help="deep-poll the last pending refs")
    p.add_argument("--poll-timeout", type=float, default=240.0)
    args = p.parse_args(list(argv) if argv is not None else None)

    client = KaggleSubmissionClient()
    records = client.list_submissions(args.competition)
    result = reconcile(
        state_path=args.state,
        competition=args.competition,
        records=records,
        extra_poll=args.extra_poll,
        poll_timeout_s=args.poll_timeout,
        client=client,
    )
    save_state_atomic(args.state, result["state"])
    payload = {
        "changes": result["changes"],
        "completed": result["completed"],
        "best_kaggle_score": result["state"].get("best_kaggle_score"),
        "best_kaggle_ref": result["state"].get("best_kaggle_ref"),
    }
    text = json.dumps(payload, indent=2)
    print(text)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
