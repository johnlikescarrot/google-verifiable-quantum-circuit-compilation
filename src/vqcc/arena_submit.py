"""Direct, always-submit Kaggle uploader for an already-verified `submission.zip`.

Purpose
-------
`vqcc.submission_guard` is deliberately conservative: it refuses to upload unless the
archive strictly improves on the best known *worst-salt local* score, and it keeps two
daily slots in reserve. That is the right policy for unattended loops, but the companion
request for this repository is explicit: *always* submit the highest-scoring archive and
never silently skip an upload because of a guard.

This module therefore performs an unconditional, quota-aware upload of a prepared
`submission.zip`, records the Kaggle reference number and public score, and appends the
outcome to `state/best_submission.json` so the repository keeps a truthful history.

Design constraints
------------------
* Never prints the token; it is only read from the `KAGGLE_API_TOKEN` environment variable.
* Uses the same REST/SDK dual-path client already proven in `vqcc.submission_guard`.
* Refuses to touch the daily quota when the configured maximum is already reached unless
  `--ignore-quota` is passed, because Kaggle rejects those uploads anyway.
* Polls until terminal status so the recorded score is real rather than a placeholder.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Sequence, TypeVar

from vqcc import COMPETITION_SLUG, MAX_DAILY_SUBMISSIONS

_T = TypeVar("_T")
from vqcc.verifier_runner import DEFAULT_SALTS
from vqcc.submission_guard import (
    KaggleSubmissionClient,
    compute_file_sha256,
    MissingTokenError,
    load_state,
    normalize_status,
    poll_submission_until_terminal,
    save_state_atomic,
    summarize_live_submissions,
    sync_state_from_live,
)


class ArenaSubmitError(RuntimeError):
    """Raised when the direct upload path cannot complete."""


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise ArenaSubmitError(f"Required JSON not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ArenaSubmitError(f"{path} must contain a JSON object")
    return data


def reconcile_pending_refs(
    *,
    state: dict[str, Any],
    records: list[Any],
    now: datetime,
) -> list[dict[str, Any]]:
    """Resolve history entries whose score was still unknown when recorded.

    An upload can succeed while its poll fails (a 429 on the *read* is enough),
    which leaves ``status="poll_failed"``, a real Kaggle ``ref`` and
    ``public_score=None``.  The submission exists server-side, so a later run must
    fill the gap rather than pretend the upload never happened; otherwise the
    ledger permanently under-reports the account's best score.

    Matching is by ``ref`` (exact), and only ``COMPLETE`` rows carrying a numeric
    score upgrade an entry.  The state's best claim moves up when a resolved score
    beats it.  Returns the entries that were resolved.
    """
    by_ref: dict[int, Any] = {}
    for record in records:
        ref = getattr(record, "ref", None)
        if ref is None:
            continue
        try:
            by_ref[int(ref)] = record
        except (TypeError, ValueError):
            continue
    resolved: list[dict[str, Any]] = []
    history = state.get("history")
    if not isinstance(history, list):
        return resolved
    for entry in history:
        if not isinstance(entry, dict):
            continue
        if isinstance(entry.get("public_score"), (int, float)):
            continue
        try:
            ref = int(entry.get("ref"))
        except (TypeError, ValueError):
            continue
        record = by_ref.get(ref)
        if record is None:
            continue
        score = getattr(record, "public_score", None)
        status = str(getattr(record, "status", "") or "").upper()
        if not isinstance(score, (int, float)) or status != "COMPLETE":
            continue
        entry["public_score"] = float(score)
        entry["status"] = "COMPLETE"
        private_score = getattr(record, "private_score", None)
        if isinstance(private_score, (int, float)):
            entry["private_score"] = float(private_score)
        entry["resolved_at_utc"] = _iso(now)
        resolved.append(entry)
    if resolved:
        current = state.get("best_kaggle_score")
        best = float(current) if isinstance(current, (int, float)) else 0.0
        for entry in resolved:
            score = float(entry["public_score"])
            if score > best or not state.get("best_kaggle_ref"):
                best = score
                state["best_kaggle_score"] = score
                state["best_kaggle_ref"] = entry.get("ref")
    return resolved


def submit_archive(
    *,
    zip_path: Path,
    summary_path: Path | None,
    state_path: Path,
    competition: str = COMPETITION_SLUG,
    description: str | None = None,
    dry_run: bool = False,
    ignore_quota: bool = False,
    max_daily_submissions: int = MAX_DAILY_SUBMISSIONS,
    poll_timeout_s: float = 2700.0,
    poll_interval_s: float = 20.0,
    allow_duplicate: bool = False,
    client: KaggleSubmissionClient | None = None,
) -> dict[str, Any]:
    """Upload `zip_path` to Kaggle, wait for the score, and persist the outcome."""
    if not zip_path.is_file():
        raise ArenaSubmitError(f"Submission archive not found: {zip_path}")
    sha256 = compute_file_sha256(zip_path)
    sha12 = sha256[:12]

    summary: dict[str, Any] = {}
    if summary_path is not None and Path(summary_path).is_file():
        summary = _read_json(Path(summary_path))
    if not dry_run:
        if not summary:
            raise ArenaSubmitError(
                "A full Stage B verification_summary.json is required before upload"
            )
        tested_salts = summary.get("salts_tested")
        if (
            summary.get("stage") != "B"
            or summary.get("all_salts_pass") is not True
            or not isinstance(tested_salts, list)
            or len(tested_salts) != len(DEFAULT_SALTS)
            or any(not isinstance(salt, str) for salt in tested_salts)
            or set(tested_salts) != set(DEFAULT_SALTS)
        ):
            raise ArenaSubmitError(
                "Submission rejected: summary must show all four required Stage B salts "
                f"{list(DEFAULT_SALTS)!r} passing"
            )
        summary_sha = summary.get("submission_zip_sha256")
        if not isinstance(summary_sha, str) or summary_sha.lower() != sha256:
            raise ArenaSubmitError(
                "Submission rejected: verification summary SHA-256 does not match submission.zip"
            )
    worst = summary.get("worst_salt_gm_score")
    default_gm = (summary.get("default_salt") or {}).get("gm_score")
    local_gm = worst if isinstance(worst, (int, float)) else None

    if description is None:
        description = (
            f"vqcc worst_salt={worst if worst is not None else 'n/a'} "
            f"default={default_gm if default_gm is not None else 'n/a'} sha256={sha12}"
        )[:120]

    now = _now_utc()
    state = load_state(Path(state_path))
    api = client or KaggleSubmissionClient()
    # The live history is *advisory*: it drives duplicate/quota protection and the
    # recorded best-score bookkeeping, never the upload itself.  Kaggle's
    # submissions/list endpoint rate-limits hard (429) while competition_submit
    # still accepts the file, so a failed read must degrade to "policy unknown"
    # instead of aborting the run before the archive is even offered.
    # 2026-12-09: three consecutive always-submit runs died here.
    history_error: str | None = None
    history_source = "live"
    try:
        records = api.list_submissions(competition)
    except Exception as exc:  # noqa: BLE001 - surface the reason, never the token
        history_error = f"{type(exc).__name__}: {str(exc)[:400]}"
        records = []
        history_source = "unavailable"
        if not (allow_duplicate or ignore_quota):
            # Both guards are unavailable, so neither may silently pass.
            raise ArenaSubmitError(
                "Kaggle submission history is rate-limited and the duplicate/quota "
                f"guards cannot be evaluated ({history_error}). Pass "
                "--allow-duplicate and --ignore-quota to upload without them."
            ) from exc
    resolved = reconcile_pending_refs(state=state, records=records, now=now)
    sync_state_from_live(state, records, now)
    live_best, live_best_ref, today_count = summarize_live_submissions(records, now)

    result: dict[str, Any] = {
        "competition": competition,
        "archive": str(zip_path),
        "archive_bytes": zip_path.stat().st_size,
        "sha256": sha256,
        "description": description,
        "local_worst_salt_gm_score": local_gm,
        "submission_history_source": history_source,
        "submission_history_error": history_error,
        "today_submissions_before": today_count,
        "max_daily_submissions": max_daily_submissions,
        "live_best_kaggle_score_before": live_best,
        "live_best_kaggle_ref_before": live_best_ref,
        "resolved_pending_refs": [
            {"ref": entry.get("ref"), "public_score": entry.get("public_score")}
            for entry in resolved
        ],
        "dry_run": dry_run,
        "submitted": False,
        "submission_ref": None,
        "status": None,
        "public_score": None,
        "private_score": None,
        "error": None,
        "checked_at_utc": _iso(now),
    }

    if dry_run:
        result["status"] = "dry_run"
        return result

    # A daily Kaggle slot is a scarce resource: five were spent on 2026-12-08 on
    # three uploads of the *same* 33.625 archive (refs 59526230/59526421/59526548),
    # which cannot change the score. Refuse an archive whose SHA-256 is already in
    # the submission history unless the caller explicitly overrides.
    already = [r for r in records if str(r.description or "").find(sha12) >= 0]
    result["already_submitted_refs"] = [r.ref for r in already]
    if already and not allow_duplicate and not dry_run:
        result["status"] = "skipped_duplicate"
        result["error"] = (
            f"archive sha256 {sha12} was already submitted "
            f"(refs {[r.ref for r in already]}); refusing to spend a daily slot"
        )
        return result

    if today_count >= max_daily_submissions and not ignore_quota:
        result["status"] = "skipped_quota"
        result["error"] = (
            f"{today_count}/{max_daily_submissions} submissions already used today (UTC)"
        )
        return result

    try:
        receipt = api.submit_file(file_path=zip_path, message=description, competition=competition)
    except Exception as exc:  # noqa: BLE001 - surface the message, never the token
        result["status"] = "submit_failed"
        result["error"] = str(exc)[:800]
        return result

    ref = getattr(receipt, "ref", None)
    if isinstance(ref, str) and ref.isdigit():
        ref = int(ref)
    result["transport"] = getattr(receipt, "transport", None)

    result["submitted"] = True
    result["submission_ref"] = ref
    result["status"] = "pending"
    result["checked_at_utc"] = _iso(_now_utc())

    if ref is not None:
        try:
            terminal = poll_submission_until_terminal(
                api,
                competition,
                existing_refs={r.ref for r in records if r.ref is not None},
                max_prev_ref=0,
                expected_ref=ref,
                expected_message=sha12,
                timeout_s=poll_timeout_s,
                initial_interval_s=poll_interval_s,
                max_interval_s=max(60.0, poll_interval_s * 3),
            )
        except Exception as exc:  # noqa: BLE001
            result["status"] = "poll_failed"
            result["error"] = str(exc)[:800]
            result["note"] = (
                "Upload succeeded; the score is unknown because polling failed. "
                "A later run resolves this by ref via reconcile_pending_refs."
            )
            terminal = None
        if terminal is not None:
            result["status"] = normalize_status(terminal.status)
            result["public_score"] = terminal.public_score
            result["private_score"] = terminal.private_score
            result["error"] = terminal.error_description or None
    result["checked_at_utc"] = _iso(_now_utc())

    # Persist truthful state: remember the archive and the best Kaggle score observed.
    state["last_checked_utc"] = result["checked_at_utc"]
    history = state.get("history")
    if not isinstance(history, list):
        history = []
    history.append(
        {
            "ref": result["submission_ref"],
            "sha256": sha256,
            "description": description,
            "status": result["status"],
            "public_score": result["public_score"],
            "local_worst_salt_gm_score": local_gm,
            "submitted_at_utc": result["checked_at_utc"],
        }
    )
    state["history"] = history[-50:]
    if isinstance(result["public_score"], (int, float)):
        best_kaggle = state.get("best_kaggle_score")
        best_kaggle = float(best_kaggle) if isinstance(best_kaggle, (int, float)) else 0.0
        if float(result["public_score"]) > best_kaggle or not state.get("best_kaggle_ref"):
            state["best_kaggle_score"] = float(result["public_score"])
            state["best_kaggle_ref"] = result["submission_ref"]
    if local_gm is not None:
        prev_local = state.get("best_local_worst_salt_gm_score")
        prev_local = float(prev_local) if isinstance(prev_local, (int, float)) else 0.0
        if float(local_gm) > prev_local:
            state["best_submission_sha256"] = sha256
            state["best_local_worst_salt_gm_score"] = float(local_gm)
            if isinstance(default_gm, (int, float)):
                state["best_local_default_salt_gm_score"] = float(default_gm)
    save_state_atomic(Path(state_path), state)
    return result


def with_rate_limit_backoff(
    fn: Callable[[], _T],
    *,
    attempts: int = 6,
    base_delay_s: float = 20.0,
    max_delay_s: float = 240.0,
    sleep_fn: Callable[[float], None] = time.sleep,
    log: Callable[[str], None] | None = None,
) -> _T:
    """Run ``fn``, retrying only on Kaggle HTTP 429 / 5xx with long backoff.

    The competition API rate-limits per token across the whole account, so a
    concurrent research run can 429 an upload that is otherwise perfectly valid.
    ``submission_guard`` already retries, but its ceiling (6 tries, 90 s) is
    shorter than a realistic 429 window when the fleet is busy; this wrapper
    gives the *entry point* a second, much longer-lived retry so an upload that
    is blocked by a transient rate limit is retried rather than lost.
    """
    last_exc: Exception | None = None
    for attempt in range(1, max(1, int(attempts)) + 1):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 - re-raised below when not retryable
            if not _is_rate_limit_error(exc):
                raise
            last_exc = exc
            if attempt >= attempts:
                break
            delay = min(max_delay_s, base_delay_s * (2 ** (attempt - 1)))
            retry_after = _retry_after_seconds(exc)
            if retry_after is not None:
                delay = min(max_delay_s, max(delay, retry_after))
            if log is not None:
                log(
                    f"Kaggle rate limit (attempt {attempt}/{attempts}); "
                    f"sleeping {delay:.0f}s before retry"
                )
            sleep_fn(delay)
    assert last_exc is not None
    raise last_exc


def _is_rate_limit_error(exc: Exception) -> bool:
    """True for HTTP 429/5xx or explicit 'too many requests' payloads."""
    resp = getattr(exc, "response", None)
    for obj in (resp, exc):
        if obj is None:
            continue
        code = getattr(obj, "status_code", None)
        if isinstance(code, int) and code in {429, 500, 502, 503, 504}:
            return True
    # Deliberately narrow: a bare "rate limit" substring shows up in ordinary
    # validation failures too, and retrying those wastes the daily quota budget.
    msg = str(exc).lower()
    if "too many requests" in msg:
        return True
    return re.search(r"\b(?:429|500|502|503|504)\b", msg) is not None


def _retry_after_seconds(exc: Exception) -> float | None:
    resp = getattr(exc, "response", None)
    headers = getattr(resp, "headers", None)
    if headers is not None and hasattr(headers, "get"):
        raw = headers.get("Retry-After") or headers.get("retry-after")
        if raw is not None:
            try:
                val = float(str(raw).strip())
                if val > 0:
                    return val
            except ValueError:
                return None
    return None


def _write_failure(
    args: argparse.Namespace, status: str, message: str, code: int
) -> int:
    """Persist a machine-readable record of a *failed* attempt.

    The 2026-12-09 runs wrote nothing at all when ``submit_archive`` raised, so the
    upload attempt left no trace beyond one truncated annotation -- and a truncated
    annotation is not enough to tell a 429 from a validation failure. The full
    message (the three transports' errors) now lands in the result file.
    """
    result = {
        "competition": getattr(args, "competition", COMPETITION_SLUG),
        "archive": str(getattr(args, "zip", "")),
        "submitted": False,
        "status": status,
        "error": message[:4000],
        "checked_at_utc": _iso(_now_utc()),
    }
    out = getattr(args, "out", None)
    if out is not None:
        try:
            Path(out).parent.mkdir(parents=True, exist_ok=True)
            Path(out).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        except OSError as exc:  # never mask the original failure
            print(f"::warning::could not write {out}: {exc}", file=sys.stderr)
    return code


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Always-submit Kaggle uploader for a verified archive")
    p.add_argument("--zip", type=Path, required=True, help="submission.zip to upload")
    p.add_argument(
        "--summary",
        type=Path,
        default=None,
        help="Stage B verification_summary.json for this exact ZIP (required unless --dry-run)",
    )
    p.add_argument("--state", type=Path, default=Path("state/best_submission.json"))
    p.add_argument("--competition", default=COMPETITION_SLUG)
    p.add_argument("--description", default=None, help="Kaggle submission message")
    p.add_argument("--out", type=Path, default=None, help="Write result JSON here")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--ignore-quota", action="store_true")
    p.add_argument(
        "--quota-skip-exit-code",
        type=int,
        default=1,
        help=(
            "Exit status when the upload is skipped because today's quota is spent. "
            "Default 1 keeps the historical fail-loud behaviour; pass 0 for scheduled "
            "pipelines that should report 'nothing to do today' as a non-failure."
        ),
    )
    p.add_argument(
        "--allow-duplicate",
        action="store_true",
        help="Upload even when this exact archive SHA-256 is already in the history",
    )
    p.add_argument("--poll-timeout", type=float, default=2700.0)
    p.add_argument("--poll-interval", type=float, default=20.0)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    if not os.environ.get("KAGGLE_API_TOKEN", "").strip() and not args.dry_run:
        print("::error::KAGGLE_API_TOKEN is not set", file=sys.stderr)
        return 2
    try:
        result = with_rate_limit_backoff(
            lambda: submit_archive(
                zip_path=args.zip,
                summary_path=args.summary,
                state_path=args.state,
                competition=args.competition,
                description=args.description,
                dry_run=args.dry_run,
                ignore_quota=args.ignore_quota,
                allow_duplicate=args.allow_duplicate,
                poll_timeout_s=args.poll_timeout,
                poll_interval_s=args.poll_interval,
            ),
            log=lambda msg: print(f"::warning::{msg}", file=sys.stderr),
        )
    except ArenaSubmitError as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return _write_failure(args, "error", f"{type(exc).__name__}: {exc}", 1)
    except MissingTokenError as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return _write_failure(args, "error", f"{type(exc).__name__}: {exc}", 2)
    except Exception as exc:  # noqa: BLE001 - an unhandled traceback hides the cause
        print(
            f"::error::arena_submit failed: {type(exc).__name__}: {exc}",
            file=sys.stderr,
        )
        return _write_failure(args, "exception", f"{type(exc).__name__}: {exc}", 1)
    except SystemExit as exc:  # kaggle>=2.2 authenticate() calls exit(1)
        message = (
            "a dependency aborted the process via SystemExit"
            f"({getattr(exc, 'code', None)}); the Kaggle token could not be resolved"
        )
        print(f"::error::arena_submit failed: {message}", file=sys.stderr)
        return _write_failure(args, "system_exit", message, 1)
    text = json.dumps(result, indent=2)
    print(text)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    if result.get("status") == "skipped_quota":
        print(
            f"::warning::upload skipped: {result.get('error')} "
            "(the archive is verified and reusable; nothing was consumed)",
            file=sys.stderr,
        )
        return int(args.quota_skip_exit_code)
    if result.get("status") == "skipped_duplicate":
        # A duplicate is a *policy* refusal, not a failure: the archive is on the
        # board already and re-uploading it cannot change the score.  It is
        # reported as success so the caller records it and stops, instead of
        # treating a deliberate no-op as an infrastructure error (run 48324695279,
        # 2026-12-09: an already-scored archive was selected for upload).
        print(
            f"::notice::upload skipped: {result.get('error')}",
            file=sys.stderr,
        )
        return 0
    return 0 if result.get("submitted") or result.get("dry_run") else 1


if __name__ == "__main__":
    raise SystemExit(main())
