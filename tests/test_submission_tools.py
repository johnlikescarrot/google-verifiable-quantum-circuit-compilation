"""Tests for the submission validator and circuit auditor.

Run with:
    python -m pytest tests -q
"""
from __future__ import annotations

import io
import zipfile
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("kickmix")

from tools.audit_circuit import audit  # noqa: E402
from tools.validate_submission import validate  # noqa: E402

GOOD_CIRCUIT = (
    'REGISTER r0 "x"\n'
    "APPEND_TO_REGISTER q0 r0\n"
    "APPEND_TO_REGISTER q1 r0\n"
    "X q0\n"
    "CX q0 q1\n"
    "CCX q0 q1 q2\n"
)


def npz_bytes(shape: tuple[int, int] = (2, 2)) -> bytes:
    buffer = io.BytesIO()
    np.savez(
        buffer,
        U=np.zeros(shape),
        W=np.zeros(shape),
        H2_I=np.zeros(shape),
        H1_I=np.zeros(shape),
        Hsym_lower=np.zeros(shape),
        tree_edges=np.zeros((1, 2), dtype=np.int64),
    )
    return buffer.getvalue()


def build(tmp_path: Path, **overrides: bytes) -> Path:
    payloads = {
        "invsqrt.kmx": GOOD_CIRCUIT.encode(),
        "dqi.kmx": GOOD_CIRCUIT.encode(),
        "dfthcsos/angle_k_0.kmx": GOOD_CIRCUIT.encode(),
        "dfthcsos/angle_k_1.kmx": GOOD_CIRCUIT.encode(),
        "dfthcsos/submission.npz": npz_bytes(),
    }
    payloads.update(overrides)
    path = tmp_path / "submission.zip"
    with zipfile.ZipFile(path, "w") as archive:
        for name, payload in payloads.items():
            # ``None`` deletes a default member, which lets a test drop one.
            if payload is not None:
                archive.writestr(name, payload)
    return path


def test_valid_archive_passes(tmp_path: Path) -> None:
    report = validate(build(tmp_path))
    assert report["errors"] == []
    assert report["ok"] is True
    assert report["layout"]["chemistry_circuits"] == 2


def test_missing_dqi_is_reported(tmp_path: Path) -> None:
    report = validate(build(tmp_path, **{"dqi.kmx": None}))
    assert not report["ok"]
    assert any("dqi" in error for error in report["errors"])


def test_gap_in_chemistry_numbering_is_reported(tmp_path: Path) -> None:
    # Drop angle_k_1 and add angle_k_2, leaving a gap at index 1.
    path = build(
        tmp_path,
        **{
            "dfthcsos/angle_k_1.kmx": None,
            "dfthcsos/angle_k_2.kmx": GOOD_CIRCUIT.encode(),
        },
    )
    report = validate(path)
    assert any("contiguous" in error for error in report["errors"])


def test_stray_member_is_rejected(tmp_path: Path) -> None:
    report = validate(build(tmp_path, **{"notes.txt": b"hello"}))
    assert any("unexpected members" in error for error in report["errors"])


def test_duplicate_qubit_in_gate_is_rejected(tmp_path: Path) -> None:
    bad = GOOD_CIRCUIT + "CCX q1 q1 q2\n"
    report = validate(build(tmp_path, **{"invsqrt.kmx": bad.encode()}))
    assert any("could not parse" in error for error in report["errors"])


def test_corrupt_npz_header_is_rejected(tmp_path: Path) -> None:
    report = validate(build(tmp_path, **{"dfthcsos/submission.npz": b"not a zip"}))
    assert any("submission.npz" in error or "zip" in error for error in report["errors"])


def test_metadata_macosx_member_is_rejected(tmp_path: Path) -> None:
    report = validate(build(tmp_path, **{"__MACOSX/._invsqrt.kmx": b"x"}))
    assert any("AppleDouble" in error for error in report["errors"])


def test_audit_reports_scored_quantities(tmp_path: Path) -> None:
    report = audit(build(tmp_path))
    invsqrt = report["tasks"]["invsqrt"]
    assert invsqrt["qubits"] == 3
    assert invsqrt["toffoli_like"] == 1
    assert invsqrt["cost_units"] == pytest.approx(3.0)
    assert report["tasks"]["dqi"]["qubit_squared"] == 9
    assert report["tasks"]["dfthcsos"]["circuits"] == 2
