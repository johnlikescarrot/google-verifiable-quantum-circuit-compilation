"""Unit tests for the Release archive picker (no network)."""

from __future__ import annotations

import json
from pathlib import Path

from vqcc.release_picker import (
    ReleaseCandidate,
    _main,
    list_release_candidates,
    pick_best,
    resolve_best_release,
)

REPO = "owner/repo"


def _release(tag: str, created: str, names: list[str], base: str = "") -> dict:
    return {
        "tag_name": tag,
        "created_at": created,
        "assets": [
            {"name": n, "url": f"https://api.example/assets/{tag}/{n}", "size": len(n) * 10}
            for n in names
        ],
        **({"base": base} if base else {}),
    }


def test_only_releases_with_archive_and_summary_are_candidates() -> None:
    payload = [
        _release("a", "2026-12-01T00:00:00Z", ["submission.zip", "verification_summary.json"]),
        _release("b", "2026-12-02T00:00:00Z", ["submission.zip"]),  # no summary
        _release("c", "2026-12-03T00:00:00Z", ["notes.txt"]),  # no archive
    ]
    cands = list_release_candidates(REPO, fetch=lambda url: payload)
    assert [c.tag for c in cands] == ["a"]


def test_candidates_are_newest_first() -> None:
    payload = [
        _release("old", "2026-12-01T00:00:00Z", ["submission.zip", "verification_summary.json"]),
        _release("new", "2026-12-05T00:00:00Z", ["submission.zip", "verification_summary.json"]),
    ]
    cands = list_release_candidates(REPO, fetch=lambda url: payload)
    assert [c.tag for c in cands] == ["new", "old"]


def test_pick_best_ranks_by_summary_score_not_tag_or_age() -> None:
    payload = [
        _release("apex-ffff", "2026-12-08T00:00:00Z", ["submission.zip", "verification_summary.json"]),
        _release("candidate-0000", "2026-11-01T00:00:00Z", ["submission.zip", "verification_summary.json"]),
    ]
    cands = list_release_candidates(REPO, fetch=lambda url: payload)
    summaries = {
        "apex-ffff": {"worst_salt_gm_score": 14.10863},
        "candidate-0000": {"worst_salt_gm_score": 33.62502},
    }
    best = pick_best(cands, summaries)
    assert best is not None
    assert best[0].tag == "candidate-0000"
    assert best[1] == 33.62502


def test_unparseable_summary_is_skipped_not_assumed_good() -> None:
    payload = [
        _release("bad", "2026-12-08T00:00:00Z", ["submission.zip", "verification_summary.json"]),
        _release("good", "2026-12-01T00:00:00Z", ["submission.zip", "verification_summary.json"]),
    ]
    cands = list_release_candidates(REPO, fetch=lambda url: payload)
    best = pick_best(cands, {"bad": {"worst_salt_gm_score": "n/a"}, "good": {"worst_salt_gm_score": 33.6}})
    assert best is not None and best[0].tag == "good"
    assert pick_best(cands, {"bad": {}, "good": {}}) is None


def test_resolve_best_release_fails_closed_when_every_summary_errors() -> None:
    payload = [
        _release("x", "2026-12-08T00:00:00Z", ["submission.zip", "verification_summary.json"]),
    ]

    def _boom(_url: str):
        raise OSError("404")

    assert resolve_best_release(REPO, fetch=lambda url: payload, read_json=_boom) is None


def test_resolve_best_release_reads_summaries_via_asset_urls() -> None:
    payload = [
        _release("lo", "2026-12-01T00:00:00Z", ["submission.zip", "verification_summary.json"]),
        _release("hi", "2026-12-02T00:00:00Z", ["submission.zip", "verification_summary.json"]),
    ]
    seen: list[str] = []

    def _reader(url: str):
        seen.append(url)
        tag = url.split("/")[-2]
        return {"worst_salt_gm_score": 33.0 if tag == "lo" else 33.62502}

    resolved = resolve_best_release(REPO, fetch=lambda url: payload, read_json=_reader)
    assert resolved is not None
    cand, gm, summary = resolved
    assert cand.tag == "hi" and gm == 33.62502
    assert summary["worst_salt_gm_score"] == 33.62502
    assert len(seen) == 2


def test_cli_writes_the_selected_tag_and_summary(tmp_path: Path, monkeypatch) -> None:
    payload = [_release("apex-abc", "2026-12-08T00:00:00Z", ["submission.zip", "verification_summary.json"])]

    monkeypatch.setattr("vqcc.release_picker.list_release_candidates", lambda *a, **k: list_release_candidates(REPO, fetch=lambda url: payload))
    monkeypatch.setattr(
        "vqcc.release_picker.read_summary_asset",
        lambda url, token=None: {"worst_salt_gm_score": 33.625019},
    )
    written: dict[str, Path] = {}

    def _fake_download(url: str, dest: Path, token=None) -> Path:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"PK\x03\x04fake")
        written["dest"] = dest
        return dest

    monkeypatch.setattr("vqcc.release_picker.download_asset", _fake_download)
    monkeypatch.setattr("vqcc.release_picker.resolve_best_release", lambda repo, token=None, **k: (
        list_release_candidates(REPO, fetch=lambda url: payload)[0],
        33.625019,
        {"worst_salt_gm_score": 33.625019},
    ))

    out = tmp_path / "artifacts"
    rc = _main(["--repo", REPO, "--token", "t", "--dest", str(out), "--json-out", str(out / "pick.json")])
    assert rc == 0
    assert (out / "selected_release.txt").read_text().strip() == "apex-abc"
    assert json.loads((out / "pick.json").read_text())["tag"] == "apex-abc"
    assert written["dest"] == out / "submission.zip"
