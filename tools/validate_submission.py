#!/usr/bin/env python3
"""Validate a VQCC submission archive against the competition's hard constraints.

This mirrors the checks in the public metric notebook
(`metric/google-quantum-ai-metric`) that reject a submission *before* any
verifier runs. It cannot score a submission -- scoring needs the secret salt,
the competition verifiers and the reference costs -- but it catches every
structural and format violation that would otherwise cost a submission.

Usage:
    python tools/validate_submission.py submission.zip
    python tools/validate_submission.py submission.zip --json report.json
"""
from __future__ import annotations

import argparse
import io
import json
import math
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

# From the metric module.
ALLOWED_INSTRUCTIONS = {
    "X", "CX", "CCX", "Z", "CZ", "CCZ", "Z_POW", "NEG", "SWAP", "CSWAP",
    "R", "HMR", "BIT_INVERT", "BIT_STORE0", "BIT_STORE1",
    "PUSH_CONDITION", "POP_CONDITION", "INFO_TAG", "DEBUG_PRINT",
}
MAX_QUBIT_OR_BIT_ID = 2**30 // 1536
MAX_NPZ_BYTES = 2**26
NPZ_KEYS = ("U", "W", "H2_I", "H1_I", "Hsym_lower", "tree_edges")
CIRCUIT_SUFFIXES = {".kmb", ".kmx"}


def check_members(archive: zipfile.ZipFile, errors: list[str]) -> list[zipfile.ZipInfo]:
    members = []
    seen: set[str] = set()
    for info in archive.infolist():
        name = info.filename
        if info.is_dir():
            continue
        pure = Path(name)
        if pure.is_absolute() or ".." in pure.parts:
            errors.append(f"unsafe member path: {name}")
            continue
        if "__MACOSX" in pure.parts:
            errors.append(f"macOS AppleDouble sidecar present: {name}")
            continue
        if name in seen:
            errors.append(f"duplicate member: {name}")
            continue
        if info.file_size == 0:
            errors.append(f"empty member: {name}")
            continue
        seen.add(name)
        members.append(info)
    try:
        bad = archive.testzip()
        if bad is not None:
            errors.append(f"CRC failure in member: {bad}")
    except Exception as exc:  # pragma: no cover - corrupt archives
        errors.append(f"archive integrity check failed: {exc!r}")
    return members


def check_layout(members: list[zipfile.ZipInfo], errors: list[str]) -> dict[str, Any]:
    names = sorted({info.filename for info in members})

    def pick(stem: str) -> str | None:
        found = [name for name in names if name in {f"{stem}.kmb", f"{stem}.kmx"}]
        if len(found) != 1:
            errors.append(
                f"expected exactly one {stem}.km[ bx], found {len(found)}: {found}"
            )
            return None
        return found[0]

    invsqrt = pick("invsqrt")
    dqi = pick("dqi")

    angles: list[tuple[int, str]] = []
    for name in names:
        if not name.startswith("dfthcsos/"):
            continue
        leaf = name.removeprefix("dfthcsos/")
        if "/" in leaf:
            errors.append(f"unexpected nested chemistry member: {name}")
            continue
        stem, suffix = Path(leaf).stem, Path(leaf).suffix
        if suffix not in CIRCUIT_SUFFIXES:
            continue
        if not stem.startswith("angle_k_"):
            errors.append(f"unexpected chemistry circuit: {name}")
            continue
        try:
            angles.append((int(stem.removeprefix("angle_k_")), name))
        except ValueError:
            errors.append(f"unparseable chemistry circuit index: {name}")

    angles.sort()
    indices = [index for index, _ in angles]
    if not angles:
        errors.append("no dfthcsos/angle_k_* circuits found")
    elif indices != list(range(len(angles))):
        errors.append(f"chemistry circuits are not contiguous from 0: {indices}")

    npz_name = "dfthcsos/submission.npz"
    if npz_name not in names:
        errors.append(f"missing {npz_name}")

    stray = [
        name
        for name in names
        if name not in {invsqrt, dqi, npz_name}
        and not (name.startswith("dfthcsos/angle_k_") and Path(name).suffix in CIRCUIT_SUFFIXES)
    ]
    if stray:
        errors.append(f"unexpected members outside the required layout: {stray}")

    return {
        "invsqrt": invsqrt,
        "dqi": dqi,
        "chemistry_circuits": len(angles),
        "npz": npz_name if npz_name in names else None,
    }


def check_circuit(payload: bytes, name: str, errors: list[str]) -> dict[str, Any]:
    try:
        import kickmix
    except ImportError:
        errors.append("kickmix is not installed; circuit checks were skipped")
        return {"skipped": True}
    suffix = Path(name).suffix.removeprefix(".")
    handle = tempfile.NamedTemporaryFile(suffix=f".{suffix}", delete=False)
    try:
        handle.write(payload)
        handle.close()
        circuit = kickmix.Circuit.from_file(handle.name, format=suffix)
    except Exception as exc:
        errors.append(f"{name}: kickmix could not parse the circuit: {exc!r}")
        return {}
    finally:
        Path(handle.name).unlink(missing_ok=True)
    stats = circuit.operation_statistics()
    unsupported = set(stats) - ALLOWED_INSTRUCTIONS
    if unsupported:
        errors.append(f"{name}: unsupported instructions {sorted(unsupported)}")
    largest = max(circuit.num_qubits, circuit.num_bits) - 1
    if largest >= MAX_QUBIT_OR_BIT_ID:
        errors.append(
            f"{name}: qubit/bit id {largest} is above the limit of {MAX_QUBIT_OR_BIT_ID - 1}"
        )
    unnamed = [key for key in circuit.register_data if not isinstance(key, str)]
    if unnamed or not circuit.register_data:
        errors.append(f"{name}: every register must have a string name")
    return {
        "qubits": circuit.num_qubits,
        "bits": circuit.num_bits,
        "registers": len(circuit.register_data),
        "toffoli_like": sum(
            int(stats.get(op, 0)) for op in ("CCX", "CCZ", "CSWAP")
        ),
    }


def check_npz(payload: bytes, errors: list[str]) -> dict[str, Any]:
    import numpy as np

    with zipfile.ZipFile(io.BytesIO(payload)) as npz:
        members = {name.removesuffix(".npy"): name for name in npz.namelist()}
        missing = [key for key in NPZ_KEYS if key not in members]
        if missing:
            errors.append(f"submission.npz is missing {missing}")
        total = 0
        shapes: dict[str, Any] = {}
        for key in NPZ_KEYS:
            if key not in members:
                continue
            with npz.open(members[key]) as member:
                if np.lib.format.read_magic(member) != (1, 0):
                    errors.append(f"{key} in submission.npz is not .npy format 1.0")
                    continue
                shape, _, dtype = np.lib.format.read_array_header_1_0(member)
            if dtype.kind not in "fiub":
                errors.append(f"{key} has non-numeric dtype {dtype}")
            if dtype.names is not None or dtype.subdtype is not None:
                errors.append(f"{key} has a structured or nested dtype")
            if dtype.byteorder == ">":
                errors.append(f"{key} is big-endian")
            total += math.prod(shape) * dtype.itemsize
            shapes[key] = {"shape": list(shape), "dtype": str(dtype)}
    if total > MAX_NPZ_BYTES:
        errors.append(
            f"submission.npz arrays total {total:,} bytes, above the {MAX_NPZ_BYTES:,} limit"
        )
    return {"bytes": total, "arrays": shapes}


def validate(archive_path: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    if not archive_path.is_file():
        raise FileNotFoundError(archive_path)
    report: dict[str, Any] = {"archive": str(archive_path), "errors": errors, "warnings": warnings}
    try:
        with zipfile.ZipFile(archive_path) as archive:
            members = check_members(archive, errors)
            layout = check_layout(members, errors)
            report["layout"] = layout
            circuits: dict[str, Any] = {}
            for key in ("invsqrt", "dqi"):
                name = layout.get(key)
                if name:
                    circuits[name] = check_circuit(archive.read(name), name, errors)
            report["circuits"] = circuits
            if layout.get("npz"):
                report["npz"] = check_npz(archive.read(layout["npz"]), errors)
            # ANGLE circuits are capped at 128 qubits by the competition rules.
            wide = []
            for info in members:
                name = info.filename
                if not name.startswith("dfthcsos/angle_k_"):
                    continue
                stats = check_circuit(archive.read(name), name, errors)
                if stats.get("qubits", 0) > 128:
                    wide.append((name, stats["qubits"]))
            if wide:
                errors.append(f"chemistry circuit wider than 128 qubits: {wide}")
            report["archive_bytes"] = archive_path.stat().st_size
    except zipfile.BadZipFile as exc:
        errors.append(f"not a readable zip archive: {exc}")
    report["ok"] = not errors
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--json", type=Path, dest="json_path")
    args = parser.parse_args()
    report = validate(args.archive)
    if args.json_path:
        args.json_path.parent.mkdir(parents=True, exist_ok=True)
        args.json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(2)
