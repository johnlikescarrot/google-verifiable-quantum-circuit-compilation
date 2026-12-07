"""Highest verified release selection and integrity checks."""
import hashlib
import json
from pathlib import Path

import pytest

from vqcc.select_submission import select_best


def candidate(directory: Path, score: float, payload: bytes = b"archive"):
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "submission.zip").write_bytes(payload)
    (directory / "verification_summary.json").write_text(json.dumps({
        "all_salts_pass": True, "worst_salt_gm_score": score,
        "submission_zip_sha256": hashlib.sha256(payload).hexdigest(),
        "submission_zip_bytes": len(payload),
    }))


class Releases:
    def __init__(self, mapping):
        self.mapping = mapping

    def list(self):
        return [{"tag_name": tag, "assets": [{"name": p.name} for p in path.iterdir()]}
                for tag, path in self.mapping.items()]

    def download(self, tag, asset, directory):
        dest = directory / asset
        dest.write_bytes((self.mapping[tag] / asset).read_bytes())
        return dest


def test_release_with_highest_score_not_newest_is_selected(tmp_path):
    artifacts = tmp_path / "artifacts"
    candidate(artifacts, 30, b"built")
    low, high = tmp_path / "low", tmp_path / "high"
    candidate(low, 31, b"low")
    candidate(high, 34, b"high")
    result = select_best(artifacts, Releases({"high": high, "newest": low}))
    assert result["source"] == "high"
    assert result["worst_salt_gm_score"] == 34
    assert (artifacts / "submission.zip").read_bytes() == b"high"


def test_tie_keeps_existing_verified_build(tmp_path):
    artifacts, release = tmp_path / "build", tmp_path / "release"
    candidate(artifacts, 34, b"built")
    candidate(release, 34, b"release")
    assert select_best(artifacts, Releases({"r": release}))["source"] == "built"
    assert (artifacts / "submission.zip").read_bytes() == b"built"


def test_missing_release_summary_fails_closed(tmp_path):
    artifacts, release = tmp_path / "build", tmp_path / "release"
    candidate(artifacts, 34)
    candidate(release, 35)
    (release / "verification_summary.json").unlink()
    with pytest.raises(ValueError, match="without verification summary"):
        select_best(artifacts, Releases({"r": release}))


def test_corrupt_selected_release_does_not_replace_build(tmp_path):
    artifacts, release = tmp_path / "build", tmp_path / "release"
    candidate(artifacts, 34, b"built")
    candidate(release, 35, b"valid")
    (release / "submission.zip").write_bytes(b"wrong")
    with pytest.raises(Exception, match="SHA-256"):
        select_best(artifacts, Releases({"r": release}))
    assert (artifacts / "submission.zip").read_bytes() == b"built"


def test_invalid_build_can_fall_back_to_verified_release(tmp_path):
    artifacts, release = tmp_path / "build", tmp_path / "release"
    candidate(artifacts, 40, b"bad")
    (artifacts / "submission.zip").write_bytes(b"wrong")
    candidate(release, 33, b"valid")
    assert select_best(artifacts, Releases({"r": release}))["source"] == "r"


def test_release_listing_paginates_without_slurp(monkeypatch):
    from vqcc.select_submission import GitHubReleases
    calls = []

    def check_output(args, *, text):
        calls.append(args)
        return json.dumps([{"tag_name": str(i)} for i in range(100)] if len(calls) == 1 else [{"tag_name": "last"}])

    monkeypatch.setattr("vqcc.select_submission.subprocess.check_output", check_output)
    items = GitHubReleases().list()
    assert len(items) == 101 and items[-1]["tag_name"] == "last"
    assert calls[-1][-1].endswith("page=2")
    assert "--slurp" not in calls[0]
