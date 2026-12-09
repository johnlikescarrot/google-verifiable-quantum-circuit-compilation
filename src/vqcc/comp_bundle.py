"""Shared guard for the competition bundle cached on GitHub Actions runners.

Why this module exists
----------------------
The bundle cache (``downloads/competition``) has a *static* key
(``competition-binaries-v1``) shared by 19 workflows.  Two failure modes were
observed on 2026-12-09 across three independent sessions:

1. **Truncation at cache-save time.**  A job that was cancelled or killed while
   writing the tree saved whatever bytes were on disk.  Because the cache key is
   static, that partial tree *is* the cache, and every later job restores it.
2. **A two-file completeness gate.**  The workflows restore the cache and then
   ask only "is ``kickmix.so`` and one verifier file present?".  A tree that
   passed that gate but was missing ``scoreinfra/reference.py`` or
   ``verify_submission_dqi.py`` was treated as complete, so the download was
   skipped and the verification step failed much later with an opaque error
   (``FileNotFoundError: verifier sources not present``, ``ModuleNotFoundError``).

This module is the single, testable answer to both: completeness is judged against
the full :data:`COMPETITION_ESSENTIAL_FILES` list, and the cache key is derived
from that state so a complete tree can never be shadowed by a partial one.

CLI (used by the workflows)::

    python -m vqcc.comp_bundle status            # -> status=complete|partial|absent
    python -m vqcc.comp_bundle key               # -> complete-v1-<hash> | partial-<run>
    python -m vqcc.comp_bundle save-key          # -> key for actions/cache/save
    python -m vqcc.comp_bundle assert            # exit 1 unless complete

Every sub-command is safe to run with the tree absent or partial.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Iterable, Sequence

from vqcc.kaggle_client import COMPETITION_ESSENTIAL_FILES

#: Root of the cached competition bundle, relative to the repository root.
BUNDLE_ROOT = Path("downloads/competition")

#: Prefix of the *complete* cache key.  Versioned independently of the file list
#: so an intentional change of :data:`COMPETITION_ESSENTIAL_FILES` never collides.
COMPLETE_KEY_PREFIX = "competition-bundle-complete-v2"

#: Prefix of the prefix-match restore key: GitHub Actions returns the most recent
#: cache whose key *starts with* this string.
RESTORE_PREFIX = "competition-bundle-complete-v2-"


def essential_paths(root: Path | str = BUNDLE_ROOT) -> list[Path]:
    """Absolute paths of every essential file under ``root``."""
    base = Path(root)
    return [base / rel for rel in COMPETITION_ESSENTIAL_FILES]


def missing_essentials(root: Path | str = BUNDLE_ROOT) -> list[str]:
    """Relative names of essential files that are absent or zero length."""
    base = Path(root)
    missing: list[str] = []
    for rel in COMPETITION_ESSENTIAL_FILES:
        path = base / rel
        try:
            if path.is_file() and path.stat().st_size > 0:
                continue
        except OSError:
            pass
        missing.append(rel)
    return missing


def status(root: Path | str = BUNDLE_ROOT) -> str:
    """``complete`` (all essentials), ``partial`` (tree exists), or ``absent``."""
    base = Path(root)
    if not base.exists():
        return "absent"
    return "complete" if not missing_essentials(base) else "partial"


def manifest_digest(root: Path | str = BUNDLE_ROOT) -> str:
    """Stable digest of the *contents* of the essential files.

    Used as the cache-key suffix so that a cache written by one run can only be
    restored by a run that wants exactly this bundle.  Hashing the bytes makes the
    key self-validating: a truncated file changes the digest, so a partial tree
    can never advertise itself as the complete key.
    """
    base = Path(root)
    digest = hashlib.sha256()
    for rel in COMPETITION_ESSENTIAL_FILES:
        digest.update(rel.encode("utf-8"))
        path = base / rel
        try:
            size = path.stat().st_size
        except OSError:
            digest.update(b"-")
            continue
        digest.update(str(size).encode("ascii"))
        h = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                h.update(chunk)
        digest.update(h.digest())
        digest.update(b"+")
    return digest.hexdigest()[:16]


def complete_key(root: Path | str = BUNDLE_ROOT) -> str:
    """Cache key to *save* under: only meaningful when :func:`status` is complete."""
    return f"{COMPLETE_KEY_PREFIX}-{manifest_digest(root)}"


def save_key(root: Path | str = BUNDLE_ROOT, run_id: str | None = None) -> str:
    """Key for ``actions/cache/save``.

    A complete tree saves under the content key (so later runs restore it); a
    partial tree saves only under a run-unique key, which no restore step asks
    for — it is kept purely as diagnostic evidence and cannot poison the cache.
    """
    state = status(root)
    if state == "complete":
        return complete_key(root)
    rid = run_id if run_id is not None else os.environ.get("GITHUB_RUN_ID", "local")
    attempt = os.environ.get("GITHUB_RUN_ATTEMPT", "1")
    return f"competition-bundle-partial-{rid}-{attempt}"


def summary(root: Path | str = BUNDLE_ROOT) -> dict:
    """JSON-able description of the bundle state (never contains token material)."""
    missing = missing_essentials(root)
    state = status(root)
    payload = {
        "root": str(root),
        "status": state,
        "essential_total": len(COMPETITION_ESSENTIAL_FILES),
        "essential_missing": missing,
        "complete_key": complete_key(root) if state == "complete" else None,
        "save_key": save_key(root),
        "present_files": sum(
            1 for rel in COMPETITION_ESSENTIAL_FILES if (Path(root) / rel).is_file()
        ),
    }
    return payload


def require_complete(root: Path | str = BUNDLE_ROOT) -> int:
    """Exit code for a workflow gate: 0 when complete, 1 otherwise."""
    missing = missing_essentials(root)
    if missing:
        print(
            f"::error::competition bundle incomplete: {len(missing)} of "
            f"{len(COMPETITION_ESSENTIAL_FILES)} essential files missing "
            f"({', '.join(missing[:6])}{'...' if len(missing) > 6 else ''})"
        )
        return 1
    print(f"competition bundle complete ({len(COMPETITION_ESSENTIAL_FILES)} files)")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("status", "key", "save-key", "assert", "json"))
    parser.add_argument("--root", default=str(BUNDLE_ROOT))
    args = parser.parse_args(argv)

    if args.command == "status":
        print(status(args.root))
        return 0
    if args.command == "key":
        print(complete_key(args.root))
        return 0
    if args.command == "save-key":
        key = save_key(args.root)
        print(key)
        gh_output = os.environ.get("GITHUB_OUTPUT")
        if gh_output:
            with open(gh_output, "a", encoding="utf-8") as handle:
                handle.write(f"key={key}\n")
                handle.write(f"status={status(args.root)}\n")
        return 0
    if args.command == "assert":
        return require_complete(args.root)
    print(json.dumps(summary(args.root), indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())


__all__ = [
    "BUNDLE_ROOT",
    "COMPLETE_KEY_PREFIX",
    "RESTORE_PREFIX",
    "complete_key",
    "essential_paths",
    "main",
    "manifest_digest",
    "missing_essentials",
    "require_complete",
    "save_key",
    "status",
    "summary",
]

_ = Iterable
_ = sys
