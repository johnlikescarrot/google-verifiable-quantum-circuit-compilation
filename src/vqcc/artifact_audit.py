"""Audit legacy Actions artifacts against the checked-in top-10 manifest.

This is a Kaggle-independent bridge for periods when the API token is revoked:
GitHub Actions can still download older artifacts, hash their bytes, and commit
compact coverage reports plus readable notebook/log/source evidence.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

TEXT_SUFFIXES = {".csv", ".ipynb", ".json", ".log", ".md", ".py", ".r", ".jl", ".tsv", ".txt", ".yaml", ".yml"}
MEDIA_SUFFIXES = {".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}


class ArtifactAuditError(RuntimeError):
    """Raised when an artifact or manifest cannot be audited."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _iter_files(root: Path) -> Iterable[Path]:
    for path in sorted(root.rglob("*")):
        if path.is_file():
            yield path


def _source_match(expected: str, artifact_path: Path) -> bool:
    expected_path = Path(expected)
    artifact = artifact_path.as_posix()
    if artifact.endswith(expected_path.as_posix()):
        return True
    # Artifacts often strip the leading downloads/top10 directory.  Require the
    # entry directory/name as well as the basename to avoid matching unrelated
    # notebooks that happen to share a generic name such as submission.npz.
    parts = expected_path.parts
    if len(parts) >= 2:
        tail = "/".join(parts[-2:])
        if artifact.endswith(tail):
            return True
    return False


def audit_artifact(root: Path | str, manifest_path: Path | str) -> dict[str, Any]:
    """Hash every artifact file and measure top-10 manifest coverage."""
    artifact_root = Path(root).resolve()
    manifest_file = Path(manifest_path)
    if not artifact_root.is_dir():
        raise ArtifactAuditError(f"artifact directory not found: {artifact_root}")
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    if not isinstance(manifest.get("entries"), list):
        raise ArtifactAuditError("manifest has no entries list")

    files: list[dict[str, Any]] = []
    by_hash: dict[str, list[str]] = {}
    size_by_hash: dict[str, int] = {}
    for path in _iter_files(artifact_root):
        rel = path.relative_to(artifact_root).as_posix()
        digest = sha256_file(path)
        record = {"path": rel, "name": path.name, "size_bytes": path.stat().st_size, "sha256": digest}
        files.append(record)
        by_hash.setdefault(digest, []).append(rel)
        size_by_hash[digest] = max(size_by_hash.get(digest, 0), int(record["size_bytes"]))

    entries: list[dict[str, Any]] = []
    total_expected = 0
    total_matched = 0
    all_complete = True
    for entry in manifest["entries"]:
        if not isinstance(entry, Mapping):
            continue
        output_records: list[dict[str, Any]] = []
        for item in entry.get("output_files") or []:
            if not isinstance(item, Mapping):
                continue
            digest = item.get("sha256")
            matches = by_hash.get(str(digest), []) if digest else []
            output_records.append(
                {
                    "name": item.get("name"),
                    "size_bytes": item.get("size_bytes"),
                    "sha256": digest,
                    "matched_paths": matches,
                    "matched": bool(matches),
                }
            )
        source_records: list[dict[str, Any]] = []
        for key in ("notebook_path", "metadata_path", "log_path"):
            expected = entry.get(key)
            if not isinstance(expected, str) or not expected:
                continue
            matches = [f["path"] for f in files if _source_match(expected, artifact_root / f["path"])]
            source_records.append({"kind": key, "expected_path": expected, "matched_paths": matches, "matched": bool(matches)})
        expected_outputs = len(output_records)
        matched_outputs = sum(1 for item in output_records if item["matched"])
        complete = matched_outputs == expected_outputs and all(item["matched"] for item in source_records)
        all_complete = all_complete and complete
        total_expected += expected_outputs
        total_matched += matched_outputs
        entries.append(
            {
                "rank": entry.get("rank"),
                "ref": entry.get("ref"),
                "claimed_score": entry.get("claimed_score"),
                "expected_outputs": expected_outputs,
                "matched_outputs": matched_outputs,
                "outputs": output_records,
                "sources": source_records,
                "complete": complete,
            }
        )

    readable = [
        record
        for record in files
        if Path(record["path"]).suffix.lower() in TEXT_SUFFIXES | MEDIA_SUFFIXES
        and int(record["size_bytes"]) <= 20 * 1024 * 1024
    ]
    return {
        "schema": 1,
        "artifact_root": str(artifact_root),
        "manifest_fetched_at_utc": manifest.get("fetched_at_utc"),
        "file_count": len(files),
        "total_bytes": sum(int(item["size_bytes"]) for item in files),
        "unique_file_count": len(by_hash),
        "unique_bytes": sum(size_by_hash.values()),
        "readable_file_count": len(readable),
        "expected_outputs": total_expected,
        "matched_outputs": total_matched,
        "coverage_complete": all_complete,
        "entries": entries,
        "files": files,
        "readable_files": readable,
    }


def copy_readable(
    audit: Mapping[str, Any],
    destination: Path | str,
    *,
    max_total_bytes: int = 200 * 1024 * 1024,
    max_files: int = 5000,
) -> int:
    """Copy readable evidence from an audited tree, preserving relative paths."""
    root = Path(str(audit["artifact_root"])).resolve()
    dest = Path(destination).resolve()
    copied = 0
    copied_bytes = 0
    for record in audit.get("readable_files", []):
        rel = Path(str(record["path"]))
        if rel.is_absolute() or ".." in rel.parts:
            raise ArtifactAuditError(f"unsafe artifact path: {rel}")
        size = int(record["size_bytes"])
        if copied >= max_files or copied_bytes + size > max_total_bytes:
            break
        source = root / rel
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        copied += 1
        copied_bytes += size
    return copied


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="Downloaded artifact directory")
    parser.add_argument("--manifest", type=Path, default=Path("analysis/top10_manifest.json"))
    parser.add_argument("--out", type=Path, required=True, help="Coverage report JSON")
    parser.add_argument("--readable-dir", type=Path, default=None, help="Optional readable evidence destination")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    report = audit_artifact(args.root, args.manifest)
    if args.readable_dir is not None:
        report["readable_copied"] = copy_readable(report, args.readable_dir)
        report["readable_copy_truncated"] = int(report["readable_copied"]) < int(report["readable_file_count"])
    _write_json(args.out, report)
    print(
        f"files={report['file_count']} bytes={report['total_bytes']} "
        f"outputs={report['matched_outputs']}/{report['expected_outputs']} "
        f"complete={report['coverage_complete']}"
    )
    return 0 if report["coverage_complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
