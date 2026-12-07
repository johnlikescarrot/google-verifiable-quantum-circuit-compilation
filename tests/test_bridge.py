"""Unit tests for the evidence bridge helpers (no network, no Kaggle)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

BRIDGE_PATH = Path(__file__).resolve().parents[1] / "tools" / "bridge" / "bridge.py"


def _load_bridge():
    spec = importlib.util.spec_from_file_location("evidence_bridge", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_copy_tree_text_skips_binary_and_large(tmp_path: Path) -> None:
    bridge = _load_bridge()
    src = tmp_path / "verifiers"
    (src / "invsqrt").mkdir(parents=True)
    (src / "invsqrt" / "verify_submission_invsqrt.py").write_text("print('hi')\n")
    (src / "kickmix.so").write_bytes(b"\x7fELF" + b"0" * 64)
    big = src / "big.py"
    big.write_text("x = 1\n" * 10)
    dst = tmp_path / "out"

    rows = bridge._copy_tree_text(src, dst)
    copied = {row["path"]: row for row in rows}
    assert (dst / "invsqrt" / "verify_submission_invsqrt.py").is_file()
    assert copied["invsqrt/verify_submission_invsqrt.py"]["sha256"]
    assert copied["kickmix.so"]["skipped"] == "binary"
    assert copied["big.py"]["bytes"] == big.stat().st_size


def test_module_probe_reports_python_and_kickmix_field() -> None:
    bridge = _load_bridge()
    info = bridge._module_probe()
    assert "python" in info and info["python"]
    assert "kickmix_module" in info or "kickmix_import_error" in info
    json.dumps(info)  # must be JSON-serialisable


def test_verifier_cli_help_handles_missing_scripts(tmp_path: Path) -> None:
    bridge = _load_bridge()
    out = bridge._verifier_cli_help(tmp_path)
    assert set(out) == {"invsqrt", "dqi", "dfthcsos"}
    for payload in out.values():
        assert "missing" in payload


def test_listing_is_bounded(tmp_path: Path) -> None:
    bridge = _load_bridge()
    for i in range(5):
        (tmp_path / f"f{i}.txt").write_text("x")
    rows = bridge._listing(tmp_path, limit=3)
    assert len(rows) == 3
    assert all("bytes" in row for row in rows)
