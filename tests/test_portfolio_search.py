"""Unit tests for vqcc.portfolio_search (component dedupe, staging, ranking)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from vqcc import REF_COST
from vqcc.harvest import KMB_MAGIC
from vqcc.portfolio_search import (
    Component,
    _group_dfthcsos,
    collect_components,
    stage_components,
)
from vqcc.verifier_runner import compute_gm_score


def _kmb(path: Path, payload: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(KMB_MAGIC + payload)
    return path


def _dfth(directory: Path, angles: int = 12, tag: bytes = b"a") -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    np.savez(directory / "submission.npz", U=np.zeros((1, 1, 1)) + tag[0])
    for i in range(angles):
        (directory / f"angle_k_{i}.kmb").write_bytes(KMB_MAGIC + tag + bytes([i]))
    return directory


def test_group_dfthcsos_requires_npz_and_angles(tmp_path: Path) -> None:
    assert _group_dfthcsos(tmp_path) is None
    d = _dfth(tmp_path / "one", angles=3)
    grouped = _group_dfthcsos(d)
    assert grouped is not None
    fingerprint, angles = grouped
    assert len(angles) == 3
    assert [a.name for a in angles] == ["angle_k_0.kmb", "angle_k_1.kmb", "angle_k_2.kmb"]
    assert len(fingerprint) > 64  # npz hash + per-angle hashes


def test_group_dfthcsos_no_angle_files(tmp_path: Path) -> None:
    d = tmp_path / "empty"
    d.mkdir()
    np.savez(d / "submission.npz", U=np.zeros((1,)))
    assert _group_dfthcsos(d) is None


def test_collect_components_dedupes_identical_artifacts(tmp_path: Path) -> None:
    inv = _kmb(tmp_path / "k1" / "invsqrt.kmb", b"shared")
    dqi = _kmb(tmp_path / "k1" / "dqi.kmb", b"shared-dqi")
    dft = _dfth(tmp_path / "k1" / "dfthcsos")

    report = {
        "assets": [
            {"path": str(inv), "sha256": "INV", "kind": "invsqrt", "ref": "a/one", "score": 33.6},
            {"path": str(inv), "sha256": "INV", "kind": "invsqrt", "ref": "b/two", "score": 33.5},
            {"path": str(dqi), "sha256": "DQI", "kind": "dqi", "ref": "a/one", "score": 33.6},
            {"path": str(dft / "submission.npz"), "sha256": "NPZ", "kind": "dfthcsos_npz", "ref": "a/one", "score": 33.6},
        ]
    }
    pools = collect_components(tmp_path, report, include_sample_submission=False, include_download_dirs=False)
    assert len(pools["invsqrt"]) == 1
    only = next(iter(pools["invsqrt"].values()))
    assert only.kernels == {"a/one", "b/two"}
    assert only.score_hint == 33.6
    assert len(pools["dqi"]) == 1
    assert len(pools["dfthcsos"]) == 1
    assert len(next(iter(pools["dfthcsos"].values())).files) == 12


def test_collect_components_scans_unpacked_zip_tree(tmp_path: Path) -> None:
    outer = tmp_path / "downloads" / "harvest" / "01_x__y"
    _kmb(outer / "invsqrt.kmb", b"inv")
    _kmb(outer / "dqi.kmb", b"dqi")
    _dfth(outer / "dfthcsos", angles=12)
    zip_path = outer / "submission.zip"
    zip_path.write_bytes(b"PK-not-really")
    unpacked = outer / "_unpacked" / "submission"
    _kmb(unpacked / "invsqrt.kmb", b"inv2")
    _kmb(unpacked / "dqi.kmb", b"dqi2")

    report = {"assets": [{"path": str(zip_path), "sha256": "ZIP", "kind": "submission_zip", "ref": "x/y"}]}
    pools = collect_components(tmp_path, report, include_sample_submission=False, include_download_dirs=False)
    assert len(pools["invsqrt"]) == 1
    assert len(pools["dqi"]) == 1
    assert Path(next(iter(pools["invsqrt"].values())).path).parent == unpacked


def test_stage_components_layout(tmp_path: Path) -> None:
    inv = Component("invsqrt", "i", _kmb(tmp_path / "c" / "invsqrt.kmb", b"i"), "src")
    dqi = Component("dqi", "d", _kmb(tmp_path / "c" / "dqi.kmb", b"d"), "src")
    dft_dir = _dfth(tmp_path / "c" / "dfthcsos", angles=11)
    dft = Component("dfthcsos", "f", dft_dir, "src", files=sorted(dft_dir.glob("angle_k_*.kmb")))

    stage = stage_components(inv, dqi, dft, tmp_path / "stage")
    assert (stage / "invsqrt.kmb").read_bytes().startswith(KMB_MAGIC)
    assert (stage / "dqi.kmb").is_file()
    assert (stage / "dfthcsos" / "submission.npz").is_file()
    assert len(list((stage / "dfthcsos").glob("angle_k_*.kmb"))) == 11


def test_stage_components_is_idempotent(tmp_path: Path) -> None:
    inv = Component("invsqrt", "i", _kmb(tmp_path / "c" / "invsqrt.kmb", b"i"), "src")
    dqi = Component("dqi", "d", _kmb(tmp_path / "c" / "dqi.kmb", b"d"), "src")
    dft_dir = _dfth(tmp_path / "c" / "dfthcsos", angles=10)
    dft = Component("dfthcsos", "f", dft_dir, "src", files=sorted(dft_dir.glob("angle_k_*.kmb")))

    stage_components(inv, dqi, dft, tmp_path / "stage")
    stage = stage_components(inv, dqi, dft, tmp_path / "stage")
    assert len(list((stage / "dfthcsos").glob("angle_k_*.kmb"))) == 10


def test_gm_ranking_matches_reference_costs() -> None:
    # the known frontier portfolio: 34.54 x 80.12 x 13.74 -> 33.625
    frontier = {
        "invsqrt": REF_COST["invsqrt"] / 34.539342932441315,
        "dqi": REF_COST["dqi"] / 80.12233876649803,
        "dfthcsos": REF_COST["dfthcsos"] / 13.73787536664029,
    }
    assert abs(compute_gm_score(frontier) - 33.62501) < 1e-4
    better = dict(frontier, invsqrt=frontier["invsqrt"] * 0.9)
    assert compute_gm_score(better) > compute_gm_score(frontier)


def test_collect_components_includes_sample_submission(tmp_path: Path) -> None:
    sample = tmp_path / "downloads" / "competition" / "sample_submission"
    _kmb(sample / "invsqrt.kmb", b"sample-inv")
    _kmb(sample / "dqi.kmb", b"sample-dqi")
    _dfth(sample / "dfthcsos", angles=10)
    pools = collect_components(
        tmp_path, {}, include_sample_submission=True, include_download_dirs=False
    )
    assert len(pools["invsqrt"]) == 1
    assert next(iter(pools["invsqrt"].values())).source == "sample_submission"
    assert len(pools["dfthcsos"]) == 1


def test_extract_zip_subset_keeps_only_portfolio_members(tmp_path: Path) -> None:
    import zipfile

    from vqcc.portfolio_search import _extract_zip_subset

    zpath = tmp_path / "submission.zip"
    with zipfile.ZipFile(zpath, "w") as zf:
        zf.writestr("invsqrt.kmb", KMB_MAGIC + b"i")
        zf.writestr("dqi.kmb", KMB_MAGIC + b"d")
        zf.writestr("dfthcsos/submission.npz", b"npzbytes")
        zf.writestr("dfthcsos/angle_k_0.kmb", KMB_MAGIC + b"a0")
        zf.writestr("dfthcsos/angle_k_1.kmb", KMB_MAGIC + b"a1")
        zf.writestr("other/big.kmb", KMB_MAGIC + b"x")
        zf.writestr("notes.txt", b"hello")
    dest = tmp_path / "out"
    dest.mkdir()
    n = _extract_zip_subset(zpath, dest)
    assert n == 5
    assert (dest / "invsqrt.kmb").is_file()
    assert (dest / "dqi.kmb").is_file()
    assert len(list((dest / "dfthcsos").glob("angle_k_*.kmb"))) == 2
    assert not (dest / "notes.txt").exists()
    assert not (dest / "other").exists()
