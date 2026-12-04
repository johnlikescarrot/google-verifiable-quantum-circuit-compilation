#!/usr/bin/env python3
"""Validates submission.zip, submits it to Kaggle competition
google-verifiable-quantum-circuit-compilation, polls until evaluation completes,
and writes materials/latest_submission_status.json."""

from __future__ import annotations

import json
import os
import sys
import time
import zipfile
from pathlib import Path

from fetch_kaggle_materials import COMPETITION, setup_kaggle_auth


def validate_submission_zip(zip_path: Path) -> dict:
    if not zip_path.exists():
        raise FileNotFoundError(f"{zip_path} does not exist")
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
    has_invsqrt = ("invsqrt.kmb" in names) or ("invsqrt.kmx" in names)
    has_dqi = ("dqi.kmb" in names) or ("dqi.kmx" in names)
    has_npz = "dfthcsos/submission.npz" in names
    angle_files = sorted(
        n for n in names
        if n.startswith("dfthcsos/angle_k_") and (n.endswith(".kmb") or n.endswith(".kmx"))
    )
    if not (has_invsqrt and has_dqi and has_npz and angle_files):
        raise ValueError(
            f"Invalid submission.zip structure! has_invsqrt={has_invsqrt}, "
            f"has_dqi={has_dqi}, has_npz={has_npz}, angle_count={len(angle_files)}, names={sorted(names)}"
        )
    return {
        "zip_size_bytes": zip_path.stat().st_size,
        "file_count": len(names),
        "angle_circuit_count": len(angle_files),
        "members": sorted(names),
    }


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    zip_path = Path(os.environ.get("SUBMISSION_PATH", str(repo_root / "submission.zip")))
    message = os.environ.get("SUBMISSION_MESSAGE", "Optimized verifiable quantum circuit compilation submission")

    validation = validate_submission_zip(zip_path)
    print(f"[submit] Validated {zip_path}: {validation['zip_size_bytes']} bytes, {validation['angle_circuit_count']} angle circuits")

    setup_kaggle_auth()
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()

    before_subs = api.competition_submissions(COMPETITION) or []
    before_refs = {getattr(s, "ref", None) for s in before_subs if s is not None}

    print(f"[submit] Uploading {zip_path} to {COMPETITION} ...")
    resp = api.competition_submit(str(zip_path), message=message, competition=COMPETITION, quiet=False)
    print(f"[submit] Submit response: {resp}")

    # Poll for up to 30 minutes for scoring completion
    deadline = time.time() + 1800
    latest_record = None
    while time.time() < deadline:
        time.sleep(15)
        subs = api.competition_submissions(COMPETITION) or []
        if not subs:
            continue
        # Pick newest submission (or one not in before_refs)
        target = None
        for s in subs:
            if s is not None and getattr(s, "ref", None) not in before_refs:
                target = s
                break
        if target is None:
            target = subs[0]

        status_str = str(getattr(target, "status", ""))
        pub_score = getattr(target, "public_score", None)
        latest_record = {
            "ref": getattr(target, "ref", None),
            "date": str(getattr(target, "date", "")),
            "description": getattr(target, "description", None),
            "status": status_str,
            "public_score": pub_score,
            "error_description": getattr(target, "error_description", None),
            "validation": validation,
        }
        print(f"[submit] Poll: ref={latest_record['ref']} status={status_str} public_score={pub_score}")
        low = status_str.lower()
        if "complete" in low or "error" in low:
            break

    out_dir = repo_root / "materials"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "latest_submission_status.json"
    out_path.write_text(json.dumps(latest_record, indent=2), encoding="utf-8")
    print(f"[submit] Final status written to {out_path}: {json.dumps(latest_record, indent=2)}")

    if latest_record and "error" in str(latest_record.get("status", "")).lower():
        sys.exit(1)


if __name__ == "__main__":
    main()
