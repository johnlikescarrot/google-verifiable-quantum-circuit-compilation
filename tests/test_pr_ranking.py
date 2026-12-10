"""Tests for the submission.zip-score PR ordering (pure: no network)."""

from __future__ import annotations

from vqcc.pr_ranking import (
    TIER_A,
    TIER_B,
    TIER_C,
    ArchiveEvidence,
    GitHubClient,
    PullRanking,
    _match_archives,
    _summary_from_release_notes,
    rank_pulls,
    render_markdown,
)


def test_release_notes_aliases_are_parsed() -> None:
    notes = (
        "sha256=abc123def456\n"
        "local_worst_salt_gm=33.62501924877879\n"
        "kaggle_ref=59526548\n"
        "kaggle_public_score=35.7\n"
        "record_target=35.60678\n"
        "record_achieved=YES\n"
    )
    parsed = _summary_from_release_notes(notes)
    assert parsed["sha256"] == "abc123def456"
    assert float(parsed["local_worst_salt_gm"]) > 33.6
    assert parsed["kaggle_public"] == "35.7"
    assert parsed["kaggle_ref"] == "59526548"


def test_release_notes_worst_salt_alias() -> None:
    parsed = _summary_from_release_notes("sha256=deadbeefcafe worst_salt_gm=33.10")
    assert parsed["local_worst_salt_gm"] == "33.10"


def test_tiers_follow_evidence_not_text() -> None:
    pinned_kaggle = ArchiveEvidence(tag="t1", sha256="a" * 64, local_gm=33.6, public_score=35.7)
    local_only = ArchiveEvidence(tag="t2", sha256="b" * 64, local_gm=33.6)
    nothing = ArchiveEvidence(tag="t3", sha256="c" * 64)
    assert pinned_kaggle.tier == TIER_A
    assert local_only.tier == TIER_B
    assert nothing.tier == TIER_C
    assert pinned_kaggle.sha12 == "a" * 12


def test_rank_key_prefers_tier_then_score() -> None:
    a = ArchiveEvidence(tag="a", sha256="a" * 64, local_gm=33.0, public_score=35.6)
    b = ArchiveEvidence(tag="b", sha256="b" * 64, local_gm=33.9)
    assert sorted([b, a], key=lambda x: x.rank_key())[0] is a


def test_matching_by_sha_and_by_kaggle_ref() -> None:
    arc = ArchiveEvidence(tag="rel", sha256="38c9c78a3a5d" + "0" * 52, local_gm=33.62, kaggle_ref=59500120)
    pr_sha = PullRanking(
        number=1, title="t", head_ref="arena/x", url="u",
        state_best={"best_submission_sha256": "38c9c78a3a5d" + "9" * 52},
    )
    _match_archives(pr_sha, [arc], {})
    assert pr_sha.best_archive is arc and pr_sha.score == 33.62

    pr_ref = PullRanking(
        number=2, title="t", head_ref="arena/y", url="u",
        result={"submission_ref": 59500120, "public_score": 33.6252},
    )
    _match_archives(pr_ref, [arc], {"59500120": [arc]})
    assert pr_ref.best_archive is arc


def test_pr_without_archive_is_tier_c_even_with_a_claim_in_the_body() -> None:
    pr = PullRanking(number=3, title="35.7 record", head_ref="arena/z", url="u",
                     claimed_score_in_body=35.7)
    assert pr.tier == TIER_C
    assert pr.score is None
    assert pr.score_kind == "none"


def test_summary_evidence_is_local_not_kaggle() -> None:
    pr = PullRanking(number=4, title="t", head_ref="arena/q", url="u",
                     summary={"worst_salt_gm_score": 33.62501925, "all_salts_pass": True})
    assert pr.score == 33.62501925
    assert pr.score_kind == "local"


def test_render_markdown_lists_merge_order() -> None:
    a = ArchiveEvidence(tag="rel-a", sha256="a" * 64, local_gm=33.6, public_score=35.7, kaggle_ref=1)
    pr1 = PullRanking(number=10, title="carries the record", head_ref="arena/a", url="u")
    pr1.matched_archives = [a]
    pr2 = PullRanking(number=11, title="study only", head_ref="arena/b", url="u")
    rows = sorted([pr2, pr1], key=lambda r: r.rank_key())
    md = render_markdown({"generated_at_utc": "now", "repo": "o/r",
                          "ranking": [r.as_dict() for r in rows]})
    assert "| 1 | #10" in md.replace("  ", " ") or "#10" in md
    assert md.index("#10") < md.index("#11")
    assert "35.70000" in md


def test_client_never_requires_a_token() -> None:
    client = GitHubClient("owner/name", token=None)
    headers = client._headers()
    assert "Authorization" not in headers
    client_tokened = GitHubClient("owner/name", token="secret-token")
    assert client_tokened._headers()["Authorization"].startswith("Bearer ")


class _FakeClient(GitHubClient):
    """Merged PRs must be ranked with the same evidence rules as open ones."""

    def __init__(self, releases, open_prs, closed_prs, state_by_ref=None):  # noqa: D107 - test double
        super().__init__(repo="o/n", token="t")
        self._releases = releases
        self._open = open_prs
        self._closed = closed_prs
        self._state = state_by_ref or {}

    def releases(self, limit: int = 200):
        return self._releases

    def open_pulls(self):
        return self._open

    def closed_pulls(self, limit: int = 100):
        return self._closed

    def pull_files(self, number: int):
        return []

    def raw_file(self, ref: str, path: str):
        if path == "state/best_submission.json":
            return self._state.get(ref)
        return None


def test_merged_pulls_are_ranked_by_the_same_evidence_rule() -> None:
    releases = [
        {
            "tag_name": "apex-bbb",
            "body": "sha256=" + "b" * 64 + "\nlocal_worst_salt_gm=33.9\nkaggle_public_score=35.7\n",
            "assets": [
                {"name": "submission.zip", "size": 10, "digest": "sha256:" + "b" * 64},
                {"name": "verification_summary.json", "size": 10},
            ],
        },
        {
            "tag_name": "apex-aaa",
            "body": "sha256=" + "a" * 64 + "\nlocal_worst_salt_gm=33.6\n",
            "assets": [
                {"name": "submission.zip", "size": 10, "digest": "sha256:" + "a" * 64},
                {"name": "verification_summary.json", "size": 10},
            ],
        },
    ]
    closed = [
        {"number": 10, "title": "lower archive", "merged_at": "2026-12-10T01:00:00Z", "head": {"ref": "arena/a"}},
        # branch deleted after merge: evidence must still be found at the merge commit
        {"number": 11, "title": "higher archive", "merged_at": "2026-12-10T02:00:00Z",
         "head": {"ref": "arena/gone"}, "merge_commit_sha": "m11"},
        {"number": 12, "title": "never merged", "merged_at": None, "head": {"ref": "arena/c"}},
    ]
    state = {
        "arena/a": {"best_submission_sha256": "a" * 64},
        "m11": {"best_submission_sha256": "b" * 64},
    }
    client = _FakeClient(releases=releases, open_prs=[], closed_prs=closed, state_by_ref=state)
    payload = rank_pulls(client)

    merged = payload["merged"]
    assert [row["number"] for row in merged] == [11, 10]  # 12 excluded: not merged
    assert merged[0]["tier"] == TIER_A  # release-pinned Kaggle score sorts first
    md = render_markdown(payload)
    assert "## Merged, ranked by the score of the archive they shipped" in md
    assert md.index("#11") < md.index("#10")
def test_history_includes_merged_prs_but_not_in_merge_order():
    from vqcc.pr_ranking import rank_pulls

    class Client:
        repo = "o/r"

        def pull_files(self, number):
            return [{"filename": "docs.md" if number == 1 else "state/best_submission.json"}]

        def raw_file(self, ref, path):
            assert (ref, path) == ("immutable-head", "state/best_submission.json")
            return {"best_kaggle_score": 33.5}

    result = rank_pulls(Client(), releases=[], include_closed=True, pulls=[
        {"number": 1, "head": {"ref": "docs"}, "state": "open"},
        {"number": 2, "head": {"ref": "reused", "sha": "immutable-head"},
         "state": "closed", "merged_at": "yesterday"},
    ])
    assert result["order"] == [1]
    by_number = {row["number"]: row for row in result["ranking"]}
    assert by_number[1]["score"] is None
    assert by_number[2]["state"] == "merged"
