#!/usr/bin/env python3
"""Build a deterministic competition submission from a verified portfolio.

The source portfolio supplies the complete baseline. Explicit component paths
may replace invsqrt, DQI, individual chemistry loaders, or submission.npz. The
output contains only required members and is written with stable ZIP metadata.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Any

ANGLE_RE = re.compile(r"^dfthcsos/angle_k_(\d+)\.(kmb|kmx)$")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_bytes(path: Path) -> bytes:
    return path.read_bytes()


def parse_replacements(values: list[str]) -> dict[str, Path]:
    replacements: dict[str, Path] = {}
    for value in values:
        if "=" not in value:
            raise ValueError(f"replacement must be MEMBER=PATH: {value}")
        member, raw_path = value.split("=", 1)
        path = Path(raw_path).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(path)
        if path.stat().st_size == 0:
            raise ValueError(f"empty replacement: {path}")
        replacements[member] = path
    return replacements


def load_portfolio(path: Path) -> tuple[dict[str, bytes], dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(path)
    members: dict[str, bytes] = {}
    metadata: dict[str, Any] = {}
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            pure = Path(info.filename)
            if info.is_dir():
                continue
            if pure.is_absolute() or ".." in pure.parts:
                raise ValueError(f"unsafe source member: {info.filename}")
            if info.filename in members:
                raise ValueError(f"duplicate source member: {info.filename}")
            members[info.filename] = archive.read(info)
            metadata[info.filename] = {
                "bytes": info.file_size,
                "crc32": f"{info.CRC:08x}",
                "source": str(path),
            }
    return members, metadata


def validate_members(members: dict[str, bytes]) -> list[str]:
    required_standalone = [
        name for name in ("invsqrt.kmb", "invsqrt.kmx") if name in members
    ]
    dqi = [name for name in ("dqi.kmb", "dqi.kmx") if name in members]
    if len(required_standalone) != 1:
        raise ValueError("submission must contain exactly one of invsqrt.kmb/invsqrt.kmx")
    if len(dqi) != 1:
        raise ValueError("submission must contain exactly one of dqi.kmb/dqi.kmx")
    if "dfthcsos/submission.npz" not in members:
        raise ValueError("missing dfthcsos/submission.npz")
    angles: list[tuple[int, str]] = []
    for name in members:
        match = ANGLE_RE.fullmatch(name)
        if match:
            angles.append((int(match.group(1)), name))
    if not angles:
        raise ValueError("no chemistry angle loaders found")
    angles.sort()
    indices = [index for index, _ in angles]
    if indices != list(range(len(angles))):
        raise ValueError(f"chemistry loader numbering must be contiguous from 0, got {indices}")
    allowed = {required_standalone[0], dqi[0], "dfthcsos/submission.npz"}
    allowed.update(name for _, name in angles)
    extras = sorted(set(members) - allowed)
    if extras:
        raise ValueError(f"unexpected submission members: {extras}")
    for name, content in members.items():
        if not content:
            raise ValueError(f"empty submission member: {name}")
    return sorted(members)


def deterministic_zip(output: Path, members: dict[str, bytes]) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".tmp")
    with zipfile.ZipFile(
        temporary,
        mode="w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=6,
        allowZip64=True,
    ) as archive:
        for name in sorted(members):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, members[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    temporary.replace(output)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--portfolio", type=Path, required=True, help="source submission.zip")
    parser.add_argument("--output", type=Path, default=Path("submission.zip"))
    parser.add_argument(
        "--replace",
        action="append",
        default=[],
        metavar="MEMBER=PATH",
        help="replace one archive member (repeatable)",
    )
    parser.add_argument("--report", type=Path, default=Path("submission-manifest.json"))
    parser.add_argument(
        "--expected-source-sha256",
        help="optional SHA-256 gate for the source portfolio",
    )
    args = parser.parse_args()

    source_hash = sha256_file(args.portfolio)
    if args.expected_source_sha256 and source_hash != args.expected_source_sha256:
        raise ValueError(
            f"source portfolio SHA-256 mismatch: {source_hash} != {args.expected_source_sha256}"
        )
    members, source_metadata = load_portfolio(args.portfolio)
    replacements = parse_replacements(args.replace)
    unknown = sorted(set(replacements) - set(members))
    if unknown:
        raise ValueError(f"replacement members are absent from source portfolio: {unknown}")
    for member, path in replacements.items():
        members[member] = read_bytes(path)
    names = validate_members(members)
    deterministic_zip(args.output, members)

    with zipfile.ZipFile(args.output) as archive:
        if archive.namelist() != names:
            raise ValueError("written archive order/layout mismatch")
        for name in names:
            if archive.read(name) != members[name]:
                raise ValueError(f"written member mismatch: {name}")
    output_hash = sha256_file(args.output)
    report = {
        "schema_version": 1,
        "source_portfolio": str(args.portfolio.resolve()),
        "source_sha256": source_hash,
        "output": str(args.output.resolve()),
        "output_sha256": output_hash,
        "output_bytes": args.output.stat().st_size,
        "replacements": {
            member: {
                "path": str(path.resolve()),
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
            for member, path in sorted(replacements.items())
        },
        "members": {
            name: {
                "bytes": len(members[name]),
                "sha256": hashlib.sha256(members[name]).hexdigest(),
                "source_metadata": source_metadata.get(name),
            }
            for name in names
        },
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({key: report[key] for key in ("output", "output_sha256", "output_bytes")}, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1)
