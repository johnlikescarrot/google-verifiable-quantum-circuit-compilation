"""Restore the competition verifier tree without depending on a healthy Kaggle API.

Problem this solves
-------------------
``KaggleClient.download_competition_essentials`` needs 18 files from
``CompetitionApiService/DownloadDataFile``.  The repository's single
``KAGGLE_API_TOKEN`` is shared by every concurrent session, so one of those 18
requests reliably comes back **HTTP 429**; the call then raises and the whole
solver run is skipped (observed on 2026-12-09 in runs 48322231261, 48322958997
and 48323567403, each with the same 15 missing verifier modules).

The 61 MB ``competition-binaries-v1`` cache already carries the two large
members (``kickmix/kickmix.so`` and ``verifiers/dfthcsos/FeMoCo76o113e.fcidump``),
and the GitHub Release ``verifier-bundle`` carries the 15 small verifier modules
as ``verifier-bundle.tar.gz`` (34 KB).  Between the two, the bundle can be
completed with **zero** Kaggle requests.

Strategy (each layer only runs for what is still missing)
---------------------------------------------------------
1. inventory ``downloads/competition`` against ``COMPETITION_ESSENTIAL_FILES``;
2. if anything is missing, try Kaggle (bounded, best effort);
3. for whatever Kaggle still failed to deliver, extract ``verifier-bundle.tar.gz``
   from the Release and place each member at its canonical path;
4. report precisely what remains missing and exit non-zero only if the bundle is
   still incomplete, so a partial tree is never cached.

Nothing here fabricates a verifier: every placed file comes either from Kaggle or
from a tamper-evident Release asset built from the official sources.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from typing import Iterable, Sequence

from vqcc.kaggle_client import COMPETITION_ESSENTIAL_FILES

DEFAULT_RELEASE_TAG = "verifier-bundle"
DEFAULT_ASSET = "verifier-bundle.tar.gz"


def missing_members(root: Path, names: Sequence[str] = COMPETITION_ESSENTIAL_FILES) -> list[str]:
    """Return the essential members that are absent or zero-length under ``root``."""
    out: list[str] = []
    for name in names:
        path = root / name
        if not path.is_file() or path.stat().st_size == 0:
            out.append(name)
    return out


def _try_kaggle(root: Path, names: Sequence[str], *, deadline_s: float = 0.0) -> list[str]:
    """Attempt the missing members through the Kaggle API. Returns still-missing.

    ``root`` is the ``.../competition`` directory itself. ``download_competition_essentials``
    appends ``competition/`` to its ``output_dir``, so the *parent* must be passed as
    an absolute path -- passing a relative one re-resolves it against ``work_dir`` and
    writes to ``<work_dir>/downloads/competition`` instead (the bug that made an
    earlier version of this module "download" into a directory nobody read).

    The Kaggle quota is shared with every concurrent session, so one attempt in a
    3-minute window is usually a 429. ``deadline_s`` keeps retrying the *remaining*
    files until the budget is spent; each successful file is already on disk and is
    skipped on the next pass, so progress accumulates rather than restarting.
    """
    import time

    start = time.monotonic()
    sleep_s = 20.0
    remaining = list(names)
    while remaining:
        try:
            from vqcc.kaggle_client import KaggleClient

            client = KaggleClient(work_dir=str(root.parent.parent))
            client.download_competition_essentials(
                output_dir=str(root.parent.resolve()), names=tuple(remaining)
            )
        except BaseException as exc:  # noqa: BLE001 - any API failure (incl. SystemExit) falls through
            print(f"kaggle essentials attempt failed: {type(exc).__name__}: {str(exc)[:300]}")
        remaining = missing_members(root, remaining)
        if not remaining:
            break
        if time.monotonic() - start + sleep_s > deadline_s:
            break
        print(f"kaggle: {len(remaining)} file(s) still missing; retrying in {sleep_s:.0f}s")
        time.sleep(sleep_s)
        sleep_s = min(sleep_s * 1.5, 120.0)
        remaining = missing_members(root, remaining)
    return remaining


def _download_release_asset(tag: str, asset: str, dest_dir: Path, repo: str | None) -> Path | None:
    """Download a Release asset with the ``gh`` CLI (present on every runner)."""
    if shutil.which("gh") is None:
        print("gh CLI not available; cannot fetch the verifier bundle")
        return None
    dest_dir.mkdir(parents=True, exist_ok=True)
    cmd = ["gh", "release", "download", tag, "-p", asset, "-D", str(dest_dir)]
    if repo:
        cmd.extend(["-R", repo])
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or "").strip() or (exc.stdout or "").strip()
        print(f"gh release download failed rc={exc.returncode}: {detail[:800]}")
        return None
    path = dest_dir / asset
    return path if path.is_file() and path.stat().st_size > 0 else None


def _index_members(tar_path: Path) -> dict[str, str]:
    """Map canonical member name -> tar member path.

    The bundle was built from the competition tree, so members may appear as
    ``verifiers/...``, ``./verifiers/...`` or nested inside a wrapper directory.
    Index by the *suffix* that matters: the member name itself.
    """
    index: dict[str, str] = {}
    with tarfile.open(tar_path, "r:*") as tar:
        for member in tar.getmembers():
            if not member.isfile():
                continue
            normalised = member.name.replace("\\", "/")
            while normalised.startswith("./"):
                normalised = normalised[2:]
            parts = [p for p in normalised.split("/") if p]
            for wanted in COMPETITION_ESSENTIAL_FILES:
                if normalised == wanted or normalised.endswith("/" + wanted):
                    index.setdefault(wanted, member.name)
                    continue
                # A bundle that flattened or re-rooted the tree still keeps the
                # tail of each path (e.g. ``dfthcsos/verify.py`` or just
                # ``verify.py``); accept a suffix match on path components.
                want_parts = wanted.split("/")
                if len(parts) >= len(want_parts) and parts[-len(want_parts):] == want_parts:
                    index.setdefault(wanted, member.name)
                elif len(parts) >= 1 and parts[-1] == want_parts[-1] and want_parts[-1] not in {
                    "__init__.py",
                }:
                    # last resort for uniquely-named leaves such as verify.py
                    if sum(1 for w in COMPETITION_ESSENTIAL_FILES if w.endswith("/" + parts[-1])) == 1:
                        index.setdefault(wanted, member.name)
    return index


def describe_bundle(tar_path: Path, limit: int = 60) -> dict[str, object]:
    """Describe what a bundle actually contains, for evidence when nothing matches."""
    try:
        with tarfile.open(tar_path, "r:*") as tar:
            files = [m.name for m in tar.getmembers() if m.isfile()]
    except Exception as exc:  # noqa: BLE001 - a broken bundle is the finding
        return {"readable": False, "error": f"{type(exc).__name__}: {exc}"}
    index = _index_members(tar_path)
    return {
        "readable": True,
        "file_count": len(files),
        "files_sample": files[:limit],
        "matched": sorted(index),
    }


def extract_members(tar_path: Path, root: Path, wanted: Iterable[str]) -> list[str]:
    """Extract only ``wanted`` members from the bundle into ``root``. Returns placed names."""
    wanted = set(wanted)
    if not wanted:
        return []
    index = _index_members(tar_path)
    placed: list[str] = []
    with tarfile.open(tar_path, "r:*") as tar:
        for name in sorted(wanted):
            member_name = index.get(name)
            if member_name is None:
                continue
            handle = tar.extractfile(tar.getmember(member_name))
            if handle is None:  # directory or unreadable member
                continue
            # Stream the bytes to the canonical target: no extraction path is
            # taken from the archive, so a hostile bundle cannot escape `root`.
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with handle, open(target, "wb") as dst:
                shutil.copyfileobj(handle, dst)
            placed.append(name)
    return placed


def restore(
    root: Path,
    *,
    release_tag: str = DEFAULT_RELEASE_TAG,
    asset: str = DEFAULT_ASSET,
    repo: str | None = None,
    use_kaggle: bool = True,
    prefer_release: bool = True,
    kaggle_seconds: float = 0.0,
    asset_dir: Path | None = None,
) -> dict[str, object]:
    """Make ``root`` contain every essential competition file if at all possible."""
    report: dict[str, object] = {"root": str(root), "layers": []}

    missing = missing_members(root)
    report["missing_initial"] = list(missing)
    if not missing:
        report["complete"] = True
        report["action"] = "already_complete"
        return report

    bundle = (asset_dir or Path(tempfile.mkdtemp(prefix="vbundle-"))) / asset

    def _release_layer() -> None:
        nonlocal missing
        if not missing:
            return
        fetched = _download_release_asset(release_tag, asset, bundle.parent, repo)
        if fetched is None:
            report["layers"].append({"layer": "release_bundle", "placed": [], "note": "unavailable"})
            return
        placed = extract_members(fetched, root, missing)
        layer: dict[str, object] = {"layer": "release_bundle", "placed": placed}
        if not placed:
            # Nothing matched: the bundle's own inventory is the evidence.
            layer["bundle"] = describe_bundle(fetched)
        report["layers"].append(layer)
        missing = missing_members(root)

    def _kaggle_layer() -> None:
        nonlocal missing
        if not missing or not use_kaggle:
            return
        missing = _try_kaggle(root, missing, deadline_s=kaggle_seconds)
        report["layers"].append({"layer": "kaggle", "missing_after": list(missing)})

    # The Release asset is 34 KB and needs no Kaggle quota, so take it first and
    # leave Kaggle only the two large members (kickmix.so, the FCIDUMP) that the
    # bundle deliberately omits.
    if prefer_release:
        _release_layer()
        _kaggle_layer()
    else:
        _kaggle_layer()
        _release_layer()

    report["missing_final"] = list(missing)
    report["complete"] = not missing
    return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="downloads/competition", help="competition tree root")
    parser.add_argument("--release-tag", default=DEFAULT_RELEASE_TAG)
    parser.add_argument("--asset", default=DEFAULT_ASSET)
    parser.add_argument("--repo", default=None, help="owner/repo for gh release download")
    parser.add_argument("--no-kaggle", action="store_true", help="skip the Kaggle layer entirely")
    parser.add_argument(
        "--kaggle-seconds",
        type=float,
        default=0.0,
        help="keep retrying the Kaggle layer for this long (0 = a single attempt)",
    )
    parser.add_argument(
        "--kaggle-first",
        action="store_true",
        help="try Kaggle before the Release bundle (default: Release first, it is free)",
    )
    parser.add_argument("--out", default=None, help="write the JSON report here")
    args = parser.parse_args(argv)

    out = Path(args.out) if args.out else None

    def _write(payload: str) -> None:
        if out is None:
            return
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload, encoding="utf-8")

    # Pre-write the inventory: if the interpreter dies (SystemExit, OOM, signal)
    # the evidence of what was missing is still on disk.
    _write(
        json.dumps(
            {"root": args.root, "stage": "pre", "missing_initial": missing_members(Path(args.root))},
            indent=2,
        )
        + "\n"
    )

    try:
        report = restore(
            Path(args.root),
            release_tag=args.release_tag,
            asset=args.asset,
            repo=args.repo,
            use_kaggle=not args.no_kaggle,
            prefer_release=not args.kaggle_first,
            kaggle_seconds=args.kaggle_seconds,
        )
    except BaseException as exc:  # noqa: BLE001 - the report must survive any failure
        # A crash here is exactly the information the next reader needs, and the
        # runner log is often unreachable: never let the traceback be the only
        # record. Fail closed, but leave the evidence in the report file.
        import traceback

        report = {
            "root": args.root,
            "complete": False,
            "action": "restore_raised",
            "error": f"{type(exc).__name__}: {exc}",
            "traceback": traceback.format_exc()[-4000:],
            "missing_final": missing_members(Path(args.root)),
        }
    payload = json.dumps(report, indent=2)
    _write(payload + "\n")
    print(payload)
    if not report["complete"]:
        print(f"::error::competition bundle still incomplete: {report['missing_final']}")
        return 1
    print(f"::notice::competition bundle complete ({len(COMPETITION_ESSENTIAL_FILES)} essentials)")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
