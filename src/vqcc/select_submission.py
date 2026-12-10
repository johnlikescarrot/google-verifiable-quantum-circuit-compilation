"""Select the highest fully verified archive before an unconditional upload.

Scores from different salt sets are estimates, not Kaggle leaderboard scores.
Only Stage-B summaries covering the exact required salt set are eligible.
Incomplete or corrupt releases are skipped, and a selected ZIP must match its
summary SHA-256 before it can replace the current local candidate.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from vqcc.submission_guard import VerificationSummary
from vqcc.verifier_runner import DEFAULT_SALTS


def verified_summary(path: Path, archive: Path | None = None) -> VerificationSummary:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("all_salts_pass") is not True:
        raise ValueError(f"{path}: verification did not pass all salts")
    tested_salts = data.get("salts_tested")
    if (
        data.get("stage") != "B"
        or not isinstance(tested_salts, list)
        or len(tested_salts) != len(DEFAULT_SALTS)
        or any(not isinstance(salt, str) for salt in tested_salts)
        or set(tested_salts) != set(DEFAULT_SALTS)
    ):
        raise ValueError(f"{path}: summary must cover all Stage B salts {list(DEFAULT_SALTS)!r}")
    digest = data.get("submission_zip_sha256")
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
        raise ValueError(f"{path}: missing or invalid submission SHA-256")
    summary = VerificationSummary.from_file(path, archive)
    if (not summary.all_salts_pass or not math.isfinite(summary.worst_salt_gm_score)
            or summary.worst_salt_gm_score <= 0):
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
    """Select the highest-score archive that passes the exact upload gate.

    A candidate must pass all four Stage-B salts and its ZIP must match the
    summary SHA-256. Incomplete or corrupt Releases are skipped; a tie keeps the
    built candidate. The selected Release ZIP is verified before local files are
    replaced, and a failed integrity check falls through to the next candidate.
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
        release_candidates: list[tuple[float, str, Path, VerificationSummary]] = []
        for release in releases.list():
            if release.get("draft"):
                continue
            names = {a.get("name") for a in release.get("assets", [])}
            if not {"submission.zip", "verification_summary.json"} <= names:
                continue
            tag = release.get("tag_name")
            if not isinstance(tag, str) or not tag:
                continue
            # Summary downloads are small. Keep each under a unique path while
            # the client downloads later candidates to the same temporary dir.
            try:
                release_summary = releases.download(tag, "verification_summary.json", directory)
                candidate = verified_summary(release_summary)
            except Exception as exc:  # one inaccessible release must not block selection
                print(f"Release {tag} is not eligible: {exc}")
                continue
            summary_copy = directory / f"summary-{len(release_candidates)}.json"
            shutil.copyfile(release_summary, summary_copy)
            release_candidates.append(
                (candidate.worst_salt_gm_score, tag, summary_copy, candidate)
            )

        for score, tag, selected_summary, candidate in sorted(
            release_candidates, key=lambda item: item[0], reverse=True
        ):
            if best is not None and score <= best[0]:
                break
            # Verify candidates in descending score order so a corrupt highest
            # Release cannot block a lower valid archive (or the built candidate).
            try:
                release_zip = releases.download(tag, "submission.zip", directory)
                verified_summary(selected_summary, release_zip)
            except Exception as exc:
                print(f"Release {tag} failed archive integrity checks: {exc}")
                continue
            shutil.copyfile(release_zip, archive)
            shutil.copyfile(selected_summary, summary_path)
            return {
                "source": tag,
                "worst_salt_gm_score": score,
                "submission_zip_sha256": candidate.submission_zip_sha256,
            }

        if best is None:
            raise ValueError("No fully verified submission archive is available")
        return {
            "source": "built",
            "worst_salt_gm_score": best[0],
            "submission_zip_sha256": best[2].submission_zip_sha256,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, default=Path("artifacts"))
    args = parser.parse_args()
    print(json.dumps(select_best(args.artifacts), indent=2))


if __name__ == "__main__":
    main()
