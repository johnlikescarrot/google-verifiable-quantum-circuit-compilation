"""Tests for dataset-published circuit components (no Kaggle, no kickmix)."""

from __future__ import annotations

import lzma
from pathlib import Path

import pytest

from vqcc.dataset_components import (
    Materializer,
    canonical_member_name,
    component_task,
    discover_components,
)
from vqcc.portfolio_search import Component, collect_components, stage_components


@pytest.mark.parametrize(
    "name,expected",
    [
        ("invsqrt.kmb", "invsqrt.kmb"),
        ("invsqrt_v2.kmb", "invsqrt.kmb"),
        ("invsqrt.kmb.xz", "invsqrt.kmb"),
        ("dqi.kmb", "dqi.kmb"),
        ("dqi.kmb.xz", "dqi.kmb"),
        ("dqi_best.kmb", "dqi.kmb"),
        ("dfthcsos__submission.npz", "submission.npz"),
        ("dfthcsos/submission.npz", "submission.npz"),
        ("dfthcsos__angle_k_3.kmb", "angle_k_3.kmb"),
        ("dfthcsos__angle_k_07.kmb", "angle_k_7.kmb"),
        ("angle_k_12.kmb", "angle_k_12.kmb"),
        ("dfthcsos__angle_k_4.kmb.xz", "angle_k_4.kmb"),
        ("README.md", None),
        ("solution.py", None),
    ],
)
def test_canonical_member_name(name: str, expected: str | None) -> None:
    assert canonical_member_name(name) == expected


def test_component_task() -> None:
    assert component_task("invsqrt.kmb") == "invsqrt"
    assert component_task("dqi.kmb") == "dqi"
    assert component_task("submission.npz") == "dfthcsos"
    assert component_task("angle_k_0.kmb") == "dfthcsos"


def _write_family(root: Path, prefix: str, n_angles: int = 3, compress: bool = False) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / f"{prefix}submission.npz").write_bytes(b"npz-" + prefix.encode())
    for k in range(n_angles):
        payload = f"angle-{prefix}-{k}".encode()
        target = root / f"{prefix}angle_k_{k}.kmb"
        if compress:
            target = target.with_suffix(".kmb.xz")
            target.write_bytes(lzma.compress(payload))
        else:
            target.write_bytes(payload)


def test_discover_flat_dataset_family(tmp_path: Path) -> None:
    dataset = tmp_path / "downloads" / "datasets" / "owner__slug"
    _write_family(dataset, "dfthcsos__", n_angles=4)
    (dataset / "invsqrt.kmb").write_bytes(b"inv")
    (dataset / "dqi.kmb.xz").write_bytes(lzma.compress(b"dqi-payload"))
    (dataset / "README.md").write_text("ignore me")

    found = discover_components(
        [dataset], materializer=Materializer(cache_dir=tmp_path / "cache")
    )

    assert len(found["invsqrt"]) == 1
    assert found["invsqrt"][0]["member"] == "invsqrt.kmb"
    assert len(found["dqi"]) == 1
    assert found["dqi"][0]["path"].read_bytes() == b"dqi-payload"
    assert len(found["dfthcsos"]) == 1
    family = found["dfthcsos"][0]
    assert [m for m, _ in family["angles"]] == ["angle_k_0.kmb", "angle_k_1.kmb", "angle_k_2.kmb", "angle_k_3.kmb"]


def test_two_families_in_one_flat_dir_stay_separate(tmp_path: Path) -> None:
    dataset = tmp_path / "datasets" / "mixed"
    _write_family(dataset, "dfthcsos__", n_angles=3)
    _write_family(dataset, "alt__", n_angles=3)

    found = discover_components(
        [dataset], materializer=Materializer(cache_dir=tmp_path / "cache")
    )
    assert len(found["dfthcsos"]) == 2
    for family in found["dfthcsos"]:
        assert len(family["angles"]) == 3


def test_materializer_refuses_oversized_member(tmp_path: Path) -> None:
    blob = tmp_path / "dqi.kmb.xz"
    blob.write_bytes(lzma.compress(b"x" * 4096))
    mat = Materializer(cache_dir=tmp_path / "cache", max_bytes=16)
    assert mat.resolve(blob) is None
    assert mat.skipped and mat.skipped[0]["reason"] == "decompress_failed"


def test_collect_components_reads_extra_roots(tmp_path: Path) -> None:
    dataset = tmp_path / "downloads" / "datasets" / "atlas"
    _write_family(dataset, "dfthcsos__", n_angles=2)
    (dataset / "invsqrt.kmb").write_bytes(b"inv")
    (dataset / "dqi.kmb").write_bytes(b"dqi")

    pools = collect_components(
        tmp_path,
        {},
        extra_roots=[dataset],
        materializer=Materializer(cache_dir=tmp_path / "cache"),
    )

    assert len(pools["invsqrt"]) == 1
    assert len(pools["dqi"]) == 1
    assert len(pools["dfthcsos"]) == 1
    comp = next(iter(pools["dfthcsos"].values()))
    assert len(comp.files) == 2


def test_stage_components_normalises_dataset_names(tmp_path: Path) -> None:
    src = tmp_path / "atlas"
    _write_family(src, "dfthcsos__", n_angles=3)
    inv = tmp_path / "invsqrt.kmb"
    inv.write_bytes(b"inv")
    dqi = tmp_path / "dqi.kmb"
    dqi.write_bytes(b"dqi")

    comp = Component(task="dfthcsos", key="k", path=src, source="atlas")
    comp.npz_name = "dfthcsos__submission.npz"
    comp.files = sorted(src.glob("dfthcsos__angle_k_*.kmb"))
    stage = stage_components(
        Component(task="invsqrt", key="i", path=inv, source="atlas"),
        Component(task="dqi", key="d", path=dqi, source="atlas"),
        comp,
        tmp_path / "stage",
    )

    assert (stage / "invsqrt.kmb").is_file()
    assert (stage / "dqi.kmb").is_file()
    assert (stage / "dfthcsos" / "submission.npz").is_file()
    assert sorted(p.name for p in (stage / "dfthcsos").glob("angle_k_*.kmb")) == [
        "angle_k_0.kmb",
        "angle_k_1.kmb",
        "angle_k_2.kmb",
    ]


class _FlakyClient:
    """Client stub: fails the first pass with 429-shaped results, then succeeds."""

    def __init__(self) -> None:
        from types import SimpleNamespace

        self.calls = 0
        self.budget = SimpleNamespace(downloaded_bytes=0)
        self._ns = SimpleNamespace

    def download_auxiliary_sources(self, entries, **kwargs):  # type: ignore[no-untyped-def]
        self.calls += 1
        ref = entries[0]["data_sources"]["datasets"][0]
        if self.calls == 1:
            return {"datasets": [{"ref": ref, "status": "skipped_time_budget", "reason": "429"}], "kernels": []}
        return {"datasets": [{"ref": ref, "status": "ok", "files": ["x"]}], "kernels": []}


def test_dataset_fetch_retries_until_every_source_lands() -> None:
    from vqcc.dataset_fetch import fetch

    client = _FlakyClient()
    receipt = fetch(
        ["owner/slug"],
        max_source_bytes=10,
        max_total_bytes=10,
        max_seconds=1,
        attempts=3,
        sleep_fn=lambda _s: None,
        client=client,  # type: ignore[arg-type]
    )
    assert client.calls == 2
    assert receipt["datasets"][0]["status"] == "ok"
    assert receipt["requested"] == ["owner/slug"]
