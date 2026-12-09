from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

from vqcc.top10_evidence import build_inventory, stage_evidence, verify_stage


def _write(path: Path, data: bytes) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def _manifest(root: Path, *, include_second: bool = True) -> Path:
    entries = []
    refs = ["alice/frontier", "bob/copy"] if include_second else ["alice/frontier"]
    shared_zip = root / "downloads/top10/shared.zip"
    shared_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(shared_zip, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("dqi.kmb", b"decoder")
    for rank, ref in enumerate(refs, 1):
        owner, slug = ref.split("/", 1)
        entry_dir = root / "downloads/top10" / f"{rank:02d}_{owner}__{slug}"
        notebook = entry_dir / f"{slug}.ipynb"
        metadata = entry_dir / "kernel-metadata.json"
        log = entry_dir / f"{slug}.log"
        _write(notebook, b'{"cells": []}\n')
        _write(metadata, b'{"id": "kernel"}\n')
        _write(log, b"verified\n")
        output_zip = entry_dir / "output/submission.zip"
        output_zip.parent.mkdir(parents=True, exist_ok=True)
        output_zip.write_bytes((root / "downloads/top10/shared.zip").read_bytes())
        unpacked = entry_dir / "output/_unpacked/submission/dqi.kmb"
        _write(unpacked, b"decoder")
        entries.append(
            {
                "rank": rank,
                "ref": ref,
                "title": ref,
                "claimed_score": 33.62524,
                "output_status": "ok",
                "notebook_path": notebook.relative_to(root).as_posix(),
                "metadata_path": metadata.relative_to(root).as_posix(),
                "log_path": log.relative_to(root).as_posix(),
                "output_files": [
                    {
                        "name": "submission.zip",
                        "local_path": output_zip.relative_to(root).as_posix(),
                        "size_bytes": output_zip.stat().st_size,
                        "sha256": hashlib.sha256(output_zip.read_bytes()).hexdigest(),
                    }
                ],
            }
        )
    path = root / "analysis/top10_manifest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "competition": "google-verifiable-quantum-circuit-compilation",
                "competition_id": 161954,
                "fetched_at_utc": "2026-12-09T00:00:00+00:00",
                "query": {"limit": len(entries)},
                "entries": entries,
            }
        ),
        encoding="utf-8",
    )
    assert shared_zip
    return path


def test_inventory_marks_unpacked_members_with_container(tmp_path: Path) -> None:
    manifest = _manifest(tmp_path)
    report = build_inventory(tmp_path, manifest)
    assert report["entry_count"] == 2
    assert report["missing_file_count"] == 0
    assert report["role_counts"]["unpacked_submission"] == 2
    member = report["entries"][0]["files"][-1]
    assert member["role"] == "unpacked_submission"
    assert member["member"] == "dqi.kmb"
    assert member["container"].endswith("output/submission.zip")


def test_stage_deduplicates_identical_submissions_and_keeps_text(tmp_path: Path) -> None:
    manifest = _manifest(tmp_path)
    inventory = build_inventory(tmp_path, manifest)
    stage = tmp_path / "artifacts/top10_complete"
    summary = stage_evidence(tmp_path, manifest, stage, inventory=inventory)

    # Two identical submission ZIPs are one canonical blob, but both entries remain.
    assert summary["entry_count"] == 2
    assert summary["unique_file_count"] == 4  # zip, notebook, metadata, log; unpacked member reuses the ZIP
    assert summary["text_files"] == 6
    assert summary["missing_file_count"] == 0
    assert len(list((stage / "blobs").glob("*/*"))) == 4
    assert (stage / "entries/01_alice__frontier/text/notebook__frontier.ipynb").is_file()
    assert (stage / "entries/02_bob__copy/text/log__copy.log").is_file()

    packed = json.loads((stage / "manifest.json").read_text(encoding="utf-8"))
    alice_zip = next(
        item for item in packed["entries"][0]["files"] if item["role"] == "output"
    )
    bob_zip = next(
        item for item in packed["entries"][1]["files"] if item["role"] == "output"
    )
    assert alice_zip["blob"] == bob_zip["blob"]
    assert verify_stage(stage)["ok"] is True


def test_stage_reports_missing_files_instead_of_claiming_completeness(tmp_path: Path) -> None:
    manifest = _manifest(tmp_path, include_second=False)
    data = json.loads(manifest.read_text(encoding="utf-8"))
    missing = tmp_path / data["entries"][0]["log_path"]
    missing.unlink()
    manifest.write_text(json.dumps(data), encoding="utf-8")

    inventory = build_inventory(tmp_path, manifest)
    assert inventory["missing_file_count"] == 1
    summary = stage_evidence(tmp_path, manifest, tmp_path / "stage", inventory=inventory)
    assert summary["missing_file_count"] == 1


def test_inventory_and_stage_preserve_supporting_inputs(tmp_path: Path) -> None:
    manifest = _manifest(tmp_path, include_second=False)
    competition = tmp_path / "downloads/competition/verifiers/dfthcsos/verify.py"
    dataset = tmp_path / "downloads/datasets/alice__input/input.txt"
    _write(competition, b"print('verifier')\n")
    _write(dataset, b"input data\n")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["competition_files"] = [
        {"name": "verifiers/dfthcsos/verify.py", "local_path": competition.relative_to(tmp_path).as_posix()}
    ]
    data["auxiliary_sources"] = {
        "datasets": [
            {
                "ref": "alice/input",
                "status": "ok",
                "files": [dataset.relative_to(tmp_path).as_posix()],
            }
        ],
        "kernels": [],
    }
    manifest.write_text(json.dumps(data), encoding="utf-8")

    inventory = build_inventory(tmp_path, manifest)
    assert inventory["supporting_file_count"] == 2
    assert inventory["role_counts"]["competition_input"] == 1
    assert inventory["role_counts"]["auxiliary_dataset"] == 1
    stage = tmp_path / "stage"
    summary = stage_evidence(tmp_path, manifest, stage, inventory=inventory)
    assert summary["supporting_file_count"] == 2
    assert list((stage / "supporting/text").glob("competition_input__*__verify.py"))
    assert list((stage / "supporting/text").glob("auxiliary_dataset__*__input.txt"))
    assert verify_stage(stage)["ok"] is True


def test_verify_detects_corrupt_blob(tmp_path: Path) -> None:
    manifest = _manifest(tmp_path, include_second=False)
    stage = tmp_path / "stage"
    stage_evidence(tmp_path, manifest, stage)
    blob = next((stage / "blobs").glob("*/*"))
    blob.write_bytes(b"corrupted")
    report = verify_stage(stage)
    assert report["ok"] is False
    assert any("sha256 mismatch" in error for error in report["errors"])


def test_verify_hashes_unpacked_members_and_supports_metadata_only(tmp_path: Path) -> None:
    manifest = _manifest(tmp_path, include_second=False)
    inventory = build_inventory(tmp_path, manifest)
    stage = tmp_path / "stage"
    stage_evidence(tmp_path, manifest, stage, inventory=inventory)

    # A valid ZIP can carry a member whose bytes differ from the unpacked tree.
    raw_zip = next((stage / "blobs").glob("*/submission.zip"))
    staged = json.loads((stage / "manifest.json").read_text(encoding="utf-8"))
    unpacked_record = next(
        item for item in staged["entries"][0]["files"] if item["role"] == "unpacked_submission"
    )
    container = tmp_path / unpacked_record["container"]
    with zipfile.ZipFile(container, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("dqi.kmb", b"tampered")
    raw_zip.write_bytes(container.read_bytes())
    old_blob = stage / unpacked_record["container_blob"]
    old_blob.write_bytes(container.read_bytes())
    for blob in staged["blobs"]:
        if blob["path"] == unpacked_record["container_blob"]:
            blob["sha256"] = hashlib.sha256(container.read_bytes()).hexdigest()
            blob["size_bytes"] = container.stat().st_size
    for item in staged["entries"][0]["files"]:
        if item.get("container_member_crc32") is not None:
            # Keep directory metadata accurate while deliberately retaining the
            # original unpacked hash recorded from the on-disk tree.
            item["container_member_crc32"] = f"{zipfile.ZipFile(container).getinfo('dqi.kmb').CRC:08x}"
    (stage / "manifest.json").write_text(json.dumps(staged), encoding="utf-8")
    report = verify_stage(stage)
    assert report["ok"] is False
    assert report["unpacked_members_checked"] == 1
    assert any("unpacked member sha256 mismatch" in error for error in report["errors"])

    metadata = verify_stage(stage, verify_unpacked=False)
    assert metadata["unpacked_members_checked"] == 0
    assert metadata["unpacked_verification"] == "metadata"
