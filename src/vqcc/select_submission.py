"""Select the highest locally verified archive before an unconditional upload.

Scores from different salt sets are estimates, not Kaggle leaderboard scores.
Every release containing a submission must provide a readable verification summary;
fail closed if its score cannot be determined rather than silently selecting a
possibly inferior archive. The chosen archive is checked against its summary.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from vqcc.submission_guard import VerificationSummary


def verified_summary(path: Path, archive: Path | None = None) -> VerificationSummary:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("all_salts_pass") is not True:
        raise ValueError(f"{path}: verification did not pass all salts")
    digest = data.get("submission_zip_sha256")
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
        raise ValueError(f"{path}: missing or invalid submission SHA-256")
    summary = VerificationSummary.from_file(path, archive)
    if not summary.all_salts_pass or summary.worst_salt_gm_score <= 0:
        raise ValueError(f"{path}: invalid verification results")
    return summary


class GitHubReleases:
    def list(self) -> list[dict[str, Any]]:
        releases: list[dict[str, Any]] = []
        page = 1
        while True:
            output = subprocess.check_output(
                ["gh", "api", f"repos/{{owner}}/{{repo}}/releases?per_page=100&page={page}"],
                text=True,
            )
            batch = json.loads(output)
            if not isinstance(batch, list):
                raise ValueError("GitHub releases response is not a list")
            releases.extend(batch)
            if len(batch) < 100:
                return releases
            page += 1

    def download(self, tag: str, asset: str, directory: Path) -> Path:
        subprocess.run(
            ["gh", "release", "download", tag, "--pattern", asset, "--dir", str(directory), "--clobber"],
            check=True,
        )
        result = directory / asset
        if not result.is_file():
            raise RuntimeError(f"{tag}: missing downloaded {asset}")
        return result


def select_best(artifacts: Path, releases: Any | None = None) -> dict[str, Any]:
    """Rank the built candidate and all non-draft releases by verified worst-salt GM.

    Verify both hash and byte size before replacing any local files. A tie keeps
    the already-built candidate. Failure to inspect a release aborts selection.
    """
    releases = releases or GitHubReleases()
    artifacts.mkdir(parents=True, exist_ok=True)
    archive = artifacts / "submission.zip"
    summary_path = artifacts / "verification_summary.json"
    best: tuple[float, str | None, VerificationSummary] | None = None
    if archive.is_file() and summary_path.is_file():
        try:
            local = verified_summary(summary_path, archive)
            best = (local.worst_salt_gm_score, None, local)
        except Exception as exc:
            print(f"Built candidate not eligible: {exc}")

    with tempfile.TemporaryDirectory(prefix="vqcc-select-") as tmp:
        directory = Path(tmp)
        for release in releases.list():
            if release.get("draft"):
                continue
            names = {a.get("name") for a in release.get("assets", [])}
            if "submission.zip" not in names:
                continue
            tag = release["tag_name"]
            if "verification_summary.json" not in names:
                raise ValueError(f"{tag}: archive exists without verification summary")
            # Every archive's summary must be readable to establish the maximum.
            release_summary = releases.download(tag, "verification_summary.json", directory)
            candidate = verified_summary(release_summary)
            if best is None or candidate.worst_salt_gm_score > best[0]:
                # Save the matching summary, since the next download overwrites it.
                selected_summary = directory / "selected-summary.json"
                shutil.copyfile(release_summary, selected_summary)
                best = (candidate.worst_salt_gm_score, tag, candidate)
        if best is None:
            raise ValueError("No verified submission archive is available")
        score, tag, candidate = best
        if tag is not None:
            release_zip = releases.download(tag, "submission.zip", directory)
            selected_summary = directory / "selected-summary.json"
            verified_summary(selected_summary, release_zip)
            # Do not touch the built candidate until the selected release is verified.
            shutil.copyfile(release_zip, archive)
            shutil.copyfile(selected_summary, summary_path)
        return {"source": tag or "built", "worst_salt_gm_score": score,
                "submission_zip_sha256": candidate.submission_zip_sha256}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, default=Path("artifacts"))
    args = parser.parse_args()
    print(json.dumps(select_best(args.artifacts), indent=2))


if __name__ == "__main__":
    main()
