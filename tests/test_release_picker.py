"""Unit tests for the Release archive picker (no network)."""

from __future__ import annotations

import json
from pathlib import Path

from vqcc.release_picker import (
    REQUIRED_SALTS,
    ReleaseCandidate,
    _main,
    covers_required_salts,
    list_release_candidates,
    pick_best,
    resolve_best_release,
    summary_salts,
)

FULL = ["", "private-1", "private-2", "private-3"]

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
        "apex-ffff": {"worst_salt_gm_score": 14.10863, "all_salts_pass": True, "salts_tested": FULL, "all_salts_pass": True},
        "candidate-0000": {"worst_salt_gm_score": 33.62502, "all_salts_pass": True, "salts_tested": FULL, "all_salts_pass": True},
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
    best = pick_best(cands, {"bad": {"worst_salt_gm_score": "n/a"}, "good": {"worst_salt_gm_score": 33.6, "all_salts_pass": True, "salts_tested": FULL, "all_salts_pass": True}})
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
        return {
            "worst_salt_gm_score": 33.0 if tag == "lo" else 33.62502,
            "salts_tested": FULL,
            "all_salts_pass": True,
        }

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
        lambda url, token=None: {"worst_salt_gm_score": 33.625019, "all_salts_pass": True, "salts_tested": FULL, "all_salts_pass": True},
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
        {"worst_salt_gm_score": 33.625019, "all_salts_pass": True, "salts_tested": FULL, "all_salts_pass": True},
    ))

    out = tmp_path / "artifacts"
    rc = _main(["--repo", REPO, "--token", "t", "--dest", str(out), "--json-out", str(out / "pick.json")])
    assert rc == 0
    assert (out / "selected_release.txt").read_text().strip() == "apex-abc"
    assert json.loads((out / "pick.json").read_text())["tag"] == "apex-abc"
    assert written["dest"] == out / "submission.zip"


def test_summary_salts_reads_both_key_spellings_and_comma_strings() -> None:
    assert summary_salts({"salts_tested": FULL, "all_salts_pass": True}) == tuple(FULL)
    assert summary_salts({"salts": FULL}) == tuple(FULL)
    assert summary_salts({"salts": ",private-1, private-2"}) == ("", "private-1", "private-2")
    assert summary_salts({}) == ()


def test_covers_required_salts_requires_every_salt() -> None:
    assert covers_required_salts({"salts_tested": FULL, "all_salts_pass": True}) is True
    # order does not matter
    assert covers_required_salts({"salts_tested": list(reversed(FULL))}) is True
    # a two-salt summary is not a subset that counts
    assert covers_required_salts({"salts_tested": ["", "private-1"], "all_salts_pass": True}) is False
    assert covers_required_salts({}) is False
    # an empty requirement is satisfied by definition
    assert covers_required_salts({}, required=()) is True


def test_pick_best_skips_a_higher_scoring_summary_with_partial_salts() -> None:
    """The 2026-12-09 failure: a 2-salt ``solve-*`` release outranked the
    4-salt archive and was then refused by the uploader.  Selection must agree
    with the gate."""
    payload = [
        _release("solve-partial", "2026-12-08T09:00:00Z", ["submission.zip", "verification_summary.json"]),
        _release("record-full", "2026-12-08T07:16:00Z", ["submission.zip", "verification_summary.json"]),
    ]
    cands = list_release_candidates(REPO, fetch=lambda url: payload)
    summaries = {
        "solve-partial": {"worst_salt_gm_score": 33.62514367, "salts_tested": ["", "private-1"], "all_salts_pass": True},
        "record-full": {"worst_salt_gm_score": 33.62501925, "salts_tested": FULL, "all_salts_pass": True},
    }
    # permissive ranking still prefers the partial one (old behaviour)
    assert pick_best(cands, summaries)[0].tag == "solve-partial"
    # the submission-grade ranking does not
    best = pick_best(cands, summaries, required_salts=REQUIRED_SALTS)
    assert best is not None and best[0].tag == "record-full"


def test_resolve_best_release_rejects_partial_salts_by_default() -> None:
    payload = [
        _release("solve-partial", "2026-12-08T09:00:00Z", ["submission.zip", "verification_summary.json"]),
        _release("record-full", "2026-12-08T07:16:00Z", ["submission.zip", "verification_summary.json"]),
    ]

    def _reader(url: str):
        tag = url.split("/")[-2]
        if tag == "solve-partial":
            return {"worst_salt_gm_score": 33.62514367, "salts_tested": ["", "private-1"], "all_salts_pass": True}
        return {"worst_salt_gm_score": 33.62501925, "salts_tested": FULL, "all_salts_pass": True}

    resolved = resolve_best_release(REPO, fetch=lambda url: payload, read_json=_reader)
    assert resolved is not None and resolved[0].tag == "record-full"

    # research escape hatch keeps the old behaviour available
    loose = resolve_best_release(
        REPO, fetch=lambda url: payload, read_json=_reader, required_salts=None
    )
    assert loose is not None and loose[0].tag == "solve-partial"


def test_resolve_best_release_returns_none_when_only_partial_salts_exist() -> None:
    payload = [_release("solve-partial", "2026-12-08T09:00:00Z", ["submission.zip", "verification_summary.json"])]
    resolved = resolve_best_release(
        REPO,
        fetch=lambda url: payload,
        read_json=lambda url: {"worst_salt_gm_score": 33.62514367, "salts_tested": ["", "private-1"], "all_salts_pass": True},
    )
    assert resolved is None


def test_cli_can_opt_into_partial_salts(tmp_path: Path, monkeypatch) -> None:
    payload = [_release("solve-partial", "2026-12-08T09:00:00Z", ["submission.zip", "verification_summary.json"])]
    cand = list_release_candidates(REPO, fetch=lambda url: payload)[0]
    summary = {"worst_salt_gm_score": 33.62514367, "salts_tested": ["", "private-1"], "all_salts_pass": True}

    monkeypatch.setattr("vqcc.release_picker.list_release_candidates", lambda *a, **k: [cand])
    monkeypatch.setattr("vqcc.release_picker.read_summary_asset", lambda url, token=None: summary)

    def _fake_download(url: str, dest: Path, token=None) -> Path:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"PK\x03\x04fake")
        return dest

    monkeypatch.setattr("vqcc.release_picker.download_asset", _fake_download)
    out = tmp_path / "artifacts"

    # default: the partial-salt release is not eligible
    assert _main(["--repo", REPO, "--token", "t", "--dest", str(out)]) == 1

    # opt-in: it is
    rc = _main(["--repo", REPO, "--token", "t", "--dest", str(out),
                "--json-out", str(out / "pick.json"), "--allow-partial-salts"])
    assert rc == 0
    payload_json = json.loads((out / "pick.json").read_text())
    assert payload_json["tag"] == "solve-partial"
    assert payload_json["required_salts"] is None
