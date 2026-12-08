"""Unit tests for vqcc.harvest (artifact classification, selection, staging)."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import numpy as np

from vqcc.harvest import (
    KMB_MAGIC,
    KIND_DFT_ANGLE,
    KIND_DFT_NPZ,
    KIND_DQI,
    KIND_INVSQRT,
    KIND_ZIP,
    HarvestBudget,
    build_zip_from_selection,
    classify_asset,
    is_interesting,
    select_portfolio,
    sniff_kmb,
    sniff_npz,
)

GOOD = "33.62521"


def _kmb(path: Path, payload: bytes = b"circuit-bytes") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(KMB_MAGIC + payload)
    return path


def _npz(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(
        path,
        U=np.zeros((9, 127, 76)),
        W=np.zeros((9, 127, 45)),
        H2_I=np.zeros((9, 45)),
        H1_I=np.zeros((0,)),
        Hsym_lower=np.zeros((2926,)),
        tree_edges=np.zeros((75, 2), dtype=np.int64),
        angle_words=np.zeros((1219, 75), dtype=np.int64),
    )
    return path


def test_classify_asset_kinds() -> None:
    assert classify_asset("submission.zip") == KIND_ZIP
    assert classify_asset("invsqrt.kmb") == KIND_INVSQRT
    assert classify_asset("submission/invsqrt.kmx") == KIND_INVSQRT
    assert classify_asset("dqi.kmb") == KIND_DQI
    assert classify_asset("submission/dqi.kmb") == KIND_DQI
    assert classify_asset("dfthcsos/submission.npz") == KIND_DFT_NPZ
    assert classify_asset("dfthcsos/angle_k_7.kmb") == KIND_DFT_ANGLE
    assert classify_asset("tightness_audit.json") == "aux"


def test_is_interesting_filters_binary_noise() -> None:
    assert is_interesting("submission.zip") is True
    assert is_interesting("dfthcsos/angle_k_0.kmb") is True
    assert is_interesting("verification.json") is True
    assert is_interesting("some_big_table.parquet") is False


def test_sniff_kmb_detects_magic(tmp_path: Path) -> None:
    good = _kmb(tmp_path / "invsqrt.kmb")
    bad = tmp_path / "dqi.kmb"
    bad.write_bytes(b"not-a-kickmix-file")
    assert sniff_kmb(good)["kmb_v2_magic"] is True
    assert sniff_kmb(bad)["kmb_v2_magic"] is False


def test_sniff_npz_lists_arrays(tmp_path: Path) -> None:
    p = _npz(tmp_path / "submission.npz")
    info = sniff_npz(p)
    assert set(info["arrays"]) >= {"U", "W", "H2_I", "Hsym_lower"}
    assert info["arrays"]["U"] == [9, 127, 76]


def _entry(path: Path, ref: str, score: str, root: Path) -> dict:
    from vqcc.harvest import fingerprint

    rel = path.relative_to(root).as_posix()
    rec = fingerprint(path, rel_name=rel)
    rec.update({"ref": ref, "score": float(score), "group": path.parent.relative_to(root).as_posix()})
    return rec


def test_select_portfolio_prefers_consensus_and_support(tmp_path: Path) -> None:
    root = tmp_path
    assets: list[dict] = []
    # Two kernels share the same invsqrt/dqi/npz/angle family (reference portfolio).
    for ref, score in (("a/one", GOOD), ("b/two", "33.62")):
        base = root / "downloads" / "harvest" / ref.replace("/", "__")
        assets.append(_entry(_kmb(base / "invsqrt.kmb", b"same"), ref, score, root))
        assets.append(_entry(_kmb(base / "dqi.kmb", b"dqi-same", ), ref, score, root))
        assets.append(_entry(_npz(base / "dfthcsos" / "submission.npz"), ref, score, root))
        for k in range(12):
            assets.append(
                _entry(_kmb(base / "dfthcsos" / f"angle_k_{k}.kmb", b"angle"), ref, score, root)
            )

    sel = select_portfolio(assets)
    assert sel["ready"] is True
    assert sel["blockers"] == []
    assert sel["invsqrt"]["support"] == 2
    assert sel["dfthcsos_angles"]["count"] == 12
    assert sel["dfthcsos_angles"]["contiguous"] is True


def test_select_portfolio_flags_missing_invsqrt(tmp_path: Path) -> None:
    root = tmp_path
    base = root / "downloads" / "harvest" / "a__one"
    assets = [
        _entry(_kmb(base / "dqi.kmb"), "a/one", GOOD, root),
        _entry(_npz(base / "dfthcsos" / "submission.npz"), "a/one", GOOD, root),
    ]
    for k in range(10):
        assets.append(_entry(_kmb(base / "dfthcsos" / f"angle_k_{k}.kmb"), "a/one", GOOD, root))
    sel = select_portfolio(assets)
    assert sel["ready"] is False
    assert any("invsqrt" in b for b in sel["blockers"])


def test_select_portfolio_rejects_non_contiguous_angles(tmp_path: Path) -> None:
    root = tmp_path
    base = root / "downloads" / "harvest" / "a__one"
    assets = [
        _entry(_kmb(base / "invsqrt.kmb"), "a/one", GOOD, root),
        _entry(_kmb(base / "dqi.kmb"), "a/one", GOOD, root),
        _entry(_npz(base / "dfthcsos" / "submission.npz"), "a/one", GOOD, root),
    ]
    for k in (0, 1, 2, 3, 4, 5, 6, 8, 9, 10):
        assets.append(_entry(_kmb(base / "dfthcsos" / f"angle_k_{k}.kmb"), "a/one", GOOD, root))
    sel = select_portfolio(assets)
    assert sel["ready"] is False
    assert any("contiguous" in b for b in sel["blockers"])


def test_build_zip_from_selection_roundtrips(tmp_path: Path) -> None:
    root = tmp_path
    base = root / "downloads" / "harvest" / "a__one"
    assets = [
        _entry(_kmb(base / "invsqrt.kmb"), "a/one", GOOD, root),
        _entry(_kmb(base / "dqi.kmb"), "a/one", GOOD, root),
        _entry(_npz(base / "dfthcsos" / "submission.npz"), "a/one", GOOD, root),
    ]
    for k in range(10):
        assets.append(_entry(_kmb(base / "dfthcsos" / f"angle_k_{k}.kmb"), "a/one", GOOD, root))
    sel = select_portfolio(assets)
    out = build_zip_from_selection(sel, root / "artifacts" / "submission.zip")

    with zipfile.ZipFile(out) as zf:
        names = set(zf.namelist())
        assert zf.testzip() is None
    assert "invsqrt.kmb" in names
    assert "dqi.kmb" in names
    assert "dfthcsos/submission.npz" in names
    assert sum(1 for n in names if n.startswith("dfthcsos/angle_k_")) == 10


def test_selection_json_is_serialisable(tmp_path: Path) -> None:
    root = tmp_path
    base = root / "downloads" / "harvest" / "a__one"
    assets = [
        _entry(_kmb(base / "invsqrt.kmb"), "a/one", GOOD, root),
        _entry(_kmb(base / "dqi.kmb"), "a/one", GOOD, root),
        _entry(_npz(base / "dfthcsos" / "submission.npz"), "a/one", GOOD, root),
    ]
    for k in range(10):
        assets.append(_entry(_kmb(base / "dfthcsos" / f"angle_k_{k}.kmb"), "a/one", GOOD, root))
    sel = select_portfolio(assets)
    payload = json.loads(json.dumps(sel))
    assert payload["ready"] is True


def test_harvest_budget_guards(tmp_path: Path) -> None:
    budget = HarvestBudget(max_total_bytes=10, min_free_bytes=0)
    ok, _ = budget.allow(tmp_path, 100)
    assert ok is False
    ok2, _ = budget.allow(tmp_path, 1)
    assert ok2 is True


def test_select_portfolio_accepts_records_with_npz_sniff(tmp_path: Path) -> None:
    """Downloaded assets must carry a sniff, or the npz candidate is never usable.

    Regression: ``harvest_outputs`` recorded only hash/size, so
    ``select_portfolio``'s ``_ok()`` gate rejected every ``submission.npz`` and the
    consensus selection always returned ``ready=False``.
    """
    import numpy as np

    npz = tmp_path / "submission.npz"
    np.savez(npz, U=np.zeros((2, 2, 2)), W=np.zeros((2, 2, 2)))
    assets = [
        {
            "name": "submission/dfthcsos/submission.npz",
            "path": str(npz),
            "sha256": "n" * 64,
            "size_bytes": npz.stat().st_size,
            "ref": "a/one",
            "kind": KIND_DFT_NPZ,
            "sniff": {"arrays": {"U": [2, 2, 2]}},
        },
        {
            "name": "submission/invsqrt.kmb",
            "path": str(tmp_path / "invsqrt.kmb"),
            "sha256": "i" * 64,
            "size_bytes": 10,
            "ref": "a/one",
            "kind": KIND_INVSQRT,
            "sniff": {"kmb_v2_magic": True},
        },
        {
            "name": "submission/dqi.kmb",
            "path": str(tmp_path / "dqi.kmb"),
            "sha256": "d" * 64,
            "size_bytes": 10,
            "ref": "a/one",
            "kind": KIND_DQI,
            "sniff": {"kmb_v2_magic": True},
        },
    ] + [
        {
            "name": f"submission/dfthcsos/angle_k_{i}.kmb",
            "path": str(tmp_path / f"angle_k_{i}.kmb"),
            "sha256": f"{i}" * 64,
            "size_bytes": 10,
            "ref": "a/one",
            "kind": KIND_DFT_ANGLE,
            "sniff": {"kmb_v2_magic": True},
        }
        for i in range(10)
    ]
    selection = select_portfolio(assets)
    assert selection["dfthcsos_npz"] is not None
    assert "missing usable dfthcsos/submission.npz" not in selection["blockers"]
