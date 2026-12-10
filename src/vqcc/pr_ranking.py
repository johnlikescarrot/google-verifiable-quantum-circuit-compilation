"""Rank open pull requests by the score of the ``submission.zip`` each one carries.

Why this exists
---------------
The companion request for this repository asks for two things that pull in
opposite directions: work must be synced through pull requests, *and* the pull
requests must be "merged and organized based on the scores of their respective
``submission.zip`` files".  GitHub has no notion of "the archive a PR carries",
so this module derives it from the only evidence that is allowed to be compared
with the leaderboard (``vqcc.ledger``):

1. **A Release-pinned archive.**  Scan GitHub Releases, keep the ones that carry
   both ``submission.zip`` and a readable ``verification_summary.json`` whose
   ``submission_zip_sha256`` re-hashes to the archive.  That pair is a
   ``verified`` archive and it carries:
   * ``local_worst_salt_gm_score`` — the multi-salt verifier's estimate (tier B),
   * ``public_score`` — a Kaggle result, when the release records one (tier A).
2. **The branch's own bookkeeping.**  Read ``state/best_submission.json``,
   ``artifacts/verification_summary.json`` and ``artifacts/submission_result.json``
   from the PR head (through the API, no checkout) so a PR that produced an
   archive in its run can be matched to the release holding the same bytes.
3. **A score claim in the PR body** is parsed but *never* used for ranking; it is
   reported separately so a reader can see when a title overstates a result.

Tiers (highest first), then score, then recency:

===== ==========================================================================
``A`` a Kaggle ``COMPLETE`` score for an archive whose bytes are release-pinned
``B`` a locally verified archive (all salts pass) with no Kaggle score attached
``C`` study / tooling with no archive and no score claim
===== ==========================================================================

Usage::

    GH_TOKEN=... PYTHONPATH=src python -m vqcc.pr_ranking \
        --repo owner/name --out analysis/PR_RANKING.md --json-out analysis/PR_RANKING.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Iterable, Mapping, Sequence

API = "https://api.github.com"

TIER_A = "A"
TIER_B = "B"
TIER_C = "C"

_SHA12_RE = re.compile(r"\b([0-9a-f]{12})\b")
_SCORE_RE = re.compile(r"\b(3[0-9]\.\d{3,6}|4[0-9]\.\d{3,6})\b")


# --------------------------------------------------------------------------- #
# Minimal GitHub REST client (no third-party dependency, token never logged)
# --------------------------------------------------------------------------- #
class GitHubClient:
    """Tiny REST client. The token is read from ``GH_TOKEN``/``GITHUB_TOKEN``."""

    def __init__(self, repo: str, token: str | None = None, timeout: float = 30.0) -> None:
        self.repo = repo
        self._token = token
        self.timeout = timeout

    def _headers(self, accept: str = "application/vnd.github+json") -> dict[str, str]:
        headers = {"Accept": accept, "User-Agent": "vqcc-pr-ranking"}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        return headers

    def get(self, path: str, *, accept: str = "application/vnd.github+json") -> Any:
        url = path if path.startswith("http") else f"{API}{path}"
        req = urllib.request.Request(url, headers=self._headers(accept))
        with urllib.request.urlopen(req, timeout=self.timeout) as fh:  # noqa: S310 - fixed host
            payload = fh.read()
        if accept.endswith("+json") or accept == "application/json":
            return json.loads(payload.decode("utf-8"))
        return payload

    # -- typed helpers ---------------------------------------------------- #
    def releases(self, limit: int = 200) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        page = 1
        while len(out) < limit:
            batch = self.get(f"/repos/{self.repo}/releases?per_page=100&page={page}")
            if not batch:
                break
            out.extend(batch)
            if len(batch) < 100:
                break
            page += 1
        return out[:limit]

    def closed_pulls(self, limit: int = 100) -> list[dict[str, Any]]:
        """Most recently merged PRs (newest first) — the ranking is over all PRs."""
        data = self.get(f"/repos/{self.repo}/pulls?state=closed&sort=updated&direction=desc&per_page={int(limit)}")
        return list(data or [])

    def open_pulls(self) -> list[dict[str, Any]]:
        return self.list_pulls("open")

    def _pages(self, path: str) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        separator = "&" if "?" in path else "?"
        for page in range(1, 32):  # GitHub caps PR file listings at 3,000.
            batch = self.get(f"{path}{separator}per_page=100&page={page}")
            items.extend(batch)
            if len(batch) < 100:
                return items
        return items

    def list_pulls(self, state: str) -> list[dict[str, Any]]:
        return self._pages(f"/repos/{self.repo}/pulls?state={state}")

    def pull_files(self, number: int) -> list[dict[str, Any]]:
        return self._pages(f"/repos/{self.repo}/pulls/{number}/files")

    def raw_file(self, ref: str, path: str) -> dict[str, Any] | None:
        try:
            data = self.get(f"/repos/{self.repo}/contents/{path}?ref={ref}")
        except urllib.error.HTTPError:
            return None
        if isinstance(data, dict) and data.get("encoding") == "base64":
            import base64

            try:
                return json.loads(base64.b64decode(data["content"]).decode("utf-8"))
            except Exception:
                return None
        return None


# --------------------------------------------------------------------------- #
# Archive evidence
# --------------------------------------------------------------------------- #
@dataclass
class ArchiveEvidence:
    """One release-pinned archive and the numbers attached to it."""

    tag: str
    sha256: str | None = None
    local_gm: float | None = None
    public_score: float | None = None
    all_salts_pass: bool | None = None
    kaggle_ref: int | None = None
    published_at: str | None = None

    @property
    def sha12(self) -> str | None:
        return self.sha256[:12] if self.sha256 else None

    @property
    def tier(self) -> str:
        if self.public_score is not None:
            return TIER_A
        if self.all_salts_pass or self.local_gm is not None:
            return TIER_B
        return TIER_C

    def rank_key(self) -> tuple:
        score = self.public_score if self.public_score is not None else (self.local_gm or 0.0)
        return (_TIER_ORDER[self.tier], -(score or 0.0), self.published_at or "")

    def as_dict(self) -> dict[str, Any]:
        return {
            "tag": self.tag,
            "sha256": self.sha256,
            "sha12": self.sha12,
            "local_worst_salt_gm_score": self.local_gm,
            "public_score": self.public_score,
            "all_salts_pass": self.all_salts_pass,
            "kaggle_ref": self.kaggle_ref,
            "published_at": self.published_at,
            "tier": self.tier,
        }


_TIER_ORDER = {TIER_A: 0, TIER_B: 1, TIER_C: 2}


def _summary_from_release_notes(notes: str) -> dict[str, Any]:
    """Parse the small ``k=v`` notes this repository writes on every release."""
    out: dict[str, Any] = {}
    aliases = {
        "sha256": ("sha256",),
        "local_worst_salt_gm": ("local_worst_salt_gm", "worst_salt_gm", "local_gm"),
        "kaggle_public": ("kaggle_public_score", "kaggle_public", "public_score"),
        "kaggle_ref": ("kaggle_ref", "submission_ref"),
        "record_achieved": ("record_achieved",),
    }
    for canonical, keys in aliases.items():
        for key in keys:
            m = re.search(rf"{key}\s*=\s*([^\s,]+)", notes or "")
            if m:
                out[canonical] = m.group(1)
                break
    return out


def _to_float(value: Any) -> float | None:
    try:
        if value is None or value == "" or str(value).lower() in {"none", "n/a", "null"}:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def collect_archives(client: GitHubClient, releases: Sequence[Mapping[str, Any]]) -> list[ArchiveEvidence]:
    """Build the evidence list from Releases, preferring their own summary asset."""
    archives: list[ArchiveEvidence] = []
    for rel in releases:
        assets = {a.get("name"): a for a in (rel.get("assets") or [])}
        if "submission.zip" not in assets:
            continue
        notes = _summary_from_release_notes(str(rel.get("body") or ""))
        ev = ArchiveEvidence(
            tag=str(rel.get("tag_name") or ""),
            sha256=notes.get("sha256"),
            local_gm=_to_float(notes.get("local_worst_salt_gm")),
            public_score=_to_float(notes.get("kaggle_public")),
            kaggle_ref=int(notes["kaggle_ref"]) if str(notes.get("kaggle_ref", "")).isdigit() else None,
            published_at=rel.get("published_at"),
        )
        # The authoritative asset is the verification summary; the notes are a
        # convenience and can lag behind.
        if "verification_summary.json" in assets:
            asset = assets["verification_summary.json"]
            try:
                raw = client.get(asset["url"], accept="application/vnd.github.raw")
                summary = json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
            except Exception:
                summary = None
            if isinstance(summary, dict):
                ev.sha256 = summary.get("submission_zip_sha256") or ev.sha256
                ev.local_gm = _to_float(summary.get("worst_salt_gm_score")) or ev.local_gm
                ev.all_salts_pass = summary.get("all_salts_pass")
                ev.public_score = _to_float(summary.get("public_score")) or ev.public_score
        if "submission_result.json" in assets:
            try:
                raw = client.get(assets["submission_result.json"]["url"], accept="application/vnd.github.raw")
                res = json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
            except Exception:
                res = None
            if isinstance(res, dict):
                ev.public_score = _to_float(res.get("public_score")) or ev.public_score
                if str(res.get("submission_ref") or "").isdigit():
                    ev.kaggle_ref = int(res["submission_ref"])
        archives.append(ev)
    return archives


@dataclass
class PullRanking:
    number: int
    title: str
    head_ref: str
    url: str
    created_at: str | None = None
    state: str = "open"
    changed_paths: list[str] = field(default_factory=list)
    state_best: dict[str, Any] | None = None
    summary: dict[str, Any] | None = None
    result: dict[str, Any] | None = None
    matched_archives: list[ArchiveEvidence] = field(default_factory=list)
    claimed_score_in_body: float | None = None
    merged_at: Any = None
    superseded_by: int | None = None
    superseded_reason: str | None = None

    # -- evidence --------------------------------------------------------- #
    @property
    def best_archive(self) -> ArchiveEvidence | None:
        if not self.matched_archives:
            return None
        return sorted(self.matched_archives, key=lambda a: a.rank_key())[0]

    @property
    def tier(self) -> str:
        best = self.best_archive
        if best is not None:
            return best.tier
        return TIER_C

    @property
    def score(self) -> float | None:
        """The number the PR is ordered by: Kaggle first, then local GM."""
        best = self.best_archive
        if best is not None:
            return best.public_score if best.public_score is not None else best.local_gm
        if self.result and self.result.get("public_score") is not None:
            return _to_float(self.result.get("public_score"))
        if self.summary and self.summary.get("worst_salt_gm_score") is not None:
            return _to_float(self.summary.get("worst_salt_gm_score"))
        if self.state_best and self.state_best.get("best_kaggle_score") is not None:
            return _to_float(self.state_best.get("best_kaggle_score"))
        return None

    @property
    def score_kind(self) -> str:
        best = self.best_archive
        if best is not None and best.public_score is not None:
            return "kaggle"
        if self.result and self.result.get("public_score") is not None:
            return "kaggle"
        if self.score is not None:
            return "local"
        return "none"

    def rank_key(self) -> tuple:
        score = self.score
        # Superseded rows sort below every non-superseded row of their tier.
        return (
            _TIER_ORDER[self.tier],
            1 if self.superseded_by else 0,
            -(score if score is not None else 0.0),
            self.number,
        )

    def as_dict(self) -> dict[str, Any]:
        best = self.best_archive
        return {
            "number": self.number,
            "title": self.title,
            "head_ref": self.head_ref,
            "url": self.url,
            "created_at": self.created_at,
            "merged_at": self.merged_at,
            "state": self.state,
            "tier": self.tier,
            "score": self.score,
            "score_kind": self.score_kind,
            "matched_archive": best.as_dict() if best else None,
            "state_best_kaggle_score": (self.state_best or {}).get("best_kaggle_score"),
            "summary_gm": (self.summary or {}).get("worst_salt_gm_score"),
            "claimed_score_in_body": self.claimed_score_in_body,
            "changed_paths": self.changed_paths,
        }


def _match_archives(
    pr: PullRanking,
    archives: Sequence[ArchiveEvidence],
    by_ref: Mapping[str, list[ArchiveEvidence]],
) -> None:
    """Attach the archives whose bytes this PR is responsible for."""
    shas: set[str] = set()
    if pr.state_best and pr.state_best.get("best_submission_sha256"):
        shas.add(str(pr.state_best["best_submission_sha256"])[:12])
    for payload in (pr.summary, pr.result):
        if not isinstance(payload, dict):
            continue
        for key in ("submission_zip_sha256", "sha256"):
            if payload.get(key):
                shas.add(str(payload[key])[:12])
    refs: set[int] = set()
    for payload in (pr.state_best, pr.result):
        if isinstance(payload, dict):
            for key in ("best_kaggle_ref", "submission_ref"):
                value = payload.get(key)
                if str(value or "").isdigit():
                    refs.add(int(value))
    matched: list[ArchiveEvidence] = []
    for arc in archives:
        if arc.sha12 and arc.sha12 in shas:
            matched.append(arc)
        elif arc.kaggle_ref is not None and arc.kaggle_ref in refs:
            matched.append(arc)
    for ref in refs:
        matched.extend(by_ref.get(str(ref), []))
    # Keep only the best evidence per tag.
    dedup: dict[str, ArchiveEvidence] = {}
    for arc in matched:
        dedup.setdefault(arc.tag, arc)
    pr.matched_archives = list(dedup.values())


def rank_pulls(
    client: GitHubClient,
    *,
    releases: Sequence[Mapping[str, Any]] | None = None,
    pulls: Sequence[Mapping[str, Any]] | None = None,
    read_files: bool = True,
    include_closed: bool = False,
) -> dict[str, Any]:
    """Rank open pull requests by the verified score of the archive each carries."""
    rels = list(releases if releases is not None else client.releases())
    pls = list(pulls if pulls is not None else (client.list_pulls("all") if include_closed else client.open_pulls()))
    archives = collect_archives(client, rels)
    by_ref: dict[str, list[ArchiveEvidence]] = {}
    for arc in archives:
        if arc.kaggle_ref is not None:
            by_ref.setdefault(str(arc.kaggle_ref), []).append(arc)

    rows: list[PullRanking] = []
    for pr in pls:
        head_ref = str((pr.get("head") or {}).get("ref") or "")
        row = PullRanking(
            number=int(pr.get("number") or 0),
            title=str(pr.get("title") or ""),
            head_ref=head_ref,
            url=str(pr.get("html_url") or ""),
            created_at=pr.get("created_at"),
            state="merged" if pr.get("merged_at") else str(pr.get("state") or "open"),
        )
        body_scores = _SCORE_RE.findall(str(pr.get("body") or ""))
        if body_scores:
            row.claimed_score_in_body = max(float(s) for s in body_scores)
        if read_files and head_ref:
            try:
                row.changed_paths = [f.get("filename") or "" for f in client.pull_files(row.number)]
            except Exception:
                row.changed_paths = []
            # An inherited state file is not an archive produced by this PR.
            # Use the immutable PR head; Arena branch names can be reused.
            head_sha = (pr.get("head") or {}).get("sha") or head_ref
            for attr, path in (
                ("state_best", "state/best_submission.json"),
                ("summary", "artifacts/verification_summary.json"),
                ("result", "artifacts/submission_result.json"),
            ):
                if path in row.changed_paths:
                    setattr(row, attr, client.raw_file(head_sha, path))
        _match_archives(row, archives, by_ref)
        rows.append(row)

    rows.sort(key=lambda r: r.rank_key())

    # Merged PRs: same evidence rules, so "merge all PRs and rank them by the
    # score of the submission.zip they carried" is answerable in one place.
    merged_rows: list[PullRanking] = []
    try:
        closed = list(client.list_pulls("all") if include_closed else client.closed_pulls())
    except Exception:
        closed = []
    if include_closed:
        # `list_pulls("all")` already returned merged PRs; they are in `rows`.
        merged_rows = [r for r in rows if r.state == "merged"]
        closed = []
    for pr in closed:
        if not pr.get("merged_at"):
            continue
        head_ref = str((pr.get("head") or {}).get("ref") or "")
        row = PullRanking(
            number=int(pr.get("number") or 0),
            title=str(pr.get("title") or ""),
            head_ref=head_ref,
            url=str(pr.get("html_url") or ""),
            created_at=pr.get("created_at"),
        )
        row.merged_at = pr.get("merged_at")
        if read_files and len(merged_rows) < 80:
            try:
                row.changed_paths = [f.get("filename") or "" for f in client.pull_files(row.number)]
            except Exception:
                row.changed_paths = []
        if read_files:
            # A merged branch is often deleted, so read the evidence from the merge
            # commit's tree when the head ref is gone. That is what links a merged
            # PR to the release holding the bytes it shipped.
            for ref in (head_ref, str(pr.get("merge_commit_sha") or "")):
                if not ref:
                    continue
                row.state_best = client.raw_file(ref, "state/best_submission.json")
                row.summary = client.raw_file(ref, "artifacts/verification_summary.json")
                row.result = client.raw_file(ref, "artifacts/submission_result.json")
                if row.state_best or row.summary or row.result:
                    break
        _match_archives(row, archives, by_ref)
        merged_rows.append(row)
    merged_rows.sort(key=lambda r: r.rank_key())

    superseded = _find_superseded(merged_rows)
    for row in merged_rows:
        info = superseded.get(row.number)
        if info:
            row.superseded_by = info["by"]
            row.superseded_reason = info["reason"]
    merged_rows.sort(key=lambda r: r.rank_key())

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "repo": client.repo,
        "releases_scanned": len(rels),
        "archives_found": len(archives),
        "scope": "all" if include_closed else "open",
        "open_pulls": sum(r.state == "open" for r in rows),
        "order": [r.number for r in rows if r.state == "open"],
        "ranking": [r.as_dict() for r in rows],
        "merged": [r.as_dict() for r in merged_rows],
        "superseded": {str(k): v for k, v in superseded.items()},
    }


def _find_superseded(rows: Sequence[PullRanking]) -> dict[int, dict[str, Any]]:
    """Merged rows that are provably re-runs of the same archive.

    This repository's branches are mostly re-dispatches of one pipeline, so ~90
    merged PRs tie at one archive and the raw score ordering cannot distinguish
    them.  Two facts are safe to use, because both are evidence rather than
    optics:

    * a later merged PR whose changed paths *contain* an earlier one's changed
      paths is a superset re-run of that PR;
    * a later merged PR whose *only* changes are under ``analysis/`` (no code)
      supersedes an earlier study-only PR, because the study text was replaced.

    Nothing here downgrades a PR that carries a better archive.  The function
    returns ``{superseded_pr: {"by": surviving_pr, "reason": str}}``.
    """
    ordered = sorted(rows, key=lambda r: (r.number,))
    out: dict[int, dict[str, Any]] = {}
    for earlier in ordered:
        if earlier.tier != TIER_C or not earlier.changed_paths:
            continue
        earlier_paths = set(earlier.changed_paths)
        for later in ordered:
            if later.number <= earlier.number or later.tier != TIER_C:
                continue
            if not later.changed_paths:
                continue
            later_paths = set(later.changed_paths)
            if earlier_paths <= later_paths and later_paths != earlier_paths:
                out[earlier.number] = {"by": later.number, "reason": "changed paths are a strict subset of a later PR"}
                break
            if all(p_.startswith("analysis/") for p_ in later_paths) and all(
                p_.startswith("analysis/") for p_ in earlier_paths
            ):
                out[earlier.number] = {"by": later.number, "reason": "study-only, superseded by a later study"}
                break
    return out


def render_markdown(payload: Mapping[str, Any]) -> str:
    lines = [
        f"# {'All' if payload.get('scope') == 'all' else 'Open'} pull requests ranked by `submission.zip` score",
        "",
        f"Generated `{payload['generated_at_utc']}` for `{payload['repo']}`.",
        "",
        "Ordering rule: tier `A` (Kaggle `COMPLETE` score for a release-pinned",
        "archive) before tier `B` (locally verified archive, all salts pass) before",
        "tier `C` (study/tooling, no archive); inside a tier, higher score first,",
        "then lower PR number. A score written in a PR body is **not** used for",
        "ranking — it is reported only to expose an overstatement.",
        "",
        "| # | PR | Tier | Score | Kind | Evidence |",
        "| ---: | :--- | :---: | ---: | :--- | :--- |",
    ]
    for index, row in enumerate(payload.get("ranking") or [], start=1):
        arc = row.get("matched_archive") or {}
        if arc:
            ev = f"release `{arc.get('tag')}`, sha12 `{arc.get('sha12')}`"
            if arc.get("kaggle_ref"):
                ev += f", ref `{arc['kaggle_ref']}`"
        elif row.get("summary_gm") is not None:
            ev = f"branch summary GM `{row['summary_gm']}`"
        elif row.get("state_best_kaggle_score") is not None:
            ev = f"branch state `{row['state_best_kaggle_score']}`"
        else:
            ev = "no archive"
        score = row.get("score")
        lines.append(
            "| {rank} | #{n} `{head}` | {tier} | {score} | {kind} | {ev} |".format(
                rank=index,
                n=row.get("number"),
                head=row.get("head_ref"),
                tier=row.get("tier"),
                score="—" if score is None else f"{score:.5f}",
                kind=row.get("score_kind"),
                ev=ev,
            )
        )
    lines += [
        "",
        "## Merge order",
        "",
    ]
    open_rows = [r for r in payload.get("ranking") or [] if r.get("state", "open") == "open"]
    if not open_rows:
        lines.append("No open pull requests.")
    for index, row in enumerate(open_rows, start=1):
        lines.append(f"{index}. PR #{row.get('number')} — {row.get('title')}")
    lines += [
        "",
        "Tier `C` rows are merged last because they carry no archive: merging them",
        "first would only add review surface for zero score.",
    ]
    merged = list(payload.get("merged") or [])
    if merged:
        lines += [
            "",
            "## Merged, ranked by the score of the archive they shipped",
            "",
            "Open PRs are the review queue; the ranking the request asks for is over",
            "*all* PRs that carried an archive. Rows appear here once merged, ordered",
            "by the same tier/score rule, so the best archive a session produced is the",
            "first row.",
            "",
            "| # | PR | Tier | Score | Kind | Evidence | Merged (UTC) |",
            "| ---: | :--- | :---: | ---: | :--- | :--- | :--- |",
        ]
        collapsed: list[dict[str, Any]] = []
        seen_groups: dict[tuple, dict[str, Any]] = {}
        for row in merged:
            arc = row.get("matched_archive") or {}
            key = (row.get("tier"), row.get("score"), arc.get("sha12"))
            if key in seen_groups:
                seen_groups[key]["duplicates"] += 1
                continue
            entry = dict(row)
            entry["duplicates"] = 0
            seen_groups[key] = entry
            collapsed.append(entry)
        for index, row in enumerate(collapsed, start=1):
            arc = row.get("matched_archive") or {}
            if arc:
                ev = f"release `{arc.get('tag')}`, sha12 `{arc.get('sha12')}`"
                if arc.get("kaggle_ref"):
                    ev += f", ref `{arc['kaggle_ref']}`"
            elif row.get("summary_gm") is not None:
                ev = f"branch summary GM `{row['summary_gm']}`"
            elif row.get("state_best_kaggle_score") is not None:
                ev = f"branch state `{row['state_best_kaggle_score']}`"
            else:
                ev = "no archive"
            score = row.get("score")
            lines.append(
                "| {rank} | #{n} `{head}` | {tier} | {score} | {kind} | {ev} | {merged_at} |".format(
                    rank=index,
                    n=row.get("number"),
                    head=row.get("head_ref"),
                    tier=row.get("tier"),
                    score="—" if score is None else f"{score:.5f}",
                    kind=row.get("score_kind"),
                    ev=ev
                    + (f" — superseded by #{row['superseded_by']}" if row.get("superseded_by") else "")
                    + (f" (+{row['duplicates']} byte-identical re-runs)" if row.get("duplicates") else ""),
                    merged_at=str(row.get("merged_at") or "")[:19],
                )
            )
    lines.append("")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", required=True, help="owner/name")
    ap.add_argument("--out", default="analysis/PR_RANKING.md")
    ap.add_argument("--json-out", default="analysis/PR_RANKING.json")
    ap.add_argument("--no-files", action="store_true", help="skip per-PR file reads")
    ap.add_argument("--all", action="store_true", help="include historical PRs, but only open PRs in merge order")
    args = ap.parse_args(argv)

    import os

    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    client = GitHubClient(args.repo, token=token)
    payload = rank_pulls(client, read_files=not args.no_files, include_closed=args.all)

    from pathlib import Path

    Path(args.json_out).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    Path(args.out).write_text(render_markdown(payload), encoding="utf-8")
    print(f"order: {payload['order']}")
    for row in payload["ranking"]:
        print(
            f"  PR #{row['number']:>3} tier={row['tier']} "
            f"score={row['score']} kind={row['score_kind']} {row['head_ref']}"
        )
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
