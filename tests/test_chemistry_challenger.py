from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from vqcc.chemistry_challenger import (
    AssemblySpec,
    PartRef,
    _download_dataset_file,
    _safe_part_path,
    extract_assembly_specs,
    extract_specs_from_catalogues,
    extract_specs_from_compatibility,
)
from vqcc.kaggle_client import BudgetTracker


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def test_safe_part_path_normalizes_kaggle_prefix_and_rejects_traversal() -> None:
    assert _safe_part_path("./parts/angle_k_0.kmb") == "parts/angle_k_0.kmb"
    assert (
        _safe_part_path("/kaggle/input/manwithacat/vqcc-apache-public-circuits/parts/x.npz")
        == "parts/x.npz"
    )
    assert _safe_part_path("../secret.npz") is None
    assert _safe_part_path("parts/../../secret.npz") is None
    assert _safe_part_path("https://example.com/submission.npz") is None


def test_extract_assembly_specs_from_destination_mapping() -> None:
    npz_sha = _sha(b"npz")
    angle_sha = _sha(b"angle")
    obj = {
        "cost": 244000000.0,
        "files": {
            "submission.npz": {
                "path": "factorizations/abcdef123456.npz",
                "sha256": npz_sha,
            },
            "angle_k_0.kmb": {
                "path": "parts/loaders/angle_k_0.kmb",
                "sha256": angle_sha,
            },
            "angle_k_1.kmb": "parts/loaders/angle_k_1.kmb",
        },
    }
    specs = extract_assembly_specs(obj)
    assert len(specs) == 1
    spec = specs[0]
    assert spec.complete
    assert spec.npz == PartRef("factorizations/abcdef123456.npz", npz_sha)
    assert spec.angles[0].sha256 == angle_sha
    assert spec.estimated_cost == 244000000.0


def test_extract_assembly_specs_from_nested_loader_list() -> None:
    obj = {
        "factorization": {"path": "factorizations/f.npz"},
        "loaders": [
            {"k": 0, "path": "parts/loaders/angle_k_0.kmb"},
            {"k": 1, "path": "parts/loaders/angle_k_1.kmb"},
        ],
    }
    specs = extract_assembly_specs(obj)
    assert len(specs) == 1
    assert specs[0].complete
    assert set(specs[0].angles) == {0, 1}


def test_extract_specs_from_catalogues_matches_sha_tokens() -> None:
    npz_sha = "a" * 64
    angle_sha = "b" * 64
    obj = {"factorization": "aaaaaaaaaaaa", "loaders": ["bbbbbbbbbbbb"]}
    angle_rows = [
        {
            "path": "parts/loaders/angle_k_0.kmb",
            "sha256": angle_sha,
            "toffolis": "100",
        },
        {
            "path": "parts/loaders/angle_k_1.kmb",
            "sha256": angle_sha,
            "toffolis": "110",
        },
        {
            "path": "parts/loaders/angle_k_2.kmb",
            "sha256": "c" * 64,
            "toffolis": "1",
        },
    ]
    factorization_rows = [
        {"path": "factorizations/aaaaaaaaaaaa.npz", "sha256": npz_sha, "lambda_eff": "46.8"},
        {"path": "factorizations/cccccccccccc.npz", "sha256": "c" * 64, "lambda_eff": "1.0"},
    ]
    specs = extract_specs_from_catalogues(obj, angle_rows, factorization_rows)
    assert len(specs) == 1
    assert specs[0].complete
    assert specs[0].npz is not None and specs[0].npz.path.endswith("aaaaaaaaaaaa.npz")
    assert set(specs[0].angles) == {0, 1}


def test_extract_specs_from_compatibility_builds_mixed_assembly() -> None:
    npz_sha = "a" * 64
    sha0 = "b" * 64
    sha1 = "c" * 64
    angle_rows = [
        {
            "part_id": "p0",
            "file_sha256": sha0,
            "slot_k": "0",
            "dataset_path": "circuits/chemistry/f0/angle_k_0.kmb",
            "toffoli_per_shot_min": "100",
        },
        {
            "part_id": "p1",
            "file_sha256": sha1,
            "slot_k": "1",
            "dataset_path": "circuits/chemistry/f1/angle_k_1.kmb",
            "toffoli_per_shot_min": "110",
        },
    ]
    factorization_rows = [
        {"npz_sha256": npz_sha, "dataset_path": "factorizations/aaaaaaaaaaaa.npz"}
    ]
    compatibility_rows = [
        {
            "npz_sha256": npz_sha,
            "table_key": "table0",
            "table_label": "T00",
            "tree_match": "True",
            "lambda_eff": "46.8",
            "pass": "True",
        },
        {
            "npz_sha256": npz_sha,
            "table_key": "table1",
            "tree_match": "True",
            "lambda_eff": "1.0",
            "pass": "False",
        },
    ]
    block_rows = [
        {"table_key": "table0", "angle_loader_k": "0", "cheapest_part_id": "p0", "cheapest_toffoli": "100"},
        {"table_key": "table0", "angle_loader_k": "1", "cheapest_part_id": "p1", "cheapest_toffoli": "110"},
    ]
    specs = extract_specs_from_compatibility(
        angle_rows, factorization_rows, compatibility_rows, block_rows, overhead_toffoli=0.0
    )
    assert len(specs) == 1
    spec = specs[0]
    assert spec.complete
    assert spec.npz is not None and spec.npz.sha256 == npz_sha
    assert spec.angles[0].sha256 == sha0
    assert spec.angles[1].sha256 == sha1
    assert spec.estimated_cost == pytest.approx(46.8 * 210 * 405)


def test_download_dataset_file_uses_single_member_api(tmp_path: Path) -> None:
    calls: list[dict[str, object]] = []

    class FakeApi:
        def dataset_download_file(self, dataset: str, **kwargs: object) -> str:
            calls.append({"dataset": dataset, **kwargs})
            target = Path(str(kwargs["path"])) / "parts" / "assembly_best.json"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("{}", encoding="utf-8")
            return str(target)

    class FakeClient:
        def __init__(self) -> None:
            self.api = FakeApi()
            self.work_dir = tmp_path
            self._sleep_fn = lambda _: None
            self.budget = BudgetTracker()

        def authenticate(self) -> FakeApi:
            return self.api

    cache = tmp_path / "cache"
    result = _download_dataset_file(FakeClient(), "owner/data", "parts/assembly_best.json", cache)
    assert result == cache / "parts" / "assembly_best.json"
    assert result.read_text(encoding="utf-8") == "{}"
    assert calls == [
        {
            "dataset": "owner/data",
            "file_name": "parts/assembly_best.json",
            "path": str(cache),
            "quiet": True,
            "unzip": True,
        }
    ]


def test_assembly_spec_requires_contiguous_angle_indices() -> None:
    assert not AssemblySpec(
        name="gap",
        npz=PartRef("factorizations/f.npz"),
        angles={0: PartRef("angle_k_0.kmb"), 2: PartRef("angle_k_2.kmb")},
    ).complete
