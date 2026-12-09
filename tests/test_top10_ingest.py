"""Tests for the top-10 entry ingest (pure: no network, no Kaggle token).

The ingest turns a downloaded kernel tree into a git-committable text snapshot.
Two properties matter and are pinned here:

* notebooks are copied verbatim **and** flattened to readable Python;
* binaries (``.kmb``/``.npz``/``.zip``) are hashed and listed but never copied,
  so a repository that hosts the study cannot accidentally grow by gigabytes.
"""

from __future__ import annotations

import json
from pathlib import Path

from vqcc import top10_ingest as t


def _notebook(cells: list[str]) -> dict:
    return {
        "cells": [{"cell_type": "code", "source": [c], "metadata": {}} for c in cells],
        "metadata": {},
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def _make_entry(root: Path, name: str = "01_owner__slug") -> Path:
    entry = root / "downloads" / "top10" / name
    (entry / "output").mkdir(parents=True)
    (entry / "input").mkdir(parents=True)
    (entry / "kernel-metadata.json").write_text(
        json.dumps(
            {
                "id": "owner/slug",
                "title": "LM 33.62524 apex submission",
                "code_file": "slug.ipynb",
                "competition_sources": ["google-verifiable-quantum-circuit-compilation"],
                "dataset_sources": ["someone/a-dataset"],
                "kernel_sources": [],
                "model_sources": [],
            }
        ),
        encoding="utf-8",
    )
    nb = _notebook(["import json\nprint('33.62524')", "x = 1 + 1"])
    (entry / "slug.ipynb").write_text(json.dumps(nb), encoding="utf-8")
    (entry / "slug.log").write_text("done\n" * 10, encoding="utf-8")
    (entry / "output" / "receipt.json").write_text('{"rows": 3}\n', encoding="utf-8")
    (entry / "output" / "invsqrt.kmb").write_bytes(b"\xd7P\xc7\xd5" + b"\x00" * 64)
    (entry / "output" / "dfthcsos").mkdir()
    (entry / "output" / "dfthcsos" / "submission.npz").write_bytes(b"PK\x03\x04bins")
    (entry / "output" / "dfthcsos" / "angle_k_1.kmb").write_bytes(b"\xd7P\xc7\xd5" + b"\x01" * 32)
    (entry / "input" / "notes.md").write_text("# notes\n", encoding="utf-8")
    return entry


def test_flatten_notebook_marks_cells() -> None:
    flat = t.flatten_notebook(_notebook(["a = 1", "b = 2"]))
    assert "# %% [cell 1: code]" in flat
    assert "# %% [cell 2: code]" in flat
    assert "a = 1" in flat and "b = 2" in flat


def test_ingest_copies_text_and_refuses_binaries(tmp_path: Path) -> None:
    entry = _make_entry(tmp_path)
    out = tmp_path / "analysis" / "top10_entries"
    rec = t.ingest_entry(entry, out, max_text_bytes=64 * 1024)

    dest = out / "01_owner__slug"
    assert (dest / "metadata.json").is_file()
    assert (dest / "notebook.ipynb").is_file()
    assert (dest / "notebook.py").is_file()
    assert (dest / "run.log").is_file()
    assert (dest / "output" / "receipt.json").is_file()
    assert (dest / "input" / "notes.md").is_file()

    # binaries are never copied into git
    assert not list(dest.rglob("*.kmb"))
    assert not list(dest.rglob("*.npz"))

    names = {f["name"] for f in rec["files"]}
    assert {"invsqrt.kmb", "submission.npz", "angle_k_1.kmb"} <= names
    binaries = [f for f in rec["files"] if f["name"].endswith((".kmb", ".npz"))]
    assert all(f["copied"] is False for f in binaries)
    assert all(f["reason"] == "binary_not_committed" for f in binaries)
    assert all(len(f["sha256"]) == 64 for f in binaries)

    assert rec["ref"] == "owner/slug"
    assert rec["rank"] == 1
    assert rec["sources"]["datasets"] == ["someone/a-dataset"]
    assert rec["cells"] == 2
    # claimed score comes from the notebook text, never from a hash
    assert rec["claimed_score"] == 33.62524


def test_large_text_is_listed_but_not_copied(tmp_path: Path) -> None:
    entry = _make_entry(tmp_path)
    big = entry / "output" / "huge.csv"
    big.write_text("a,b\n" + "1,2\n" * 2000, encoding="utf-8")
    out = tmp_path / "out"
    rec = t.ingest_entry(entry, out, max_text_bytes=1024)
    huge = next(f for f in rec["files"] if f["name"] == "huge.csv")
    assert huge["copied"] is False
    assert str(huge["reason"]).startswith("too_large:")
    assert not (out / "01_owner__slug" / "output" / "huge.csv").exists()


def test_log_is_tail_bounded(tmp_path: Path) -> None:
    entry = _make_entry(tmp_path)
    (entry / "slug.log").write_text("x" * (t.LOG_TAIL_BYTES * 3), encoding="utf-8")
    out = tmp_path / "out"
    rec = t.ingest_entry(entry, out, max_text_bytes=1 << 20)
    text = (out / "01_owner__slug" / "run.log").read_text(encoding="utf-8")
    assert len(text) < t.LOG_TAIL_BYTES + 200
    assert "truncated" in text
    log_rec = next(f for f in rec["files"] if f["name"] == "slug.log")
    assert log_rec["truncated"] is True


def test_index_groups_components_by_sha(tmp_path: Path, monkeypatch) -> None:
    root = tmp_path
    a = _make_entry(root, "01_owner__slug")
    b = _make_entry(root, "02_other__slug")
    out = root / "analysis" / "top10_entries"
    recs = [t.ingest_entry(p, out, max_text_bytes=1 << 20) for p in (a, b)]
    payload = t.write_index(out, recs)

    # identical bytes in both entries collapse to one component
    inv = payload["binary_components"]["invsqrt"]
    assert len(inv) == 1
    assert sorted(inv[0]["ranks"]) == [1, 2]

    readme = (out / "README.md").read_text(encoding="utf-8")
    assert "Top-10 Kaggle code entries" in readme
    assert "33.62524" in readme
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["entry_count"] == 2


def test_main_is_a_no_op_without_a_download_tree(tmp_path: Path) -> None:
    assert t.main(["--top-dir", str(tmp_path / "missing"), "--out-dir", str(tmp_path / "out")]) == 0


def test_discovery_falls_back_to_kernel_metadata(tmp_path: Path) -> None:
    """`downloads/top10` is one of two layouts; both must be found."""
    # other layout: downloads/<rank>_<owner>__<slug>/kernel-metadata.json
    other = tmp_path / "downloads" / "03_owner__slug"
    other.mkdir(parents=True)
    (other / "kernel-metadata.json").write_text(json.dumps({"id": "owner/slug", "title": "t"}))
    (other / "nb.ipynb").write_text(json.dumps(_notebook(["x = 1"])))
    # a decoy inside an unpacked archive must be ignored
    decoy = tmp_path / "downloads" / "03_owner__slug" / "output" / "_unpacked" / "z"
    decoy.mkdir(parents=True)
    (decoy / "kernel-metadata.json").write_text("{}")

    dirs = t._entry_dirs(tmp_path / "downloads" / "top10", search_root=tmp_path / "downloads")
    assert [d.name for d in dirs] == ["03_owner__slug"]

    out = tmp_path / "snap"
    assert t.main([
        "--top-dir", str(tmp_path / "downloads" / "top10"),
        "--out-dir", str(out),
        "--search-root", str(tmp_path / "downloads"),
    ]) == 0
    assert (out / "03_owner__slug" / "notebook.ipynb").is_file()
