#!/usr/bin/env python3
"""Submit `submission.zip` to Kaggle competition `google-verifiable-quantum-circuit-compilation`
and optionally poll submission status.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from kaggle_auth import get_kaggle_api  # noqa: E402

COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"
ARCHIVE_DIR = REPO_ROOT / "kaggle_archive"


def validate_submission_zip_structure(zip_path: Path) -> dict:
    if not zip_path.exists():
        raise FileNotFoundError(f"Submission file not found: {zip_path}")
    if zip_path.name != "submission.zip":
        raise ValueError(f"Kaggle requires file name 'submission.zip', got {zip_path.name}")

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = [n for n in zf.namelist() if not n.endswith("/")]

    has_invsqrt = any(n in ("invsqrt.kmb", "invsqrt.kmx") for n in names)
    has_dqi = any(n in ("dqi.kmb", "dqi.kmx") for n in names)
    has_npz = "dfthcsos/submission.npz" in names

    angle_indices = []
    for n in names:
        if n.startswith("dfthcsos/angle_k_") and (n.endswith(".kmb") or n.endswith(".kmx")):
            stem = Path(n).stem  # angle_k_<idx>
            idx_str = stem.replace("angle_k_", "", 1)
            if idx_str.isdigit():
                angle_indices.append(int(idx_str))
    angle_indices.sort()
    expected_indices = list(range(len(angle_indices)))

    if not has_invsqrt:
        raise ValueError("Missing invsqrt.kmb/.kmx at root of submission.zip")
    if not has_dqi:
        raise ValueError("Missing dqi.kmb/.kmx at root of submission.zip")
    if not has_npz:
        raise ValueError("Missing dfthcsos/submission.npz in submission.zip")
    if not angle_indices or angle_indices != expected_indices:
        raise ValueError(
            f"Invalid dfthcsos/angle_k_* numbering: got {angle_indices}, expected 0..n-1"
        )

    sha256 = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    return {
        "file": str(zip_path.name),
        "size_bytes": zip_path.stat().st_size,
        "sha256": sha256,
        "num_members": len(names),
        "num_angle_circuits": len(angle_indices),
        "members": sorted(names),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", default=str(REPO_ROOT / "submission.zip"))
    parser.add_argument("--message", default="VQCC verified optimized compilation")
    parser.add_argument("--poll-minutes", type=int, default=0)
    args = parser.parse_args()

    zip_path = Path(args.zip).resolve()
    struct_info = validate_submission_zip_structure(zip_path)
    print("[submit_kaggle] Validated submission.zip structure:", json.dumps(struct_info, indent=2))

    api, _ = get_kaggle_api(require_auth=True)
    resp = api.competition_submit(
        file_name=str(zip_path),
        message=args.message,
        competition=COMPETITION_SLUG,
        quiet=False,
    )
    resp_dict = resp.to_dict() if hasattr(resp, "to_dict") else {"response": str(resp)}
    print("[submit_kaggle] Submit response:", resp_dict)

    receipt = {
        "submitted_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "message": args.message,
        "structure": struct_info,
        "submit_response": resp_dict,
        "latest_submissions": [],
    }

    deadline = time.time() + max(0, args.poll_minutes) * 60
    while True:
        time.sleep(10)
        subs = api.competition_submissions(COMPETITION_SLUG) or []
        sub_rows = [s.to_dict() if hasattr(s, "to_dict") else str(s) for s in subs[:10] if s]
        receipt["latest_submissions"] = sub_rows
        if sub_rows:
            top = sub_rows[0]
            print("[submit_kaggle] Latest submission status:", top)
            status_str = str(top.get("status", "")).lower()
            if "complete" in status_str or "error" in status_str:
                break
        if time.time() >= deadline:
            break
        time.sleep(50)

    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    (ARCHIVE_DIR / "submission_receipt.json").write_text(
        json.dumps(receipt, indent=2, default=str), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
