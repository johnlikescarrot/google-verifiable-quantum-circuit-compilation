"""Submit a previously verified ``submission.zip`` to Kaggle and record the outcome.

This is the explicit, human-initiated counterpart to ``vqcc.submission_guard``: the guard
refuses to spend a daily slot unless the archive is a strict monotonic improvement, whereas
this module submits a *named* archive on request (for example the round's verified frontier
portfolio) and records the leaderboard's answer in git.

Usage:
    KAGGLE_API_TOKEN=... PYTHONPATH=src python -m vqcc.submit_archive \
        --zip artifacts/submission.zip --description "verified frontier portfolio" \
        --out analysis/rounds/submission.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from vqcc import COMPETITION_SLUG


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _status_value(raw) -> str:
    """Return the submission status as a plain JSON-safe string.

    kaggle>=2.x returns a ``SubmissionStatus`` enum member, which is not JSON
    serializable and used to crash the write of the round record *after* the
    upload had already been accepted (run 47986089611, 2026-12-08):
    ``TypeError: Object of type SubmissionStatus is not JSON serializable``.
    """
    from vqcc.submission_guard import normalize_status

    value = getattr(raw, "status", None)
    if value is None and isinstance(raw, dict):
        value = raw.get("status")
    if value is None:
        value = raw
    # Round records under analysis/rounds/ use lowercase statuses, so keep that
    # convention while still collapsing enums to a plain string.
    return normalize_status(value).lower()


def _field(raw, name, default=None):
    if isinstance(raw, dict):
        return raw.get(name, default)
    return getattr(raw, name, default)


def _message_for(description: str, digest: str) -> str:
    # Kaggle truncates long messages; keep it short and stable so polling can match on it.
    return f"{description} sha256={digest[:12]}"[:255]


def _find_submission(history, message: str):
    for item in history or []:
        desc = _field(item, "description") or ""
        if desc[: len(message)] == message:
            return item
    return None


def poll(
    api,
    message: str,
    *,
    poll_interval_s: float = 120.0,
    poll_timeout_s: float = 3600.0,
    sleep_fn=time.sleep,
    clock=time.monotonic,
    max_errors: int = 6,
) -> object:
    """Poll submission history until ``message`` reaches COMPLETE/ERROR.

    Transient Kaggle API errors (429/5xx) are tolerated up to ``max_errors`` times; a
    submission is scored regardless, so a failed poll only weakens our bookkeeping.
    """
    deadline = clock() + poll_timeout_s
    final = None
    errors = 0
    while clock() < deadline:
        try:
            history = api.competition_submissions(COMPETITION_SLUG) or []
        except Exception:  # noqa: BLE001 - transient API/network failures
            errors += 1
            if errors >= max_errors:
                break
            sleep_fn(poll_interval_s)
            continue
        errors = 0
        match = _find_submission(history, message)
        if match is not None:
            final = match
            status = str(_status_value(final)).lower()
            if any(tok in status for tok in ("complete", "error")):
                break
        if final is None and history:
            final = history[0]
        sleep_fn(poll_interval_s)
    return final


def submit(
    zip_path: Path,
    description: str,
    *,
    api=None,
    poll_interval_s: float = 120.0,
    poll_timeout_s: float = 3600.0,
    sleep_fn=time.sleep,
    clock=time.monotonic,
    poll_after: bool = True,
) -> dict:
    """Submit ``zip_path`` and (optionally) poll until the submission is scored."""
    if api is None:
        if not os.environ.get("KAGGLE_API_TOKEN", "").strip():
            raise RuntimeError("KAGGLE_API_TOKEN is missing or empty")
        from vqcc.kaggle_auth import ensure_kaggle_credentials

        ensure_kaggle_credentials()
        from kaggle.api.kaggle_api_extended import KaggleApi

        api = KaggleApi()
        api.authenticate()

    zip_path = Path(zip_path).resolve()
    if not zip_path.is_file():
        raise FileNotFoundError(zip_path)

    digest = sha256_file(zip_path)
    message = _message_for(description, digest)
    api.competition_submit(str(zip_path), message, COMPETITION_SLUG)

    final = None
    if poll_after:
        final = poll(
            api,
            message,
            poll_interval_s=poll_interval_s,
            poll_timeout_s=poll_timeout_s,
            sleep_fn=sleep_fn,
            clock=clock,
        )

    record = {
        "submitted_at_utc": datetime.now(timezone.utc).isoformat(),
        "competition": COMPETITION_SLUG,
        "zip_path": str(zip_path),
        "zip_sha256": digest,
        "zip_bytes": zip_path.stat().st_size,
        "message": message,
        "status": _status_value(final) if final is not None else "unknown",
        "public_score": _field(final, "publicScore") if final is not None else None,
        "private_score": _field(final, "privateScore") if final is not None else None,
        "ref": _field(final, "ref") if final is not None else None,
        "error_description": _field(final, "errorDescription") if final is not None else None,
    }
    return record


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--zip", required=True, help="path to submission.zip")
    p.add_argument("--description", default="verified frontier portfolio")
    p.add_argument("--out", default="analysis/rounds/submission.json")
    p.add_argument("--record-only", action="store_true",
                   help="do not submit; only look up the latest submission and record it")
    p.add_argument("--poll-interval", type=float, default=120.0)
    p.add_argument("--poll-timeout", type=float, default=3600.0)
    args = p.parse_args(argv)

    if args.record_only:
        from vqcc.kaggle_auth import ensure_kaggle_credentials

        ensure_kaggle_credentials()
        from kaggle.api.kaggle_api_extended import KaggleApi

        api = KaggleApi()
        api.authenticate()
        history = api.competition_submissions(COMPETITION_SLUG) or []
        latest = history[0] if history else None
        record = {
            "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
            "competition": COMPETITION_SLUG,
            "mode": "record-only (no new submission)",
            "zip_sha256": sha256_file(Path(args.zip)) if Path(args.zip).is_file() else None,
            "status": _status_value(latest) if latest is not None else "unknown",
            "public_score": _field(latest, "publicScore") if latest is not None else None,
            "private_score": _field(latest, "privateScore") if latest is not None else None,
            "ref": _field(latest, "ref") if latest is not None else None,
            "description": _field(latest, "description") if latest is not None else None,
            "error_description": _field(latest, "errorDescription") if latest is not None else None,
        }
    else:
        record = submit(
            Path(args.zip),
            args.description,
            poll_interval_s=args.poll_interval,
            poll_timeout_s=args.poll_timeout,
        )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, default=str) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {k: record.get(k) for k in ("status", "public_score", "ref", "zip_sha256")},
            indent=2,
            default=str,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
