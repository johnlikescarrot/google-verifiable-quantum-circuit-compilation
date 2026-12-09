"""Tests for the Kaggle-independent verifier restore path."""

from __future__ import annotations

import io
import tarfile
from pathlib import Path

from vqcc.kaggle_client import COMPETITION_ESSENTIAL_FILES
from vqcc.restore_verifiers import (
    extract_members,
    missing_members,
    restore,
)


def _make_bundle(path: Path, members: list[str], prefix: str = "") -> None:
    with tarfile.open(path, "w:gz") as tar:
        for name in members:
            data = f"# {name}\n".encode()
            info = tarfile.TarInfo(name=f"{prefix}{name}")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))


def test_missing_members_flags_absent_and_empty(tmp_path: Path) -> None:
    root = tmp_path / "competition"
    root.mkdir()
    (root / COMPETITION_ESSENTIAL_FILES[0]).parent.mkdir(parents=True, exist_ok=True)
    (root / COMPETITION_ESSENTIAL_FILES[0]).write_text("x")
    # one present-but-empty file must still count as missing
    second = COMPETITION_ESSENTIAL_FILES[1]
    (root / second).parent.mkdir(parents=True, exist_ok=True)
    (root / second).write_bytes(b"")

    missing = missing_members(root)
    assert COMPETITION_ESSENTIAL_FILES[0] not in missing
    assert second in missing
    assert len(missing) == len(COMPETITION_ESSENTIAL_FILES) - 1


def test_extract_members_places_only_requested(tmp_path: Path) -> None:
    bundle = tmp_path / "bundle.tar.gz"
    _make_bundle(bundle, [COMPETITION_ESSENTIAL_FILES[0], COMPETITION_ESSENTIAL_FILES[1]])
    root = tmp_path / "competition"
    root.mkdir()

    placed = extract_members(bundle, root, [COMPETITION_ESSENTIAL_FILES[1]])

    assert placed == [COMPETITION_ESSENTIAL_FILES[1]]
    assert (root / COMPETITION_ESSENTIAL_FILES[1]).is_file()
    assert not (root / COMPETITION_ESSENTIAL_FILES[0]).exists()


def test_extract_handles_wrapped_directory_prefix(tmp_path: Path) -> None:
    bundle = tmp_path / "bundle.tar.gz"
    _make_bundle(bundle, [COMPETITION_ESSENTIAL_FILES[0]], prefix="downloads/competition/")
    root = tmp_path / "competition"
    root.mkdir()

    placed = extract_members(bundle, root, [COMPETITION_ESSENTIAL_FILES[0]])

    assert placed == [COMPETITION_ESSENTIAL_FILES[0]]
    assert (root / COMPETITION_ESSENTIAL_FILES[0]).is_file()


def test_restore_is_a_noop_when_already_complete(tmp_path: Path) -> None:
    root = tmp_path / "competition"
    for name in COMPETITION_ESSENTIAL_FILES:
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("present")

    report = restore(root, use_kaggle=False)

    assert report["complete"] is True
    assert report["action"] == "already_complete"


def test_restore_reports_incomplete_without_layers(tmp_path: Path, monkeypatch) -> None:
    root = tmp_path / "competition"
    root.mkdir()
    # No gh CLI, no asset -> must fail closed, never claim completeness.
    monkeypatch.setattr("vqcc.restore_verifiers._download_release_asset", lambda *a, **k: None)

    report = restore(root, use_kaggle=False)

    assert report["complete"] is False
    assert report["missing_final"] == list(COMPETITION_ESSENTIAL_FILES)


def test_restore_with_bundle_only_fills_the_gap(tmp_path: Path, monkeypatch) -> None:
    root = tmp_path / "competition"
    # the two large members are already cached
    for name in COMPETITION_ESSENTIAL_FILES[:2]:
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("cached")

    bundle = tmp_path / "verifier-bundle.tar.gz"
    _make_bundle(bundle, list(COMPETITION_ESSENTIAL_FILES[2:]))
    monkeypatch.setattr("vqcc.restore_verifiers._download_release_asset", lambda *a, **k: bundle)

    report = restore(root, use_kaggle=False)

    assert report["complete"] is True
    assert missing_members(root) == []
    layers = {layer["layer"]: layer for layer in report["layers"]}
    assert len(layers["release_bundle"]["placed"]) == len(COMPETITION_ESSENTIAL_FILES) - 2


def test_index_matches_flattened_bundle(tmp_path: Path) -> None:
    """A bundle that dropped the ``verifiers/`` root must still match."""
    from vqcc.restore_verifiers import _index_members

    bundle = tmp_path / "flat.tar.gz"
    _make_bundle(bundle, ["dfthcsos/verify.py", "dqi/verify_submission_dqi.py"])

    index = _index_members(bundle)

    assert "verifiers/dfthcsos/verify.py" in index
    assert "verifiers/dqi/verify_submission_dqi.py" in index


def test_index_matches_basename_only_bundle(tmp_path: Path) -> None:
    from vqcc.restore_verifiers import _index_members

    bundle = tmp_path / "bare.tar.gz"
    _make_bundle(bundle, ["verify.py", "dfthc_math.py", "__init__.py"])

    index = _index_members(bundle)

    assert "verifiers/dfthcsos/verify.py" in index
    assert "verifiers/dfthcsos/scoreinfra/dfthc_math.py" in index
    # an ambiguous leaf must not be guessed
    assert len([k for k in index if k.endswith("__init__.py")]) == 0


def test_describe_bundle_reports_inventory(tmp_path: Path) -> None:
    from vqcc.restore_verifiers import describe_bundle

    bundle = tmp_path / "b.tar.gz"
    _make_bundle(bundle, ["verifiers/dqi/verify_submission_dqi.py"])

    info = describe_bundle(bundle)

    assert info["readable"] is True
    assert info["file_count"] == 1
    assert "verifiers/dqi/verify_submission_dqi.py" in info["matched"]
