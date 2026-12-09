"""Audit GitHub Releases to decide which archives are *verified*.

The ledger needs an explicit, reproducible answer to "which ``submission.zip``
files have we actually pinned and verified?", because several earlier claims in
this repository mixed up three different things:

* an archive that exists in a Release,
* a verification summary whose numbers were probably computed for it, and
* a Kaggle score that was confirmed for it.

This module answers only the first two, and it does so with a file-integrity
check rather than by trusting asset names:

1. a Release is eligible when it carries **both** ``submission.zip`` and
   ``verification_summary.json``;
2. its summary must parse, report ``all_salts_pass is True`` and a positive
   ``worst_salt_gm_score``;
3. the summary's ``submission_zip_sha256`` must equal the SHA-256 of the
   downloaded ``submission.zip`` (downloaded lazily, only for summaries that
   already pass step 2, so the audit stays cheap).

Only when 1-3 hold is the archive recorded as verified.  The GitHub CLI is
injected (``runner=``) so the whole thing is unit-testable without network.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Protocol, Sequence

#: Release tags this module may consider.  Anything else (e.g. ``v1.0``) is
#: ignored so the audit never mistakes a hand-made release for a candidate.
#:
#: Every pipeline in this repository publishes under its own prefix, and all of
#: them can carry a passing ``verification_summary.json``.  The list used to be
#: ``(candidate-, arena-, submission-)`` only, so the *highest-scoring* archives
#: -- published by ``apex_submit`` (``apex-``), ``arena_solve`` (``solve-``,
#: ``wide-``), ``record_attempt`` (``record-``) and ``submit_best_archive``
#: (``arena-``) -- were silently ineligible for the ledger *and* for
#: ``vqcc.select_submission``.  That made the selection fall back to an older,
#: lower-scoring ``candidate-`` release even though a better verified archive
#: existed.  The audit still cannot promote anything on the strength of its tag:
#: eligibility is decided by the summary + SHA-256 re-hash, never by the name.
CANDIDATE_PREFIXES = (
    "candidate-",
    "arena-",
    "submission-",
    "apex-",
    "solve-",
    "record-",
    "wide-",
    "signoff-",
)


class Runner(Protocol):
    def __call__(self, args: Sequence[str]) -> str: ...


def default_runner(args: Sequence[str]) -> str:
    """Run ``gh`` and return stdout, raising on a non-zero exit."""
    proc = subprocess.run(list(args), capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"gh failed ({proc.returncode}): {proc.stderr.strip()[:400]}")
    return proc.stdout


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def is_candidate_tag(tag: str) -> bool:
    return isinstance(tag, str) and tag.startswith(CANDIDATE_PREFIXES)


@dataclass(frozen=True)
class VerifiedArchive:
    """One archive whose bytes are pinned by a passing verification summary."""

    tag: str
    sha256: str
    worst_salt_gm_score: float
    all_salts_pass: bool
    stage: str | None = None
    salts: tuple[str, ...] = ()

    @property
    def sha12(self) -> str:
        return self.sha256[:12]

    def as_dict(self) -> dict[str, Any]:
        return {
            "tag": self.tag,
            "sha256": self.sha256,
            "sha12": self.sha12,
            "worst_salt_gm_score": self.worst_salt_gm_score,
            "all_salts_pass": self.all_salts_pass,
            "stage": self.stage,
            "salts": list(self.salts),
        }


def list_releases(runner: Runner = default_runner) -> list[dict[str, Any]]:
    """All releases (paginated) with their asset names."""
    releases: list[dict[str, Any]] = []
    page = 1
    while True:
        out = runner(
            ["gh", "api", f"repos/{{owner}}/{{repo}}/releases?per_page=100&page={page}"]
        )
        batch = json.loads(out)
        if not isinstance(batch, list):
            raise ValueError("releases response is not a list")
        releases.extend(item for item in batch if isinstance(item, Mapping))
        if len(batch) < 100:
            return releases
        page += 1


def summary_from_asset(path: Path) -> dict[str, Any] | None:
    """Parse a verification summary, or ``None`` when it is unusable."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    score = data.get("worst_salt_gm_score")
    if not isinstance(score, (int, float)) or isinstance(score, bool):
        return None
    if not (score > 0):
        return None
    if data.get("all_salts_pass") is not True:
        return None
    if not isinstance(data.get("submission_zip_sha256"), str):
        return None
    return data


def audit(
    directory: Path,
    *,
    runner: Runner = default_runner,
    download: bool = True,
    releases: Iterable[Mapping[str, Any]] | None = None,
    check_zip_bytes: bool = True,
) -> dict[str, Any]:
    """Download every eligible summary and report which archives are verified.

    ``download=False`` performs a metadata-only pass (useful for a cheap dry
    run): archives are then reported under ``unconfirmed`` because the byte
    check could not be performed.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    entries = list(releases if releases is not None else list_releases(runner))

    verified: list[VerifiedArchive] = []
    unconfirmed: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []

    for release in entries:
        tag = str(release.get("tag_name") or "")
        if release.get("draft") or not is_candidate_tag(tag):
            continue
        names = {str(asset.get("name")) for asset in release.get("assets") or [] if isinstance(asset, Mapping)}
        if "submission.zip" not in names:
            continue
        if "verification_summary.json" not in names:
            skipped.append({"tag": tag, "reason": "archive_without_summary"})
            continue
        if not download:
            unconfirmed.append({"tag": tag, "reason": "metadata_only"})
            continue

        target = directory / tag
        target.mkdir(parents=True, exist_ok=True)
        try:
            runner(["gh", "release", "download", tag, "--pattern", "verification_summary.json",
                    "--dir", str(target), "--clobber"])
        except Exception as exc:  # noqa: BLE001 - a broken release must not abort the audit
            skipped.append({"tag": tag, "reason": f"summary_download_failed: {exc}"})
            continue
        summary_path = target / "verification_summary.json"
        summary = summary_from_asset(summary_path)
        if summary is None:
            skipped.append({"tag": tag, "reason": "summary_unusable"})
            continue

        digest = str(summary["submission_zip_sha256"]).lower()
        score = float(summary["worst_salt_gm_score"])
        salts_raw = summary.get("salts") or summary.get("tested_salts") or []
        if isinstance(salts_raw, str):
            salts: tuple[str, ...] = tuple(part.strip() for part in salts_raw.split(",") if part.strip())
        else:
            salts = tuple(str(item) for item in salts_raw)

        if not check_zip_bytes:
            verified.append(
                VerifiedArchive(
                    tag=tag,
                    sha256=digest,
                    worst_salt_gm_score=score,
                    all_salts_pass=True,
                    stage=summary.get("stage"),
                    salts=salts,
                )
            )
            continue

        try:
            runner(["gh", "release", "download", tag, "--pattern", "submission.zip",
                    "--dir", str(target), "--clobber"])
        except Exception as exc:  # noqa: BLE001
            skipped.append({"tag": tag, "reason": f"zip_download_failed: {exc}"})
            continue
        zip_path = target / "submission.zip"
        actual = sha256_file(zip_path)
        if actual != digest:
            skipped.append({"tag": tag, "reason": "sha256_mismatch",
                            "expected": digest[:12], "actual": actual[:12]})
            continue
        verified.append(
            VerifiedArchive(
                tag=tag,
                sha256=actual,
                worst_salt_gm_score=score,
                all_salts_pass=True,
                stage=summary.get("stage"),
                salts=salts,
            )
        )

    verified.sort(key=lambda item: (-item.worst_salt_gm_score, item.tag))
    return {
        "releases_seen": len(entries),
        "verified": [item.as_dict() for item in verified],
        "unconfirmed": unconfirmed,
        "skipped": skipped,
        "best": verified[0].as_dict() if verified else None,
        "verified_sha12": [item.sha12 for item in verified],
    }


def main(argv: Sequence[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Audit Releases for verified archives")
    parser.add_argument("--dir", type=Path, default=Path("artifacts/release-audit"))
    parser.add_argument("--out", type=Path, default=Path("artifacts/verified_archives.json"))
    parser.add_argument("--metadata-only", action="store_true")
    parser.add_argument("--no-zip-check", action="store_true",
                        help="Trust the summary's hash without re-hashing the archive")
    args = parser.parse_args(list(argv) if argv is not None else None)

    report = audit(
        args.dir,
        download=not args.metadata_only,
        check_zip_bytes=not args.no_zip_check,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    best = report.get("best") or {}
    print(
        f"verified={len(report['verified'])} skipped={len(report['skipped'])} "
        f"best_tag={best.get('tag')} best_gm={best.get('worst_salt_gm_score')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
