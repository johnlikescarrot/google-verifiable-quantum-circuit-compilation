import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from vqcc import build_handoff


def _summary(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    sha = hashlib.sha256(b"verified").hexdigest()
    path.write_text(json.dumps({"submission_zip_sha256": sha}))
    return sha


@pytest.mark.parametrize("nested", [False, True])
def test_existing_exact_archive_is_reused(tmp_path, nested):
    path = tmp_path / "artifacts" if nested else tmp_path
    _summary(path / "verification_summary.json")
    archive = tmp_path / "submission.zip"
    archive.write_bytes(b"verified")
    assert build_handoff.resolve_build_archive(tmp_path, "123") == archive
    assert (tmp_path / "verification_summary.json").is_file()
    assert not (tmp_path / "artifacts" / "verification_summary.json").exists()


def test_fallback_tries_next_release_when_first_has_wrong_bytes(tmp_path, monkeypatch):
    sha = _summary(tmp_path / "artifacts" / "verification_summary.json")
    tags = []

    def download(args, **kwargs):
        tag = args[3]
        tags.append(tag)
        output = Path(args[-1]) / "submission.zip"
        output.write_bytes(b"verified" if tag.startswith("submission-") else b"wrong")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(build_handoff.subprocess, "run", download)
    assert build_handoff.resolve_build_archive(tmp_path, "123").read_bytes() == b"verified"
    assert tags == [f"candidate-{sha[:12]}", f"submission-{sha[:12]}"]


def test_no_matching_release_never_leaves_a_candidate(tmp_path, monkeypatch):
    _summary(tmp_path / "verification_summary.json")
    archive = tmp_path / "submission.zip"
    archive.write_bytes(b"wrong")
    monkeypatch.setattr(build_handoff.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=1))
    with pytest.raises(ValueError, match="No submission.zip matches"):
        build_handoff.resolve_build_archive(tmp_path, "123")
    assert not archive.exists()
