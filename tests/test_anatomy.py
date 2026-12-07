"""Unit tests for vqcc.anatomy."""

from __future__ import annotations

import json
from pathlib import Path

from vqcc.anatomy import build_anatomy, render_markdown, summarize_verifiers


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
