"""Unit tests for vqcc.circuit_anatomy (pure-Python, no kickmix required)."""

from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np

from vqcc import TARGET_GM_SCORE
from vqcc.circuit_anatomy import (
    analyze_dfthcsos_dir,
    analyze_workspace,
    kmb_v2_header_summary,
    kmx_gate_histogram,
    live_interval_peak,
    render_markdown,
    rotation_summary,
)

_KMB_V2_MAGIC = bytes.fromhex("d750c7d5c329d326e3cc9f6834f2b8bf")

KMX_SAMPLE = """
REGISTER r0 "S0"
APPEND_TO_REGISTER q0 r0
APPEND_TO_REGISTER q1 r0
X q2
X q2
CX q2 q3
CCX q2 q3 q4
Z_POW q5 0.375
Z_POW q5 0.123456789
HMR q0 -> b0
PUSH_CONDITION b0
X q6
POP_CONDITION
""".strip()


def test_kmx_gate_histogram_counts_ops_and_qubits():
    hist = kmx_gate_histogram(KMX_SAMPLE.splitlines())
    assert hist["total_ops"] == 13
    assert hist["op_counts"]["X"] == 3
    assert hist["op_counts"]["Z_POW"] == 2
    assert hist["op_counts"]["CCX"] == 1
    assert abs(hist["teq_excluding_rotations"] - 1.0) < 1e-9  # CCX only; X/CX/Z_POW are free here
    assert hist["num_qubits_referenced"] == 7


def test_live_interval_peak_with_protected_syndrome():
    lines = KMX_SAMPLE.splitlines()
    prot = detect_protected()
    peaks = live_interval_peak(lines, protected=prot)
    assert peaks["protected_qubits"] == 2
    assert peaks["peak_live_qubits"] >= peaks["peak_live_ancillas"]
    assert peaks["peak_live_ancillas"] >= 1


def detect_protected() -> set[int]:
    from vqcc.optimizers.dqi_opt import detect_syndrome_qubits

    return detect_syndrome_qubits(KMX_SAMPLE.splitlines())


def test_rotation_summary_classifies_sites():
    rot = rotation_summary(KMX_SAMPLE.splitlines())
    assert rot["n_rotation_sites"] == 2
    assert rot["generic_rotations"] == 2  # 3/8 and the long decimal are both generic
    assert rot["has_conditioned_z_pow"] is False


def _write_kmb_v2(path: Path, ops: bytes, num_qubits: int = 8) -> None:
    num_ops = len(ops)
    counts = (num_ops, 0, 0, 0, 0, 0, 0, 0, 0)
    hdr = bytearray(0x68)
    hdr[:16] = _KMB_V2_MAGIC
    struct.pack_into("<4I", hdr, 0x10, 2, num_qubits, 2, 0)
    struct.pack_into("<9Q", hdr, 0x20, *counts)
    path.write_bytes(bytes(hdr) + struct.pack("<2Q", 1, num_ops) + ops)


def test_kmb_v2_header_summary_streams_opcode_histogram(tmp_path: Path):
    ops = bytes([0x21, 0x21, 0x01, 0x81, 0x21, 0x07])
    kmb = tmp_path / "dqi.kmb"
    _write_kmb_v2(kmb, ops, num_qubits=900)
    summary = kmb_v2_header_summary(kmb)
    assert summary["num_qubits"] == 900
    assert summary["num_ops"] == 6
    assert summary["two_operand_ops"] == 3
    assert summary["opcode_histogram"]["0x21/CX?"] == 3


def test_analyze_dfthcsos_dir_reads_npz_and_angles(tmp_path: Path):
    d = tmp_path / "dfthcsos"
    d.mkdir()
    np.savez(
        d / "submission.npz",
        U=np.zeros((9, 8, 4)),
        angle_words=np.ones((5, 7), dtype=np.int64),
    )
    (d / "angle_k_0.kmb").write_bytes(b"\x00" * 32)
    (d / "angle_k_1.kmb").write_bytes(b"\x00" * 16)
    info = analyze_dfthcsos_dir(d)
    assert info["arrays"]["U"]["shape"] == [9, 8, 4]
    assert info["angle_words"]["count"] == 5
    assert info["angle_files"] == ["angle_k_0.kmb", "angle_k_1.kmb"]
    assert info["angle_file_bytes"] == 48


def test_workspace_scan_and_markdown_roundtrip(tmp_path: Path):
    (tmp_path / "downloads" / "top10" / "01_x").mkdir(parents=True)
    inv = tmp_path / "downloads" / "top10" / "01_x" / "invsqrt.kmx"
    inv.write_text(KMX_SAMPLE, encoding="utf-8")
    dq = tmp_path / "downloads" / "top10" / "01_x" / "dqi.kmb"
    _write_kmb_v2(dq, bytes([0x21] * 5))
    dft = tmp_path / "downloads" / "top10" / "01_x" / "dfthcsos"
    dft.mkdir()
    np.savez(dft / "submission.npz", W=np.zeros((2, 2)))
    (dft / "angle_k_0.kmx").write_text("X q0\n", encoding="utf-8")

    report = analyze_workspace(tmp_path)
    assert report["circuits"]["invsqrt"], "invsqrt circuit should be discovered"
    assert report["circuits"]["dqi"], "dqi circuit should be discovered"
    assert report["circuits"]["dfthcsos"], "dfthcsos dir should be discovered"
    assert report["baseline_gm"] > 30.0
    assert report["plan_35_49916"]["required_product_gain"] > 1.1  # retained historical comparator
    assert report["plan_current_target"]["target_gm"] == TARGET_GM_SCORE == 35.66331
    assert report["plan_current_target"]["required_product_gain"] > report["plan_35_49916"]["required_product_gain"]

    md = render_markdown(report)
    assert "# Circuit Anatomy Report" in md
    assert f"Latest observed record target:** `{TARGET_GM_SCORE:.5f}`" in md
    assert "invsqrt" in md and "dqi" in md and "dfthcsos" in md
    # JSON serialization must not explode
    json.dumps(report, default=str)


def test_render_markdown_handles_kickmix_fallback_kmb():
    """Regression: a legacy .kmb censused via kickmix has no num_bits/num_ops keys.

    The previously committed analysis/CIRCUIT_ANATOMY.md was a
    ``KeyError: 'num_bits'`` traceback because the renderer assumed the v2 header
    shape for every ``kmb`` entry.
    """
    report = {
        "baseline_gm": 33.625019,
        "baseline_ratios": {"invsqrt": 34.54, "dqi": 80.12, "dfthcsos": 13.74},
        "plan_35_49916": {"required_product_gain": 1.1766, "per_task_cost_multiplier": 0.9473},
        "single_task_multipliers_35_49916": {"invsqrt": 0.8499},
        "circuits": {
            "invsqrt": [
                {
                    "path": "downloads/top10/01/invsqrt.kmb",
                    "kmb": {
                        "file_bytes": 300783,
                        "num_qubits": 36,
                        "via": "kickmix_fallback",
                        "operation_statistics": {"num_ccx": 1433},
                    },
                }
            ],
            "dqi": [],
            "dfthcsos": [],
        },
    }
    md = render_markdown(report)
    assert "`.kmb` (kickmix)" in md
    assert "`36`" in md


def test_render_markdown_tolerates_header_only_kmb() -> None:
    """A .kmb whose ops packet does not parse still reports Q from the fixed header.

    ``kmb_v2_header_summary`` returns a header-only dict (no ``num_bits``,
    ``num_ops`` or ``opcode_histogram``) on an ops-packet mismatch. That is
    exactly the shape of the 1 GB dqi archives, and the renderer must not raise.
    """
    report = {
        "circuits": {
            "invsqrt": [
                {
                    "file": "invsqrt.kmb",
                    "identity": "sha:deadbeef",
                    "kmb": {
                        "file_bytes": 1014609960,
                        "num_qubits": 900,
                        "num_ops": 132000000,
                        "ops_packet_mismatch": {"pkt_type": 999},
                    },
                }
            ],
            "dqi": [],
            "dfthcsos": [],
        },
        "baseline_measured": {},
        "baseline_official_cost": {},
        "baseline_ratios": {},
        "baseline_gm": 33.625,
        "plan_35_49916": {"required_product_gain": 1.1767},
    }
    md = render_markdown(report)
    assert "Q=`900`" in md
    assert "ops=`132000000`" in md
    assert "ops packet mismatch" in md
