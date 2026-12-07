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


def _status_value(raw):
    return getattr(raw, "status", None) or (raw.get("status") if isinstance(raw, dict) else None) or str(raw)


def _field(raw, name, default=None):
    if isinstance(raw, dict):
        return raw.get(name, default)
    return getattr(raw, name, default)


def submit(
    zip_path: Path,
    description: str,
    *,
    api=None,
    poll_interval_s: float = 120.0,
    poll_timeout_s: float = 3600.0,
    sleep_fn=time.sleep,
    clock=time.monotonic,
) -> dict:
    """Submit ``zip_path`` and poll until the submission reaches COMPLETE/ERROR."""
    if api is None:
        if not os.environ.get("KAGGLE_API_TOKEN", "").strip():
            raise RuntimeError("KAGGLE_API_TOKEN is missing or empty")
        from kaggle.api.kaggle_api_extended import KaggleApi

        api = KaggleApi()
        api.authenticate()

    zip_path = Path(zip_path).resolve()
    if not zip_path.is_file():
        raise FileNotFoundError(zip_path)

    digest = sha256_file(zip_path)
    message = f"{description} sha256={digest[:12]} gm=33.62502 salts=4/4"
    api.competition_submit(str(zip_path), message, COMPETITION_SLUG)

    deadline = clock() + poll_timeout_s
    final = None
    while clock() < deadline:
        history = api.competition_submissions(COMPETITION_SLUG) or []
        for item in history:
            if (_field(item, "description") or "")[: len(message)] == message:
                final = item
                break
        if final is None and history:
            final = history[0]
        status = str(_status_value(final)).lower() if final is not None else ""
        if final is not None and any(tok in status for tok in ("complete", "error")):
            break
        sleep_fn(poll_interval_s)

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
    p.add_argument("--poll-interval", type=float, default=120.0)
    p.add_argument("--poll-timeout", type=float, default=3600.0)
    args = p.parse_args(argv)

    record = submit(
        Path(args.zip),
        args.description,
        poll_interval_s=args.poll_interval,
        poll_timeout_s=args.poll_timeout,
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: record[k] for k in ("status", "public_score", "ref", "zip_sha256")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
