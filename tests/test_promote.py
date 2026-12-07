"""Tests for `vqcc.promote` (best verified Release fallback)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vqcc import promote


def _mk(root: Path, tag: str, worst: float, all_pass: bool = True, zip_bytes: bytes | None = b"PK") -> Path:
    d = root / tag
    d.mkdir(parents=True, exist_ok=True)
    (d / "verification_summary.json").write_text(
        json.dumps({"worst_salt_gm_score": worst, "all_salts_pass": all_pass}),
        encoding="utf-8",
    )
    if zip_bytes is not None:
        (d / "submission.zip").write_bytes(zip_bytes)
    return d


def test_discover_reads_summaries(tmp_path: Path):
    _mk(tmp_path, "candidate-a", 33.62502)
    _mk(tmp_path, "other-tag", 99.0)
    cands = promote.discover(tmp_path)
    assert [c.tag for c in cands] == ["candidate-a"]
    assert cands[0].all_salts_pass is True


def test_select_prefers_highest_worst_salt(tmp_path: Path):
    _mk(tmp_path, "candidate-a", 33.62502)
    _mk(tmp_path, "candidate-b", 34.1)
    best = promote.select(promote.discover(tmp_path))
    assert best.tag == "candidate-b"


def test_select_skips_partial_candidates(tmp_path: Path):
    _mk(tmp_path, "candidate-bad", 40.0, all_pass=False)
    _mk(tmp_path, "candidate-ok", 33.62502)
    best = promote.select(promote.discover(tmp_path))
    assert best.tag == "candidate-ok"


def test_select_requires_a_zip(tmp_path: Path):
    _mk(tmp_path, "candidate-noz", 34.0, zip_bytes=None)
    with pytest.raises(promote.PromoteError):
        promote.select(promote.discover(tmp_path))


def test_stage_copies_into_cert_dir(tmp_path: Path):
    _mk(tmp_path / "releases", "candidate-a", 33.62502)
    best = promote.select(promote.discover(tmp_path / "releases"))
    out = promote.stage(best, tmp_path / "certificates")
    assert out.is_file()
    assert (tmp_path / "certificates" / "candidate-a" / "verification_summary.json").is_file()


def test_main_writes_record(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    rel = tmp_path / "releases"
    _mk(rel, "candidate-a", 33.62502)
    out = tmp_path / "promote.json"
    rc = promote.main(
        [
            "--release-dir", str(rel),
            "--cert-dir", str(tmp_path / "certs"),
            "--out", str(out),
            "--print-zip",
        ]
    )
    assert rc == 0
    record = json.loads(out.read_text(encoding="utf-8"))
    assert record["promoted_tag"] == "candidate-a"
    assert "candidate-a/submission.zip" in record["zip"]


def test_main_without_candidates_warns(tmp_path: Path):
    assert promote.main(["--release-dir", str(tmp_path / "nope")]) == 1
