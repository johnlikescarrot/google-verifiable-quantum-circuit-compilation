"""Normalize the CI artifact layout and recover only the SHA-pinned build ZIP."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path


def _matches(path: Path, sha: str) -> bool:
    if not path.is_file():
        return False
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest() == sha


def resolve_build_archive(root: Path, run_id: str) -> Path:
    """Resolve the exact bytes for a build; never substitute a different archive."""
    if not re.fullmatch(r"[0-9]+", run_id):
        raise ValueError("Invalid source run ID")
    # upload-artifact roots a multi-directory upload at the least common ancestor.
    # Older/narrower uploads can instead put the summary directly at the root.
    summaries = [p for p in (root / "verification_summary.json",
                             root / "artifacts" / "verification_summary.json") if p.is_file()]
    if len(summaries) != 1:
        raise ValueError(f"Expected a single build verification summary, found {len(summaries)}")
    raw = summaries[0].read_bytes()
    sha = json.loads(raw).get("submission_zip_sha256")
    if not isinstance(sha, str) or not re.fullmatch(r"[a-f0-9]{64}", sha):
        raise ValueError("Build summary does not pin a SHA-256")
    archive = root / "submission.zip"
    if not _matches(archive, sha):
        archive.unlink(missing_ok=True)
        for tag in (f"candidate-{sha[:12]}", f"submission-{sha[:12]}", f"build-{run_id}"):
            with tempfile.TemporaryDirectory(dir=root) as temp:
                candidate = Path(temp) / archive.name
                result = subprocess.run(
                    ["gh", "release", "download", tag, "-p", archive.name, "-D", temp],
                    check=False,
                )
                if result.returncode == 0 and _matches(candidate, sha):
                    candidate.replace(archive)
                    break
        else:
            raise ValueError(f"No submission.zip matches the verification summary SHA-256 {sha}")
    (root / "verification_summary.json").write_bytes(raw)
    if summaries[0].parent != root:
        summaries[0].unlink()
    return archive


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--artifacts", default=Path("artifacts"), type=Path)
    args = parser.parse_args()
    try:
        archive = resolve_build_archive(args.artifacts, args.run_id)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"::error::{exc}\n")
    print(f"Verified build {args.run_id} archive: {archive}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
