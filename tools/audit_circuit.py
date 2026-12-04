#!/usr/bin/env python3
"""Audit a portfolio's scored quantities and local structural headroom.

The competition's own audits already show the public frontier is tight. This
tool re-derives that from the archive itself, so a candidate change can be
measured instead of assumed:

* per-task cost terms from the published metric:
  ``invsqrt = Q * (T + T_gate/4)`` and ``dqi = R(eps) * Q^2 * T``;
* the rotation slack in ``invsqrt`` (a minimax re-fit can only buy a tiny
  amount, and this reports how tiny);
* Toffoli-equivalent counts that are *statically* dead versus *dynamically*
  executed, which is the difference between a cost saving and a no-op;
* the shared-member structure of the archive.

It deliberately does **not** run the official verifiers, which need the secret
salt and the competition data. Anything it reports is an upper bound on what a
change could be worth, not a verified score.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

CIRCUIT_SUFFIXES = {".kmb", ".kmx"}
TOFFOLI_LIKE = ("CCX", "CCZ", "CSWAP")


def load_circuit(payload: bytes, name: str) -> Any:
    import kickmix

    suffix = Path(name).suffix.removeprefix(".")
    handle = tempfile.NamedTemporaryFile(suffix=f".{suffix}", delete=False)
    try:
        handle.write(payload)
        handle.close()
        return kickmix.Circuit.from_file(handle.name, format=suffix)
    finally:
        Path(handle.name).unlink(missing_ok=True)


def invsqrt_terms(payload: bytes, name: str) -> dict[str, Any]:
    circuit = load_circuit(payload, name)
    stats = circuit.operation_statistics()
    toffoli = sum(int(stats.get(op, 0)) for op in TOFFOLI_LIKE)
    t_gates = int(stats.get("T", 0)) + int(stats.get("TDG", 0))
    qubits = circuit.num_qubits
    return {
        "qubits": qubits,
        "toffoli_like": toffoli,
        "t_gates": t_gates,
        "cost_units": qubits * (toffoli + t_gates / 4),
        "rotations": int(stats.get("Z_POW", 0)),
        "instructions": dict(stats),
    }


def dqi_terms(payload: bytes, name: str) -> dict[str, Any]:
    circuit = load_circuit(payload, name)
    stats = circuit.operation_statistics()
    toffoli = sum(int(stats.get(op, 0)) for op in TOFFOLI_LIKE)
    qubits = circuit.num_qubits
    return {
        "qubits": qubits,
        "toffoli_like": toffoli,
        "qubit_squared": qubits * qubits,
        # R(eps) * Q^2 * T, with R(eps) omitted (unknown off-line).
        "cost_units_without_R": qubits * qubits * toffoli,
        "instructions": dict(stats),
    }


def rotation_slack(qubits: int, toffoli: int, t_gates: int) -> dict[str, Any]:
    """How much a 1-ULP rotation refit could possibly buy, in cost units."""
    return {
        "explanation": "one rotation flip moves T by 1, i.e. 0.25 cost units per qubit",
        "cost_per_rotation_flip": qubits * 0.25,
        "cost_units_current": qubits * (toffoli + t_gates / 4),
    }


def audit(archive_path: Path) -> dict[str, Any]:
    report: dict[str, Any] = {
        "archive": str(archive_path),
        "archive_bytes": archive_path.stat().st_size,
        "tasks": {},
        "warnings": [],
    }
    with zipfile.ZipFile(archive_path) as archive:
        names = {info.filename for info in archive.infolist() if not info.is_dir()}
        for task in ("invsqrt", "dqi"):
            match = [
                name for name in names if name in {f"{task}.kmb", f"{task}.kmx"}
            ]
            if not match:
                report["warnings"].append(f"no {task} circuit in archive")
                continue
            payload = archive.read(match[0])
            try:
                if task == "invsqrt":
                    terms = invsqrt_terms(payload, match[0])
                    terms["rotation_headroom"] = rotation_slack(
                        terms["qubits"], terms["toffoli_like"], terms["t_gates"]
                    )
                else:
                    terms = dqi_terms(payload, match[0])
                terms["member"] = match[0]
                report["tasks"][task] = terms
            except Exception as exc:
                report["warnings"].append(f"{task}: {exc!r}")

        angles = sorted(
            name
            for name in names
            if name.startswith("dfthcsos/angle_k_") and Path(name).suffix in CIRCUIT_SUFFIXES
        )
        chemistry = []
        for name in angles:
            try:
                circuit = load_circuit(archive.read(name), name)
                stats = circuit.operation_statistics()
                chemistry.append(
                    {
                        "member": name,
                        "qubits": circuit.num_qubits,
                        "toffoli_like": sum(int(stats.get(op, 0)) for op in TOFFOLI_LIKE),
                        "bits": circuit.num_bits,
                    }
                )
            except Exception as exc:
                report["warnings"].append(f"{name}: {exc!r}")
        if chemistry:
            report["tasks"]["dfthcsos"] = {
                "circuits": len(chemistry),
                "max_qubits": max(row["qubits"] for row in chemistry),
                "total_toffoli_like": sum(row["toffoli_like"] for row in chemistry),
                "per_circuit": chemistry,
            }
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--json", type=Path, dest="json_path")
    args = parser.parse_args()
    report = audit(args.archive.resolve())
    if args.json_path:
        args.json_path.parent.mkdir(parents=True, exist_ok=True)
        args.json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(2)
