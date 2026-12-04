#!/usr/bin/env python3
"""Submit submission.zip to Kaggle competition and poll until official score is returned."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Dict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kaggle_auth import get_kaggle_api  # noqa: E402


COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", type=Path, default=Path("submission.zip"))
    parser.add_argument("--message", type=str, default="VQCC verified compilation submission")
    parser.add_argument("--poll-seconds", type=int, default=900)
    parser.add_argument("--report-out", type=Path, default=Path("/tmp/submission_report.json"))
    args = parser.parse_args()

    api, auth_info = get_kaggle_api()
    if api is None:
        print(f"ERROR: Not authenticated to Kaggle: {auth_info}", file=sys.stderr)
        return 1

    src = args.file.resolve()
    if not src.exists():
        print(f"ERROR: Submission file not found: {src}", file=sys.stderr)
        return 1

    # Ensure exact basename 'submission.zip' (Kaggle returns HTTP 400 for other basenames)
    stage_dir = Path("/tmp/kaggle_submit_stage")
    stage_dir.mkdir(parents=True, exist_ok=True)
    staged = stage_dir / "submission.zip"
    if src != staged:
        shutil.copy2(src, staged)

    print(f"Submitting {staged} ({staged.stat().st_size} bytes) to {COMPETITION_SLUG}...")
    resp = api.competition_submit(str(staged), args.message, COMPETITION_SLUG, quiet=False)
    resp_dict = resp.to_dict() if hasattr(resp, "to_dict") else {"message": str(resp)}
    print("Submit response:", json.dumps(resp_dict, indent=2, default=str))

    deadline = time.time() + args.poll_seconds
    latest_entry: Dict[str, Any] = {}
    while time.time() < deadline:
        time.sleep(15)
        subs = api.competition_submissions(COMPETITION_SLUG, page_size=5) or []
        if subs and subs[0] is not None:
            top = subs[0]
            latest_entry = top.to_dict() if hasattr(top, "to_dict") else {
                "ref": getattr(top, "ref", None),
                "description": getattr(top, "description", None),
                "status": str(getattr(top, "status", "")),
                "publicScore": getattr(top, "public_score", None),
                "errorDescription": getattr(top, "error_description", None),
            }
            status_str = str(latest_entry.get("status", "")).lower()
            pub_score = latest_entry.get("publicScore") or latest_entry.get("public_score")
            print(f"[poll] status={status_str} publicScore={pub_score}", flush=True)
            if "complete" in status_str or "error" in status_str:
                break

    report = {
        "submitted_file_size": staged.stat().st_size,
        "message": args.message,
        "submit_response": resp_dict,
        "latest_submission": latest_entry,
    }
    args.report_out.parent.mkdir(parents=True, exist_ok=True)
    args.report_out.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print("Final submission report:", json.dumps(report, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
