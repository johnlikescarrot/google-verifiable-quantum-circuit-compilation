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

    sel = select_portfolio(assets, require_archive=False)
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
    sel = select_portfolio(assets, require_archive=False)
    out = build_zip_from_selection(
        sel, root / "artifacts" / "submission.zip", prefer_merged=False
    )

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
    sel = select_portfolio(assets, require_archive=False)
    payload = json.loads(json.dumps(sel))
    assert payload["ready"] is True


def test_harvest_budget_guards(tmp_path: Path) -> None:
    budget = HarvestBudget(max_total_bytes=10, min_free_bytes=0)
    ok, _ = budget.allow(tmp_path, 100)
    assert ok is False
    ok2, _ = budget.allow(tmp_path, 1)
    assert ok2 is True


def _write_submission_zip(
    path: Path,
    *,
    inv: bytes = b"inv",
    dqi: bytes = b"dqi",
    angles: int = 15,
    compress: bool = False,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = zipfile.ZIP_DEFLATED if compress else zipfile.ZIP_STORED
    with zipfile.ZipFile(path, "w", compression=mode) as zf:
        zf.writestr("invsqrt.kmb", KMB_MAGIC + inv)
        zf.writestr("dqi.kmb", KMB_MAGIC + dqi)
        zf.writestr("dfthcsos/submission.npz", b"PK\x03\x04npz")
        for k in range(angles):
            zf.writestr(f"dfthcsos/angle_k_{k}.kmb", KMB_MAGIC + bytes([k]))
    return path


def test_describe_archive_validates_components(tmp_path: Path) -> None:
    from vqcc.harvest import describe_archive

    good = describe_archive(_write_submission_zip(tmp_path / "good.zip"))
    assert good["valid"] is True
    assert good["angle_count"] == 15
    assert good["angles_contiguous"] is True

    bad_path = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad_path, "w") as zf:
        zf.writestr("invsqrt.kmb", b"x")
        zf.writestr("dfthcsos/angle_k_0.kmb", b"x")
        zf.writestr("dfthcsos/angle_k_2.kmb", b"x")
    bad = describe_archive(bad_path)
    assert bad["valid"] is False
    assert bad["has_dqi"] is False
    assert bad["angles_contiguous"] is False


def test_choose_source_archive_prefers_latest_and_valid(tmp_path: Path) -> None:
    from vqcc.harvest import choose_source_archive, fingerprint

    root = tmp_path
    old = _write_submission_zip(root / "downloads/harvest/01_old/submission.zip", inv=b"old")
    new = _write_submission_zip(root / "downloads/harvest/02_new/submission.zip", inv=b"new")
    broken = _write_submission_zip(root / "downloads/harvest/03_broken/submission.zip", angles=0)

    assets = []
    for path, ref, last_run in (
        (old, "a/old", "2026-12-01T00:00:00Z"),
        (new, "b/new", "2026-12-07T00:00:00Z"),
        (broken, "c/broken", "2026-12-08T00:00:00Z"),
    ):
        rec = fingerprint(path, rel_name=path.relative_to(root).as_posix())
        rec.update({"ref": ref, "score": 33.6, "last_run": last_run, "group": str(path.parent)})
        assets.append(rec)

    picked = choose_source_archive(assets)
    assert picked is not None
    # all three have support 1: recency breaks the tie, but the broken one never wins
    assert picked["ref"] == "b/new"
    assert picked["archive"]["valid"] is True


def test_merged_archive_roundtrip_preserves_members(tmp_path: Path) -> None:
    from vqcc.harvest import build_zip_from_selection, fingerprint, select_portfolio

    root = tmp_path
    base = root / "downloads/harvest/01_src"
    src = _write_submission_zip(base / "submission.zip")
    assets = [fingerprint(src, rel_name="downloads/harvest/01_src/submission.zip")]
    assets[0].update({"ref": "a/src", "score": 33.6252, "last_run": "2026-12-07T00:00:00Z", "group": str(base)})
    sel = select_portfolio(assets)
    # an archive that carries every component is itself sufficient evidence
    assert sel["source_archive"]["ref"] == "a/src"
    assert sel["ready"] is True
    assert sel["invsqrt"]["member"] == "invsqrt.kmb"
    assert sel["dfthcsos_angles"]["count"] == 15

    out = build_zip_from_selection(sel, root / "artifacts" / "submission.zip")
    with zipfile.ZipFile(out) as zf:
        names = {n for n in zf.namelist()}
    assert "invsqrt.kmb" in names and "dqi.kmb" in names
    assert "dfthcsos/submission.npz" in names
    assert sum(1 for n in names if n.startswith("dfthcsos/angle_k_")) == 15


def test_consensus_support_beats_recency_for_components(tmp_path: Path) -> None:
    from vqcc.harvest import fingerprint, select_portfolio

    root = tmp_path
    recs = []
    # three kernels publish the identical blob (consensus) ...
    for rank, path in enumerate(("01_a", "02_b", "03_c"), start=1):
        p = _kmb(root / f"downloads/harvest/{path}/invsqrt.kmb", b"consensus")
        rec = fingerprint(p, rel_name=p.relative_to(root).as_posix())
        rec.update({"ref": f"x/{path}", "score": 33.0, "last_run": "2026-12-01T00:00:00Z", "group": str(p.parent)})
        recs.append(rec)
    # ... and one newer kernel publishes a different blob
    solo = _kmb(root / "downloads/harvest/04_d/invsqrt.kmb", b"solo")
    rec = fingerprint(solo, rel_name=solo.relative_to(root).as_posix())
    rec.update({"ref": "x/04_d", "score": 33.9, "last_run": "2026-12-07T00:00:00Z", "group": str(solo.parent)})
    recs.append(rec)

    sel = select_portfolio(recs, require_archive=False)
    assert sel["invsqrt"]["support"] == 3
    assert sel["invsqrt"]["path"].endswith("01_a/invsqrt.kmb")


def test_deflated_source_archive_is_decompressed_on_staging(tmp_path: Path) -> None:
    from vqcc.harvest import build_zip_from_selection, describe_archive, fingerprint, select_portfolio

    root = tmp_path
    base = root / "downloads/harvest/01_src"
    src = _write_submission_zip(base / "submission.zip", compress=True, angles=15)
    # sanity: the reference archive style (deflated) is still structurally valid
    assert describe_archive(src)["valid"] is True
    rec = fingerprint(src, rel_name="downloads/harvest/01_src/submission.zip")
    rec.update({"ref": "a/src", "score": 33.6252, "last_run": "2026-12-07T00:00:00Z", "group": str(base)})
    sel = select_portfolio([rec])
    out = build_zip_from_selection(sel, root / "artifacts" / "submission.zip")
    with zipfile.ZipFile(out) as zf:
        assert zf.read("invsqrt.kmb") == KMB_MAGIC + b"inv"
        assert zf.testzip() is None


def test_nested_submission_prefix_is_normalised_on_staging(tmp_path: Path) -> None:
    """Kernels that publish `submission/invsqrt.kmb` must still stage to the root layout."""
    from vqcc.harvest import build_zip_from_selection, fingerprint, select_portfolio

    root = tmp_path
    base = root / "downloads/harvest/01_src"
    archive = base / "submission.zip"
    archive.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("submission/invsqrt.kmb", KMB_MAGIC + b"inv")
        zf.writestr("submission/dqi.kmb", KMB_MAGIC + b"dqi")
        zf.writestr("submission/dfthcsos/submission.npz", b"PK\x03\x04npz")
        for k in range(15):
            zf.writestr(f"submission/dfthcsos/angle_k_{k}.kmb", KMB_MAGIC + bytes([k]))

    rec = fingerprint(archive, rel_name=archive.relative_to(root).as_posix())
    rec.update({"ref": "a/src", "score": 33.6252, "last_run": "2026-12-07T00:00:00Z", "group": str(base)})
    sel = select_portfolio([rec])
    assert sel["ready"] is True
    assert sel["source_archive"]["archive"]["has_invsqrt"] is True

    out = build_zip_from_selection(sel, root / "artifacts" / "submission.zip")
    with zipfile.ZipFile(out) as zf:
        names = set(zf.namelist())
        assert zf.read("invsqrt.kmb") == KMB_MAGIC + b"inv"
    assert "invsqrt.kmb" in names and "dqi.kmb" in names
    assert "dfthcsos/submission.npz" in names
    assert not any(n.startswith("submission/") for n in names)
    assert sum(1 for n in names if n.startswith("dfthcsos/angle_k_")) == 15


def test_enrich_archive_records_reattaches_paths(tmp_path: Path) -> None:
    from vqcc.harvest import enrich_archive_records

    root = tmp_path
    base = root / "downloads" / "harvest" / "01_x__y"
    src = _write_submission_zip(base / "submission.zip")
    report = {
        "assets": [
            {
                "name": "submission.zip",
                "kind": "submission_zip",
                # committed selections carry runner-relative paths (possibly stale)
                "path": "downloads/harvest/01_x__y/submission.zip",
                "sha256": "deadbeef",
                "size_bytes": src.stat().st_size,
                "ref": "x/y",
                "rank": 1,
                "score": 33.6,
                "last_run": "2026-12-07T00:00:00Z",
                "group": "downloads/harvest/01_x__y",
            }
        ]
    }
    refreshed = enrich_archive_records(report, root)
    assert len(refreshed) == 1
    assert refreshed[0]["archive"]["valid"] is True
    assert Path(refreshed[0]["path"]).is_file()


def test_archive_pool_exposes_partial_archives(tmp_path: Path) -> None:
    from vqcc.harvest import fingerprint, select_portfolio

    root = tmp_path
    base = root / "downloads/harvest/01_partial"
    archive = base / "submission.zip"
    archive.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("submission/dfthcsos/submission.npz", b"PK\x03\x04npz")
        for k in range(15):
            zf.writestr(f"submission/dfthcsos/angle_k_{k}.kmb", KMB_MAGIC + bytes([k]))
    rec = fingerprint(archive, rel_name=archive.relative_to(root).as_posix())
    rec.update({"ref": "a/partial", "score": 33.0, "last_run": "x", "group": str(base)})

    sel = select_portfolio([rec], require_archive=False)
    assert sel["archive_pool"], "partial archives must be listed for reuse"
    assert sel["archive_pool"][0]["archive"]["has_npz"] is True
    assert sel["archive_pool"][0]["archive"]["has_invsqrt"] is False
    # the npz inside the archive is still usable evidence
    assert sel["dfthcsos_npz"]["member"] == "submission/dfthcsos/submission.npz"
