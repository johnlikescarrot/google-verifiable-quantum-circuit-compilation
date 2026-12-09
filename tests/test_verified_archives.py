"""Tests for the Release audit that defines a *verified* archive."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from vqcc import verified_archives as va


def _sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _fake_gh(tmp_path: Path, releases, archives: dict[str, bytes]):
    """A ``gh`` stand-in: serves release metadata and writes assets."""

    calls: list[list[str]] = []

    def runner(args):
        args = list(args)
        calls.append(args)
        if args[:3] == ["gh", "api", args[2]] and "releases?per_page" in args[2]:
            return json.dumps(releases)
        if args[:3] == ["gh", "release", "download"]:
            tag = args[3]
            pattern = args[args.index("--pattern") + 1]
            dest = Path(args[args.index("--dir") + 1])
            dest.mkdir(parents=True, exist_ok=True)
            payload = archives[(tag, pattern)]
            (dest / pattern).write_bytes(payload)
            return ""
        raise AssertionError(f"unexpected gh call: {args}")

    return runner, calls


def _release(tag: str, names=("submission.zip", "verification_summary.json"), draft=False):
    return {
        "tag_name": tag,
        "draft": draft,
        "assets": [{"name": name} for name in names],
    }


def _summary(sha: str, score: float, *, passed=True, stage="B", salts=("", "private-1")):
    return json.dumps(
        {
            "all_salts_pass": passed,
            "worst_salt_gm_score": score,
            "submission_zip_sha256": sha,
            "stage": stage,
            "salts": list(salts),
        }
    ).encode()


def test_sha256_file_matches_hashlib(tmp_path: Path):
    path = tmp_path / "blob"
    path.write_bytes(b"quantum")
    assert va.sha256_file(path) == _sha(b"quantum")


def test_is_candidate_tag_only_accepts_known_prefixes():
    assert va.is_candidate_tag("candidate-abc123")
    assert va.is_candidate_tag("arena-abc123")
    assert va.is_candidate_tag("submission-abc123")
    assert not va.is_candidate_tag("v1.0")
    assert not va.is_candidate_tag("")


def test_audit_accepts_a_byte_matching_archive(tmp_path: Path):
    payload = b"zip-bytes"
    digest = _sha(payload)
    releases = [_release("candidate-good")]
    runner, _ = _fake_gh(
        tmp_path,
        releases,
        {("candidate-good", "submission.zip"): payload,
         ("candidate-good", "verification_summary.json"): _summary(digest, 33.62502)},
    )
    report = va.audit(tmp_path / "audit", runner=runner, releases=releases)
    assert len(report["verified"]) == 1
    assert report["verified"][0]["sha12"] == digest[:12]
    assert report["verified"][0]["salts"] == ["", "private-1"]
    assert report["best"]["tag"] == "candidate-good"


def test_audit_rejects_a_summary_whose_hash_does_not_match_the_zip(tmp_path: Path):
    payload = b"zip-bytes"
    releases = [_release("candidate-lie")]
    runner, _ = _fake_gh(
        tmp_path,
        releases,
        {("candidate-lie", "submission.zip"): payload,
         ("candidate-lie", "verification_summary.json"): _summary("ab" * 32, 40.0)},
    )
    report = va.audit(tmp_path / "audit", runner=runner, releases=releases)
    assert report["verified"] == []
    assert report["best"] is None
    assert any(item["reason"] == "sha256_mismatch" for item in report["skipped"])


def test_audit_rejects_summaries_that_did_not_pass_every_salt(tmp_path: Path):
    payload = b"z"
    releases = [_release("candidate-fail")]
    runner, _ = _fake_gh(
        tmp_path,
        releases,
        {("candidate-fail", "submission.zip"): payload,
         ("candidate-fail", "verification_summary.json"): _summary(_sha(payload), 33.6, passed=False)},
    )
    report = va.audit(tmp_path / "audit", runner=runner, releases=releases)
    assert report["verified"] == []
    assert report["skipped"][0]["reason"] == "summary_unusable"


def test_audit_reports_archives_without_summaries(tmp_path: Path):
    releases = [_release("candidate-bare", names=("submission.zip",))]
    runner, calls = _fake_gh(tmp_path, releases, {})
    report = va.audit(tmp_path / "audit", runner=runner, releases=releases)
    assert report["verified"] == []
    assert report["skipped"] == [{"tag": "candidate-bare", "reason": "archive_without_summary"}]
    assert calls == []


def test_audit_ignores_drafts_and_non_candidate_tags(tmp_path: Path):
    releases = [
        _release("candidate-draft", draft=True),
        _release("v1.0"),
    ]
    runner, calls = _fake_gh(tmp_path, releases, {})
    report = va.audit(tmp_path / "audit", runner=runner, releases=releases)
    assert report["verified"] == [] and report["skipped"] == []
    assert calls == []


def test_audit_survives_a_broken_release_download(tmp_path: Path):
    releases = [_release("candidate-broken")]

    def runner(args):
        if "api" in args:
            return json.dumps(releases)
        raise RuntimeError("network down")

    report = va.audit(tmp_path / "audit", runner=runner, releases=releases)
    assert report["verified"] == []
    assert report["skipped"][0]["reason"].startswith("summary_download_failed")


def test_audit_metadata_only_does_not_download(tmp_path: Path):
    releases = [_release("candidate-x")]
    runner, calls = _fake_gh(tmp_path, releases, {})
    report = va.audit(tmp_path / "audit", runner=runner, download=False, releases=releases)
    assert report["verified"] == []
    assert report["unconfirmed"] == [{"tag": "candidate-x", "reason": "metadata_only"}]
    assert calls == []


def test_audit_ranks_verified_archives_by_score(tmp_path: Path):
    payload_a, payload_b = b"a", b"bb"
    releases = [_release("candidate-a"), _release("candidate-b")]
    runner, _ = _fake_gh(
        tmp_path,
        releases,
        {
            ("candidate-a", "submission.zip"): payload_a,
            ("candidate-a", "verification_summary.json"): _summary(_sha(payload_a), 33.1),
            ("candidate-b", "submission.zip"): payload_b,
            ("candidate-b", "verification_summary.json"): _summary(_sha(payload_b), 33.62502),
        },
    )
    report = va.audit(tmp_path / "audit", runner=runner, releases=releases)
    assert [item["tag"] for item in report["verified"]] == ["candidate-b", "candidate-a"]
    assert report["best"]["worst_salt_gm_score"] == 33.62502


def test_summary_from_asset_rejects_blank_scores_and_non_dicts(tmp_path: Path):
    path = tmp_path / "s.json"
    path.write_text(json.dumps([1, 2]), encoding="utf-8")
    assert va.summary_from_asset(path) is None
    path.write_text(json.dumps({"all_salts_pass": True, "worst_salt_gm_score": 0,
                                "submission_zip_sha256": "ab" * 32}), encoding="utf-8")
    assert va.summary_from_asset(path) is None
    path.write_text(json.dumps({"all_salts_pass": True, "worst_salt_gm_score": True,
                                "submission_zip_sha256": "ab" * 32}), encoding="utf-8")
    assert va.summary_from_asset(path) is None
    path.write_text("not json", encoding="utf-8")
    assert va.summary_from_asset(path) is None


def test_every_pipeline_release_prefix_is_eligible() -> None:
    """The audit must see the archives the pipelines actually publish.

    Regression: only ``candidate-/arena-/submission-`` tags were considered, so
    ``apex-`` (the highest local GM, 33.62514), ``solve-``, ``record-`` and
    ``wide-`` archives were invisible to the ledger and to
    ``vqcc.select_submission``, which then picked an older, lower-scoring release.
    """
    from vqcc.verified_archives import CANDIDATE_PREFIXES, is_candidate_tag

    for tag in (
        "candidate-38c9c78a3a5d",
        "arena-38c9c78a3a5d",
        "submission-38c9c78a3a5d",
        "apex-f0585759e2f1",
        "solve-f0585759e2f1",
        "record-dec6310efcbc",
        "wide-abc123",
        "signoff-abc123",
    ):
        assert is_candidate_tag(tag), tag
    # hand-made / unrelated tags stay ignored
    for tag in ("v1.0", "release-notes", "", "APEX-f0585759e2f1"):
        assert not is_candidate_tag(tag), tag
    assert "apex-" in CANDIDATE_PREFIXES
