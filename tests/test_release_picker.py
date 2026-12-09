"""Unit tests for the Release archive picker (no network)."""

from __future__ import annotations

import json
from pathlib import Path

from vqcc.release_picker import (
    REQUIRED_SALTS,
    ReleaseCandidate,
    _main,
    list_release_candidates,
    pick_best,
    resolve_best_release,
    summary_is_submission_grade,
    summary_salt_list,
)
from vqcc.verifier_runner import DEFAULT_SALTS

REPO = "owner/repo"


def _grade(score: float, salts: list[str] | None = None) -> dict:
    """A submission-grade summary: all four Stage-B salts, passing."""
    return {
        "worst_salt_gm_score": score,
        "all_salts_pass": True,
        "salts_tested": list(salts if salts is not None else REQUIRED_SALTS),
    }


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
        "apex-ffff": _grade(14.10863),
        "candidate-0000": _grade(33.62502),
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
    best = pick_best(
        cands, {"bad": _grade("n/a"), "good": _grade(33.6)}
    )
    assert best is not None and best[0].tag == "good"
    assert pick_best(cands, {"bad": {}, "good": {}}) is None


def test_pick_best_rejects_a_partial_salt_summary_even_when_it_scores_higher() -> None:
    """A 2-salt 33.62514 must never outrank a 4-salt 33.62502.

    The worst private salt is by definition the one that was not run, so a
    subset score is an estimate, not a score.  This is the exact shape of the
    2026-12-09 release inventory (`solve-f0585759e2f1` 2-salt vs
    `arena-38c9c78a3a5d` 4-salt).
    """
    payload = [
        _release("solve-2salt", "2026-12-08T00:00:00Z", ["submission.zip", "verification_summary.json"]),
        _release("arena-4salt", "2026-12-07T00:00:00Z", ["submission.zip", "verification_summary.json"]),
    ]
    cands = list_release_candidates(REPO, fetch=lambda url: payload)
    summaries = {
        "solve-2salt": {
            "worst_salt_gm_score": 33.62514,
            "all_salts_pass": True,
            "salts_tested": ["", "private-1"],
        },
        "arena-4salt": _grade(33.62502),
    }
    best = pick_best(cands, summaries)
    assert best is not None and best[0].tag == "arena-4salt"

    # ... unless the caller explicitly asks for a warm-start-grade pick.
    lenient = pick_best(cands, summaries, require_all_salts=False)
    assert lenient is not None and lenient[0].tag == "solve-2salt"


def test_pick_best_rejects_all_salts_pass_false_and_a_missing_salt_list() -> None:
    payload = [
        _release("failed", "2026-12-08T00:00:00Z", ["submission.zip", "verification_summary.json"]),
        _release("silent", "2026-12-07T00:00:00Z", ["submission.zip", "verification_summary.json"]),
    ]
    cands = list_release_candidates(REPO, fetch=lambda url: payload)
    assert (
        pick_best(
            cands,
            {
                "failed": {
                    "worst_salt_gm_score": 99.0,
                    "all_salts_pass": False,
                    "salts_tested": list(REQUIRED_SALTS),
                },
                "silent": {"worst_salt_gm_score": 98.0, "all_salts_pass": True},
            },
        )
        is None
    )


def test_summary_salt_list_accepts_every_spelling_and_splits_commas() -> None:
    assert summary_salt_list({"salts_tested": ["", "private-1"]}) == ("", "private-1")
    assert summary_salt_list({"salts": ("a", "b")}) == ("a", "b")
    assert summary_salt_list({"tested_salts": " , private-1 , private-2 "}) == (
        "",
        "private-1",
        "private-2",
    )
    assert summary_salt_list({"salts_tested": 7}) is None
    assert summary_salt_list({}) is None


def test_summary_is_submission_grade_matches_the_verifier_salt_set() -> None:
    assert REQUIRED_SALTS == DEFAULT_SALTS
    assert summary_is_submission_grade(_grade(33.6))
    assert not summary_is_submission_grade({"worst_salt_gm_score": 33.6, "all_salts_pass": True})
    assert not summary_is_submission_grade(_grade(33.6, salts=["", "private-1"]))
    # required_salts=None keeps the pass flag but drops the salt-set requirement
    assert summary_is_submission_grade(_grade(33.6, salts=[""]), required_salts=None)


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
        return _grade(33.0 if tag == "lo" else 33.62502)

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


def test_resolve_best_release_gh_ranks_with_the_same_gate(capsys) -> None:
    """The gh transport must apply the identical strictness as the HTTP one."""
    payload = [
        _release("solve-2salt", "2026-12-08T00:00:00Z", ["submission.zip", "verification_summary.json"]),
        _release("arena-4salt", "2026-12-07T00:00:00Z", ["submission.zip", "verification_summary.json"]),
    ]
    summaries = {
        "solve-2salt": {
            "worst_salt_gm_score": 33.62514,
            "all_salts_pass": True,
            "salts_tested": ["", "private-1"],
        },
        "arena-4salt": _grade(33.62502),
    }

    def _runner(args: list[str]) -> None:
        tag = args[3]
        assert args[4] == "--pattern"
        target = Path(args[args.index("--dir") + 1])
        target.mkdir(parents=True, exist_ok=True)
        (target / "verification_summary.json").write_text(json.dumps(summaries[tag]))

    import vqcc.release_picker as rp

    original = rp.list_release_candidates
    rp.list_release_candidates = lambda *a, **k: original(REPO, fetch=lambda url: payload)
    try:
        resolved = rp.resolve_best_release_gh(
            REPO, require_all_salts=True, runner=_runner, workdir="/tmp/vqcc-test-summaries"
        )
    finally:
        rp.list_release_candidates = original
    assert resolved is not None
    cand, gm, summary = resolved
    assert cand.tag == "arena-4salt" and gm == 33.62502
    assert summary["salts_tested"] == list(REQUIRED_SALTS)


def test_resolve_best_release_gh_fails_closed_when_gh_cannot_fetch_a_summary() -> None:
    payload = [
        _release("x", "2026-12-08T00:00:00Z", ["submission.zip", "verification_summary.json"]),
    ]

    def _runner(args: list[str]) -> None:
        raise OSError("gh: 404")

    import vqcc.release_picker as rp

    original = rp.list_release_candidates
    rp.list_release_candidates = lambda *a, **k: original(REPO, fetch=lambda url: payload)
    try:
        assert (
            rp.resolve_best_release_gh(
                REPO, require_all_salts=True, runner=_runner, workdir="/tmp/vqcc-test-summaries"
            )
            is None
        )
    finally:
        rp.list_release_candidates = original
