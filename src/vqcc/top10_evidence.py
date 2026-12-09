"""Build a complete, content-addressed evidence pack for Kaggle top-code entries.

The ordinary ``top10-bundle`` is intentionally capped at 440 MiB so it can be
restored quickly by the optimizer.  That makes it unsuitable as an audit record:
large DQI circuits and some raw outputs are omitted.  This module preserves the
complete download instead, without committing multi-gigabyte binaries to Git.

The staged layout is::

    manifest.json                 # global entry -> blob mapping
    blobs/<sha256>/<filename>     # each distinct downloaded file exactly once
    entries/<rank>_<owner>__<slug>/
        FILES.json                # every file belonging to this entry
        text/                     # readable notebooks, logs, metadata, receipts
        media/                    # small non-text outputs such as dashboards
    supporting/                  # readable competition/auxiliary text and media
    RESTORE.md

Unpacked submission members are inventoried and tied to their containing raw
``submission.zip``.  They are not copied a second time: the ZIP plus the member
hash is a complete, lossless representation of the unpacked tree.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

TEXT_SUFFIXES = {
    ".csv",
    ".ipynb",
    ".json",
    ".log",
    ".md",
    ".py",
    ".r",
    ".jl",
    ".tsv",
    ".txt",
    ".yaml",
    ".yml",
}
MEDIA_SUFFIXES = {".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}
SOURCE_ROLES = ("notebook", "metadata", "log", "output")


def sha256_file(path: Path) -> str:
    """Return a streaming SHA-256 digest for *path*."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_manifest(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
        raise ValueError(f"{path}: expected an object with an entries list")
    return data


def _safe_name(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._")
    return cleaned or "item"


def _entry_name(entry: Mapping[str, Any]) -> str:
    rank = int(entry.get("rank") or 0)
    ref = _safe_name(str(entry.get("ref") or "unknown").replace("/", "__"))
    return f"{rank:02d}_{ref}"


def _resolve_under(root: Path, relative: str | Path) -> Path:
    path = Path(relative)
    resolved = (path if path.is_absolute() else root / path).resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"path escapes workspace root: {relative}") from exc
    return resolved


def _entry_root(root: Path, entry: Mapping[str, Any]) -> Path | None:
    """Infer ``downloads/top10/<entry-dir>`` from any recorded entry path."""
    for key in ("notebook_path", "metadata_path", "log_path"):
        rel = entry.get(key)
        if isinstance(rel, str):
            path = _resolve_under(root, rel)
            if path.exists():
                return path.parent
    for item in entry.get("output_files") or []:
        rel = item.get("local_path") if isinstance(item, Mapping) else None
        if not isinstance(rel, str):
            continue
        path = _resolve_under(root, rel)
        parts = path.relative_to(root).parts
        if len(parts) >= 3 and parts[:2] == ("downloads", "top10"):
            return root.joinpath(*parts[:3])
    return None


def _source_files(entry: Mapping[str, Any]) -> list[tuple[str, str]]:
    files: list[tuple[str, str]] = []
    for key, role in (
        ("notebook_path", "notebook"),
        ("metadata_path", "metadata"),
        ("log_path", "log"),
    ):
        rel = entry.get(key)
        if isinstance(rel, str) and rel:
            files.append((role, rel))
    for item in entry.get("output_files") or []:
        if not isinstance(item, Mapping):
            continue
        rel = item.get("local_path")
        if isinstance(rel, str) and rel:
            files.append(("output", rel))
    return files


def _relative(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def _file_record(root: Path, path: Path, *, role: str) -> dict[str, Any]:
    stat = path.stat()
    return {
        "role": role,
        "path": _relative(path, root),
        "name": path.name,
        "size_bytes": stat.st_size,
        "sha256": sha256_file(path),
    }


def build_inventory(work_dir: Path | str, manifest_path: Path | str) -> dict[str, Any]:
    """Inventory every file downloaded for every manifest entry.

    The returned document is JSON-serialisable and contains no absolute paths.
    Missing files are retained as explicit records so a partial harvest cannot
    masquerade as a complete one.
    """
    root = Path(work_dir).resolve()
    manifest_file = Path(manifest_path)
    if not manifest_file.is_absolute():
        manifest_file = root / manifest_file
    manifest = _load_manifest(manifest_file)

    entries: list[dict[str, Any]] = []
    all_records: list[dict[str, Any]] = []
    all_seen_paths: set[Path] = set()
    for entry in manifest["entries"]:
        if not isinstance(entry, Mapping):
            continue
        entry_name = _entry_name(entry)
        source_paths = {rel for _role, rel in _source_files(entry)}
        records: list[dict[str, Any]] = []
        seen: set[Path] = set()

        for role, rel in _source_files(entry):
            path = _resolve_under(root, rel)
            if path in seen:
                continue
            seen.add(path)
            all_seen_paths.add(path)
            if not path.is_file():
                records.append(
                    {
                        "role": role,
                        "path": Path(rel).as_posix(),
                        "name": path.name,
                        "status": "missing",
                    }
                )
                continue
            record = _file_record(root, path, role=role)
            record["status"] = "ok"
            records.append(record)

        entry_root = _entry_root(root, entry)
        if entry_root is not None and entry_root.is_dir():
            raw_zip = entry_root / "output" / "submission.zip"
            zip_members: dict[str, zipfile.ZipInfo] = {}
            if raw_zip.is_file():
                try:
                    with zipfile.ZipFile(raw_zip) as archive:
                        zip_members = {info.filename: info for info in archive.infolist()}
                except zipfile.BadZipFile:
                    zip_members = {}
            for path in sorted(entry_root.rglob("*")):
                if not path.is_file() or path in seen:
                    continue
                rel = path.relative_to(root)
                parts = rel.parts
                if "_unpacked" in parts:
                    role = "unpacked_submission"
                elif path == raw_zip:
                    role = "raw_submission_zip"
                else:
                    role = "other"
                record = _file_record(root, path, role=role)
                record["status"] = "ok"
                if role == "unpacked_submission" and raw_zip.is_file():
                    try:
                        member = path.relative_to(raw_zip.parent / "_unpacked" / "submission")
                    except ValueError:
                        member = None
                    if member is not None:
                        record["container"] = _relative(raw_zip, root)
                        record["member"] = member.as_posix()
                        info = zip_members.get(member.as_posix())
                        if info is not None:
                            record["container_member_size"] = info.file_size
                            record["container_member_crc32"] = f"{info.CRC:08x}"
                records.append(record)
                seen.add(path)
                all_seen_paths.add(path)

        for record in records:
            record["entry"] = entry_name
        records.sort(key=lambda item: (item.get("role", ""), item.get("path", "")))
        entries.append(
            {
                "rank": entry.get("rank"),
                "ref": entry.get("ref"),
                "title": entry.get("title"),
                "claimed_score": entry.get("claimed_score"),
                "output_status": entry.get("output_status"),
                "output_error": entry.get("output_error"),
                "entry_root": _relative(entry_root, root) if entry_root else None,
                "files": records,
            }
        )
        all_records.extend(records)

    # Preserve competition inputs and every downloaded auxiliary dataset/kernel
    # file as first-class evidence.  The ten entry mappings above remain the
    # primary audit unit; this section makes the "related files" claim explicit
    # instead of silently dropping multi-gigabyte supporting sources.
    supporting_expected: dict[Path, str] = {}
    for item in manifest.get("competition_files") or []:
        if not isinstance(item, Mapping):
            continue
        rel = item.get("local_path")
        if isinstance(rel, str) and rel:
            supporting_expected[_resolve_under(root, rel)] = "competition_input"
    auxiliary = manifest.get("auxiliary_sources") or {}
    for kind, role in (("datasets", "auxiliary_dataset"), ("kernels", "auxiliary_kernel")):
        for source in auxiliary.get(kind) or []:
            if not isinstance(source, Mapping):
                continue
            for rel in source.get("files") or []:
                if isinstance(rel, str) and rel:
                    supporting_expected[_resolve_under(root, rel)] = role

    supporting_records: list[dict[str, Any]] = []
    supporting_seen: set[Path] = set()
    for path, role in sorted(supporting_expected.items(), key=lambda item: str(item[0])):
        if path in all_seen_paths or path in supporting_seen:
            continue
        supporting_seen.add(path)
        if not path.is_file():
            supporting_records.append(
                {
                    "role": role,
                    "path": _relative(path, root),
                    "name": path.name,
                    "status": "missing",
                }
            )
            continue
        record = _file_record(root, path, role=role)
        record["status"] = "ok"
        supporting_records.append(record)

    for subdir, role in (
        ("competition", "competition_input"),
        ("datasets", "auxiliary_dataset"),
        ("kernels", "auxiliary_kernel"),
    ):
        support_root = root / "downloads" / subdir
        if not support_root.is_dir():
            continue
        for path in sorted(support_root.rglob("*")):
            if not path.is_file() or path in all_seen_paths or path in supporting_seen:
                continue
            supporting_seen.add(path)
            record = _file_record(root, path, role=role)
            record["status"] = "ok"
            supporting_records.append(record)

    supporting_records.sort(key=lambda item: (item.get("role", ""), item.get("path", "")))
    supporting_sources: list[dict[str, Any]] = []
    for kind in ("datasets", "kernels"):
        for source in auxiliary.get(kind) or []:
            if not isinstance(source, Mapping):
                continue
            supporting_sources.append(
                {
                    "kind": kind,
                    "ref": source.get("ref"),
                    "status": source.get("status"),
                    "reason": source.get("reason"),
                    "total_bytes": source.get("total_bytes"),
                    "file_count": len(source.get("files") or []),
                }
            )
    all_records.extend(supporting_records)

    role_counts = Counter(record.get("role", "unknown") for record in all_records)
    role_bytes = Counter()
    unique: dict[str, int] = {}
    for record in all_records:
        size = int(record.get("size_bytes") or 0)
        role_bytes[record.get("role", "unknown")] += size
        digest = record.get("sha256")
        if isinstance(digest, str):
            unique[digest] = max(unique.get(digest, 0), size)

    missing = [record for record in all_records if record.get("status") == "missing"]
    return {
        "schema": 1,
        "competition": manifest.get("competition"),
        "competition_id": manifest.get("competition_id"),
        "manifest_fetched_at_utc": manifest.get("fetched_at_utc"),
        "query": manifest.get("query"),
        "entry_count": len(entries),
        "file_count": len(all_records),
        "logical_bytes": sum(int(record.get("size_bytes") or 0) for record in all_records),
        "unique_file_count": len(unique),
        "unique_bytes": sum(unique.values()),
        "missing_file_count": len(missing),
        "role_counts": dict(sorted(role_counts.items())),
        "role_bytes": dict(sorted(role_bytes.items())),
        "supporting_file_count": len(supporting_records),
        "supporting_files": supporting_records,
        "supporting_sources": supporting_sources,
        "entries": entries,
    }


def _blob_name(record: Mapping[str, Any]) -> str:
    return _safe_name(str(record.get("name") or "file"))


def _copy_or_link(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(source, destination)
    except OSError:
        shutil.copy2(source, destination)


def stage_evidence(
    work_dir: Path | str,
    manifest_path: Path | str,
    stage_dir: Path | str,
    *,
    inventory: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Stage all distinct top-entry files once and readable text per entry."""
    root = Path(work_dir).resolve()
    stage = Path(stage_dir)
    if not stage.is_absolute():
        stage = root / stage
    stage = stage.resolve()
    inventory = inventory or build_inventory(root, manifest_path)
    if stage.exists():
        shutil.rmtree(stage)
    (stage / "blobs").mkdir(parents=True, exist_ok=True)
    (stage / "entries").mkdir(parents=True, exist_ok=True)

    blob_paths: dict[str, Path] = {}
    blob_records: list[dict[str, Any]] = []
    records_by_path = {
        str(record.get("path")): record
        for entry in inventory.get("entries", [])
        for record in entry.get("files", [])
        if isinstance(record, Mapping) and record.get("status") == "ok"
    }
    staged_entries: list[dict[str, Any]] = []
    text_files = 0
    media_files = 0

    for entry in inventory.get("entries", []):
        entry_name = _entry_name(entry)
        entry_stage = stage / "entries" / entry_name
        entry_stage.mkdir(parents=True, exist_ok=True)
        entry_files: list[dict[str, Any]] = []
        for record in entry.get("files", []):
            rel = record.get("path")
            if record.get("status") != "ok" or not isinstance(rel, str):
                entry_files.append(record)
                continue
            source = _resolve_under(root, rel)
            if not source.is_file():
                continue
            item = dict(record)
            suffix = source.suffix.lower()
            if record.get("role") == "unpacked_submission":
                # The raw ZIP is the canonical blob.  Reuse it instead of copying
                # the unpacked tree (which can contain a 1 GB DQI circuit per entry).
                container = records_by_path.get(str(record.get("container")))
                if container is None:
                    entry_files.append(item)
                    continue
                digest = str(container["sha256"])
                blob = blob_paths.get(digest)
                if blob is None:
                    container_source = _resolve_under(root, str(container["path"]))
                    blob = stage / "blobs" / digest / _blob_name(container)
                    _copy_or_link(container_source, blob)
                    blob_paths[digest] = blob
                    blob_records.append(
                        {
                            "sha256": digest,
                            "size_bytes": int(container.get("size_bytes") or container_source.stat().st_size),
                            "path": _relative(blob, stage),
                            "name": container_source.name,
                        }
                    )
                item["blob"] = _relative(blob, stage)
                item["container_blob"] = _relative(blob, stage)
                entry_files.append(item)
                continue

            digest = str(record["sha256"])
            blob = blob_paths.get(digest)
            if blob is None:
                blob = stage / "blobs" / digest / _blob_name(record)
                _copy_or_link(source, blob)
                blob_paths[digest] = blob
                blob_records.append(
                    {
                        "sha256": digest,
                        "size_bytes": int(record.get("size_bytes") or source.stat().st_size),
                        "path": _relative(blob, stage),
                        "name": source.name,
                    }
                )
            item["blob"] = _relative(blob, stage)
            entry_files.append(item)

            if suffix in TEXT_SUFFIXES:
                target = entry_stage / "text" / f"{record.get('role', 'file')}__{source.name}"
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
                item["readable_copy"] = _relative(target, stage)
                text_files += 1
            elif suffix in MEDIA_SUFFIXES:
                target = entry_stage / "media" / source.name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
                item["readable_copy"] = _relative(target, stage)
                media_files += 1

        entry_manifest = {
            "rank": entry.get("rank"),
            "ref": entry.get("ref"),
            "title": entry.get("title"),
            "claimed_score": entry.get("claimed_score"),
            "files": entry_files,
        }
        (entry_stage / "FILES.json").write_text(
            json.dumps(entry_manifest, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        staged_entries.append(entry_manifest)

    staged_supporting: list[dict[str, Any]] = []
    for record in inventory.get("supporting_files", []):
        rel = record.get("path")
        if record.get("status") != "ok" or not isinstance(rel, str):
            staged_supporting.append(record)
            continue
        source = _resolve_under(root, rel)
        if not source.is_file():
            continue
        item = dict(record)
        digest = str(record["sha256"])
        blob = blob_paths.get(digest)
        if blob is None:
            blob = stage / "blobs" / digest / _blob_name(record)
            _copy_or_link(source, blob)
            blob_paths[digest] = blob
            blob_records.append(
                {
                    "sha256": digest,
                    "size_bytes": int(record.get("size_bytes") or source.stat().st_size),
                    "path": _relative(blob, stage),
                    "name": source.name,
                }
            )
        item["blob"] = _relative(blob, stage)
        suffix = source.suffix.lower()
        if suffix in TEXT_SUFFIXES:
            target = stage / "supporting" / "text" / f"{record.get('role', 'file')}__{digest[:12]}__{source.name}"
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            item["readable_copy"] = _relative(target, stage)
            text_files += 1
        elif suffix in MEDIA_SUFFIXES:
            target = stage / "supporting" / "media" / f"{digest[:12]}__{source.name}"
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            item["readable_copy"] = _relative(target, stage)
            media_files += 1
        staged_supporting.append(item)

    global_manifest = {
        "schema": 1,
        "competition": inventory.get("competition"),
        "competition_id": inventory.get("competition_id"),
        "manifest_fetched_at_utc": inventory.get("manifest_fetched_at_utc"),
        "query": inventory.get("query"),
        "entry_count": len(staged_entries),
        "file_count": inventory.get("file_count"),
        "logical_bytes": inventory.get("logical_bytes"),
        "unique_file_count": len(blob_records),
        "unique_bytes": sum(int(item["size_bytes"]) for item in blob_records),
        "missing_file_count": inventory.get("missing_file_count"),
        "supporting_file_count": len(staged_supporting),
        "supporting_files": staged_supporting,
        "supporting_sources": inventory.get("supporting_sources", []),
        "blobs": sorted(blob_records, key=lambda item: item["path"]),
        "entries": staged_entries,
        "restore": "RESTORE.md",
    }
    (stage / "manifest.json").write_text(
        json.dumps(global_manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (stage / "RESTORE.md").write_text(
        """# Restoring the complete top-10 evidence pack

Every distinct downloaded file is stored once under `blobs/<sha256>/`.  Each
entry's `FILES.json` maps its original relative path to the canonical blob.
Byte-identical submissions therefore share one blob but remain separately and
explicitly listed for all ten ranks. Competition inputs and auxiliary
dataset/kernel files are mapped separately in `supporting_files`; skipped
auxiliary sources remain explicit in `supporting_sources` rather than being
silently treated as downloaded.

To restore an entry, copy each referenced blob to its original `path` beneath a
fresh workspace.  Files marked `unpacked_submission` also identify their raw
`submission.zip` container and member name; extracting that ZIP recreates them
without storing a second copy.

Run `python -m vqcc.top10_evidence verify --stage-dir <this-directory>` to
re-hash every blob and validate every entry reference.
""",
        encoding="utf-8",
    )
    return {
        "stage_dir": str(stage),
        "entry_count": len(staged_entries),
        "file_count": inventory.get("file_count"),
        "logical_bytes": inventory.get("logical_bytes"),
        "unique_file_count": len(blob_records),
        "unique_bytes": sum(int(item["size_bytes"]) for item in blob_records),
        "text_files": text_files,
        "media_files": media_files,
        "supporting_file_count": len(staged_supporting),
        "missing_file_count": inventory.get("missing_file_count"),
    }


def verify_stage(stage_dir: Path | str, *, verify_unpacked: bool = True) -> dict[str, Any]:
    """Re-hash staged blobs and validate all per-entry references.

    ``verify_unpacked`` decompresses every member represented by a raw
    ``submission.zip`` and compares it with the unpacked-file hash recorded in
    the inventory.  This is intentionally opt-out for extremely large packs:
    central-directory size/CRC checks still run, but full member decompression
    can be disabled when the staged bytes have already been stream-verified.
    """
    stage = Path(stage_dir).resolve()
    manifest = json.loads((stage / "manifest.json").read_text(encoding="utf-8"))
    errors: list[str] = []
    checked = 0
    checked_bytes = 0
    member_checked = 0
    member_bytes = 0
    for blob in manifest.get("blobs", []):
        path = stage / str(blob["path"])
        expected = str(blob["sha256"])
        if not path.is_file():
            errors.append(f"missing blob: {blob['path']}")
            continue
        actual = sha256_file(path)
        if actual != expected:
            errors.append(f"sha256 mismatch: {blob['path']} expected={expected} actual={actual}")
        checked += 1
        checked_bytes += path.stat().st_size
    for entry in manifest.get("entries", []):
        for item in entry.get("files", []):
            blob = item.get("blob")
            if blob is not None and not (stage / blob).is_file():
                errors.append(f"{entry.get('ref')}: missing referenced blob {blob}")
            if item.get("role") != "unpacked_submission":
                continue
            container_blob = item.get("container_blob")
            member = item.get("member")
            if not container_blob or not member:
                errors.append(f"{entry.get('ref')}: unpacked member has no container mapping")
                continue
            try:
                with zipfile.ZipFile(stage / str(container_blob)) as archive:
                    info = archive.getinfo(str(member))
                    if verify_unpacked:
                        actual_digest = hashlib.sha256()
                        size = 0
                        with archive.open(str(member)) as handle:
                            for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
                                actual_digest.update(chunk)
                                size += len(chunk)
                        member_checked += 1
                        member_bytes += size
                        expected_digest = item.get("sha256")
                        if expected_digest is not None and actual_digest.hexdigest() != str(expected_digest):
                            errors.append(f"{entry.get('ref')}: unpacked member sha256 mismatch for {member}")
                        if item.get("size_bytes") is not None and size != int(item["size_bytes"]):
                            errors.append(f"{entry.get('ref')}: unpacked member size mismatch for {member}")
            except (KeyError, OSError, zipfile.BadZipFile) as exc:
                errors.append(f"{entry.get('ref')}: cannot read {member} from {container_blob}: {exc}")
                continue
            expected_size = item.get("container_member_size")
            expected_crc = item.get("container_member_crc32")
            if expected_size is not None and info.file_size != int(expected_size):
                errors.append(f"{entry.get('ref')}: container size mismatch for {member}")
            if expected_crc is not None and f"{info.CRC:08x}" != str(expected_crc):
                errors.append(f"{entry.get('ref')}: container CRC mismatch for {member}")
    for item in manifest.get("supporting_files", []):
        blob = item.get("blob")
        if blob is not None and not (stage / blob).is_file():
            errors.append(f"supporting file {item.get('path')}: missing referenced blob {blob}")
    return {
        "ok": not errors,
        "blobs_checked": checked,
        "bytes_checked": checked_bytes,
        "unpacked_members_checked": member_checked,
        "unpacked_member_bytes": member_bytes,
        "unpacked_verification": "full" if verify_unpacked else "metadata",
        "errors": errors,
    }


def _write_json(path: Path, data: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    inventory = sub.add_parser("inventory", help="hash and inventory every downloaded entry file")
    inventory.add_argument("--work-dir", type=Path, default=Path("."))
    inventory.add_argument("--manifest", type=Path, default=Path("analysis/top10_manifest.json"))
    inventory.add_argument("--out", type=Path, default=Path("analysis/top10_inventory.json"))
    stage = sub.add_parser("stage", help="create the complete content-addressed evidence pack")
    stage.add_argument("--work-dir", type=Path, default=Path("."))
    stage.add_argument("--manifest", type=Path, default=Path("analysis/top10_manifest.json"))
    stage.add_argument("--stage-dir", type=Path, default=Path("artifacts/top10_complete"))
    stage.add_argument("--inventory-out", type=Path, default=Path("analysis/top10_inventory.json"))
    stage.add_argument("--summary-out", type=Path, default=Path("analysis/top10_evidence_summary.json"))
    verify = sub.add_parser("verify", help="verify a staged evidence pack")
    verify.add_argument("--stage-dir", type=Path, default=Path("artifacts/top10_complete"))
    verify.add_argument("--out", type=Path, default=None)
    verify.add_argument(
        "--metadata-only",
        action="store_true",
        help="skip decompressing unpacked submission members (default verifies full member hashes)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    if args.command == "inventory":
        report = build_inventory(args.work_dir, args.manifest)
        _write_json(args.out, report)
        print(
            f"entries={report['entry_count']} files={report['file_count']} "
            f"unique={report['unique_file_count']} bytes={report['unique_bytes']} "
            f"missing={report['missing_file_count']}"
        )
        return 0 if report["missing_file_count"] == 0 else 1
    if args.command == "stage":
        report = build_inventory(args.work_dir, args.manifest)
        _write_json(args.inventory_out, report)
        summary = stage_evidence(args.work_dir, args.manifest, args.stage_dir, inventory=report)
        verification = verify_stage(args.stage_dir)
        summary["verification"] = verification
        _write_json(args.summary_out, summary)
        print(json.dumps(summary, indent=2))
        return 0 if verification["ok"] and summary["missing_file_count"] == 0 else 1
    if args.command == "verify":
        report = verify_stage(args.stage_dir, verify_unpacked=not args.metadata_only)
        if args.out is not None:
            _write_json(args.out, report)
        print(json.dumps(report, indent=2))
        return 0 if report["ok"] else 1
    raise AssertionError("unreachable")


if __name__ == "__main__":
    raise SystemExit(main())
