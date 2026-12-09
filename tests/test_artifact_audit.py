from __future__ import annotations

import hashlib
import json
from pathlib import Path

from vqcc.artifact_audit import audit_artifact, copy_readable


def _manifest(tmp_path: Path, *, include_output: bool = True) -> Path:
    artifact = tmp_path / "artifact"
    artifact.mkdir()
    output = artifact / "downloads/top10/01_alice__frontier/output/submission.zip"
    output.parent.mkdir(parents=True)
    output.write_bytes(b"submission")
    notebook = artifact / "downloads/top10/01_alice__frontier/frontier.ipynb"
    notebook.write_text('{"cells": []}\n', encoding="utf-8")
    outputs = []
    if include_output:
        outputs.append(
            {
                "name": "submission.zip",
                "size_bytes": output.stat().st_size,
                "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
                "local_path": "downloads/top10/01_alice__frontier/output/submission.zip",
            }
        )
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "fetched_at_utc": "2026-12-09T00:00:00Z",
                "entries": [
                    {
                        "rank": 1,
                        "ref": "alice/frontier",
                        "notebook_path": "downloads/top10/01_alice__frontier/frontier.ipynb",
                        "output_files": outputs,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    return manifest


def test_audit_artifact_matches_outputs_and_copies_readable(tmp_path: Path) -> None:
    manifest = _manifest(tmp_path)
    report = audit_artifact(tmp_path / "artifact", manifest)
    assert report["coverage_complete"] is True
    assert report["matched_outputs"] == 1
    assert report["expected_outputs"] == 1
    destination = tmp_path / "readable"
    assert copy_readable(report, destination) == 1
    assert (destination / "downloads/top10/01_alice__frontier/frontier.ipynb").is_file()


def test_audit_artifact_reports_missing_output(tmp_path: Path) -> None:
    manifest = _manifest(tmp_path)
    (tmp_path / "artifact/downloads/top10/01_alice__frontier/output/submission.zip").unlink()
    report = audit_artifact(tmp_path / "artifact", manifest)
    assert report["coverage_complete"] is False
    assert report["matched_outputs"] == 0
    assert report["expected_outputs"] == 1
    assert report["entries"][0]["complete"] is False
