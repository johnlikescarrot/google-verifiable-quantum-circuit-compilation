"""Unit tests for vqcc.anatomy."""

from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import numpy as np

from vqcc.anatomy import build_anatomy, main, render_markdown, summarize_verifiers


def test_summarize_verifiers_redacts_tokens_and_reads_sources(tmp_path: Path) -> None:
    ver = tmp_path / "downloads" / "competition" / "verifiers" / "invsqrt"
    ver.mkdir(parents=True)
    (ver / "verify.py").write_text(
        "def verify():\n    # KGAT_0123456789abcdef\n    return 1\n",
        encoding="utf-8",
    )
    kick = tmp_path / "downloads" / "competition" / "kickmix"
    kick.mkdir(parents=True)
    (kick / "__init__.pyi").write_text("class Circuit: ...\n", encoding="utf-8")

    res = summarize_verifiers(tmp_path / "downloads" / "competition" / "verifiers", kick)
    assert "invsqrt/verify.py" in res["verifiers"]
    assert "KGAT_0123456789abcdef" not in res["verifiers"]["invsqrt/verify.py"]
    assert "[REDACTED_TOKEN]" in res["verifiers"]["invsqrt/verify.py"]
    assert "__init__.pyi" in res["kickmix_stubs"]


def test_build_anatomy_and_render_markdown(tmp_path: Path) -> None:
    manifest = tmp_path / "analysis" / "top10_manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({"entries": []}), encoding="utf-8")
    nb_dir = tmp_path / "downloads" / "top10" / "01_test"
    nb_dir.mkdir(parents=True)
    (nb_dir / "nb.ipynb").write_text(
        json.dumps({"cells": [{"cell_type": "code", "source": ["print(1)\n"]}]}),
        encoding="utf-8",
    )

    rep = build_anatomy(tmp_path, manifest_path=manifest)
    md = render_markdown(rep)
    assert "Official Verifier Source Files" in md
    assert "Top-10 Notebook Excerpts" in md
    assert "print(1)" in md


def test_anatomy_main_handles_callable_op_stats_and_numpy(tmp_path: Path, monkeypatch) -> None:
    manifest = tmp_path / "analysis" / "top10_manifest.json"
    manifest.parent.mkdir(parents=True)
    cand_dir = tmp_path / "downloads" / "competition" / "sample_submission"
    cand_dir.mkdir(parents=True)
    inv_path = cand_dir / "invsqrt.kmb"
    inv_path.write_bytes(b"stub")
    manifest.write_text(json.dumps({"entries": []}), encoding="utf-8")

    class FakeOpStats:
        num_toffoli_like = np.int64(42)
        num_t = np.int64(7)

        def num_z_pow(self, min_clifford_hierarchy_level: int = 0) -> int:
            return 33 if min_clifford_hierarchy_level == 4 else 50

    class FakeCircuit:
        num_qubits = np.int64(36)
        num_bits = np.int64(4)
        num_registers = np.int64(2)
        register_data = {"q": [0, 1, 2]}

        def operation_statistics(self) -> FakeOpStats:
            return FakeOpStats()

        def to_file(self, path: str, format: str = "kmx") -> None:
            Path(path).write_text("REGISTER q 3\nCCX 0 1 2\nZ_POW 0 0.125\n", encoding="utf-8")

    fake_kickmix = types.ModuleType("kickmix")
    fake_kickmix.Circuit = types.SimpleNamespace(from_file=lambda p, format="kmb": FakeCircuit())
    monkeypatch.setitem(sys.modules, "kickmix", fake_kickmix)

    rc = main(["--work-dir", str(tmp_path), "--manifest", str(manifest)])
    assert rc == 0
    out_json = json.loads((tmp_path / "analysis" / "VERIFIER_ANATOMY.json").read_text(encoding="utf-8"))
    inv = out_json["candidates"]["invsqrt"][0]
    assert inv["operation_statistics"]["num_toffoli_like"] == 42
    assert inv["operation_statistics"]["num_z_pow_lvl4"] == 33
    assert inv["op_counts"]["CCX"] == 1
