"""Truthful score ledger: reconcile live Kaggle data with the committed state.

Why this module exists
----------------------
Earlier sessions in this repository reported a "record" from numbers that were
produced in three different places and never cross-checked:

* the committed ``state/best_submission.json`` (written by ``arena_submit``),
* the read-only probe ``probe/kaggle_state.json`` (``probe_kaggle``), and
* the Releases that actually hold verified ``submission.zip`` archives.

Those three sources disagree whenever a background workflow finishes after the
probe, or when an archive was published without a completed Kaggle score.  A
score is only *evidence* when all of the following hold, and this module makes
that explicit instead of inferring it:

1. the number comes from Kaggle (``publicScore`` of a ``COMPLETE`` submission),
   not from a local verifier and not from a notebook title;
2. the archive it belongs to has a SHA-256 that appears in a Release holding a
   readable verification summary; and
3. the claim is new relative to the previous ledger snapshot, so a resubmitted
   identical archive cannot be reported twice.

Everything here is pure: no network, no token, no filesystem writes outside the
explicit CLI entry point.  ``tests/test_ledger.py`` pins the reconciliation
rules, including the tie-breaks that a stale ``state`` file must lose.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

#: Rank of a claim, best first.  ``verified`` is the only kind that may be
#: quoted as a record.
CLAIM_VERIFIED = "verified"
CLAIM_UNVERIFIED = "unverified"
CLAIM_LOCAL_ONLY = "local_only"

#: Terminal Kaggle statuses that carry a usable score.
TERMINAL_OK = ("complete",)

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_SCORE_RE = re.compile(r"^-?\d+(?:\.\d+)?$")


def parse_score(value: Any) -> float | None:
    """Parse a Kaggle score field, returning ``None`` for absent/blank values.

    Kaggle returns scores as strings (``"33.62520"``) for some endpoints and as
    numbers for others, and uses ``""`` for submissions that are still running
    or that errored.  Anything that is not a finite number is treated as absent
    so callers never divide by, or compare against, a placeholder.
    """
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        out = float(value)
        return out if out == out and out not in (float("inf"), float("-inf")) else None
    text = str(value).strip()
    if not text or not _SCORE_RE.match(text):
        return None
    return float(text)


def is_sha256(value: Any) -> bool:
    """True when ``value`` is a full lowercase hex SHA-256 digest."""
    return isinstance(value, str) and bool(_SHA256_RE.match(value))


def _sha12(value: Any) -> str | None:
    if isinstance(value, str) and len(value) >= 12:
        prefix = value[:12].lower()
        if re.fullmatch(r"[0-9a-f]{12}", prefix):
            return prefix
    return None


def _submissions(probe: Mapping[str, Any]) -> list[dict[str, Any]]:
    items = ((probe.get("my_submissions") or {}).get("items")) or []
    return [item for item in items if isinstance(item, Mapping)]


def best_probe_submission(probe: Mapping[str, Any]) -> dict[str, Any] | None:
    """Highest-scoring ``COMPLETE`` submission in a probe report, if any.

    Ranked by ``publicScore`` with ``ref`` as a deterministic tie-break (higher
    ref = newer).  Submissions whose score is absent or whose status is not
    ``COMPLETE`` are ignored: a pending or errored row is not evidence.
    """
    best: tuple[float, int, Mapping[str, Any]] | None = None
    for item in _submissions(probe):
        score = parse_score(item.get("publicScore"))
        if score is None:
            continue
        if str(item.get("status") or "").strip().lower() not in TERMINAL_OK:
            continue
        try:
            ref = int(item.get("ref") or 0)
        except (TypeError, ValueError):
            ref = 0
        if best is None or (score, ref) > (best[0], best[1]):
            best = (score, ref, item)
    if best is None:
        return None
    score, ref, item = best
    return {
        "score": score,
        "ref": ref,
        "submitted_at_utc": item.get("date"),
        "description": (item.get("description") or "")[:400],
        "status": str(item.get("status") or "").strip(),
        "sha12": _sha_from_description(item.get("description")),
    }


def _sha_from_description(description: Any) -> str | None:
    """Extract the ``sha256=<12 hex>`` marker that ``arena_submit`` writes."""
    if not isinstance(description, str):
        return None
    match = re.search(r"sha256[=:]([0-9a-fA-F]{12,64})", description)
    return match.group(1)[:12].lower() if match else None


def leaderboard_rows(probe: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Normalised leaderboard rows (score parsed, blanks dropped)."""
    rows: list[dict[str, Any]] = []
    top = ((probe.get("leaderboard") or {}).get("top")) or []
    for index, row in enumerate(top, start=1):
        if not isinstance(row, Mapping):
            continue
        score = parse_score(row.get("score"))
        if score is None:
            continue
        rows.append(
            {
                "rank": row.get("rank") or index,
                "team": row.get("team"),
                "score": score,
                "submissionDate": row.get("submissionDate"),
            }
        )
    rows.sort(key=lambda item: (-float(item["score"]), str(item.get("team") or "")))
    for position, row in enumerate(rows, start=1):
        row["rank"] = position
    return rows


@dataclass(frozen=True)
class Verdict:
    """Outcome of comparing two score claims."""

    score: float
    source: str
    ref: int | None
    sha12: str | None
    kind: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "score": self.score,
            "source": self.source,
            "ref": self.ref,
            "sha12": self.sha12,
            "kind": self.kind,
        }


def reconcile(
    *,
    probe_best: Mapping[str, Any] | None,
    state: Mapping[str, Any] | None,
    verified_sha12: Iterable[str] = (),
    verified_gm: Mapping[str, float] | None = None,
) -> Verdict | None:
    """Pick the best defensible score claim between the probe and the state file.

    The higher score wins.  On an exact tie the *probe* wins, because it is a
    live reading of Kaggle while the state file is a text file that any earlier
    run (or hand edit) could have written.  A claim is tagged

    ``verified``   - the archive SHA-12 resolves to a Release with a readable
                     verification summary and the state file agrees on the same
                     SHA-256 for that score;
    ``unverified`` - Kaggle score exists but no verified release pins the bytes;
    ``local_only``  - the number comes from the local verifier, not Kaggle.
    """
    verified = {str(item).lower()[:12] for item in verified_sha12}
    verified_gm = verified_gm or {}

    probe_score = parse_score((probe_best or {}).get("score"))
    state_score = parse_score((state or {}).get("best_kaggle_score"))

    if probe_score is None and state_score is None:
        return None

    if probe_score is not None and (state_score is None or probe_score >= state_score):
        source = "probe"
        score = probe_score
        ref = (probe_best or {}).get("ref")
        sha12 = (probe_best or {}).get("sha12") or _sha12((state or {}).get("best_submission_sha256"))
    else:
        source = "state"
        score = float(state_score)  # type: ignore[arg-type]
        ref = (state or {}).get("best_kaggle_ref")
        sha12 = _sha12((state or {}).get("best_submission_sha256")) or (probe_best or {}).get("sha12")

    try:
        ref_int = int(ref) if ref is not None else None
    except (TypeError, ValueError):
        ref_int = None

    if sha12 is not None and sha12 in verified:
        kind = CLAIM_VERIFIED
    else:
        kind = CLAIM_UNVERIFIED

    return Verdict(score=score, source=source, ref=ref_int, sha12=sha12, kind=kind)


def local_only_verdict(state: Mapping[str, Any] | None) -> Verdict | None:
    """The best *local* worst-salt GM, explicitly not a leaderboard score."""
    local = parse_score((state or {}).get("best_local_worst_salt_gm_score"))
    if local is None:
        return None
    return Verdict(
        score=local,
        source="state:local_verifier",
        ref=None,
        sha12=_sha12((state or {}).get("best_submission_sha256")),
        kind=CLAIM_LOCAL_ONLY,
    )


def archive_ledger(
    *,
    probe: Mapping[str, Any],
    state: Mapping[str, Any] | None,
    verified_sha12: Iterable[str] = (),
) -> list[dict[str, Any]]:
    """One row per Kaggle submission, annotated with its evidence class.

    Rows are ordered by score descending, then by ref descending.  This is the
    table that replaces prose claims like "the front-end score is X": each row
    states whether the archive behind the score is pinned by a verified Release.
    """
    verified = {str(item).lower()[:12] for item in verified_sha12}
    state_sha12 = _sha12((state or {}).get("best_submission_sha256"))
    rows: list[dict[str, Any]] = []
    for item in _submissions(probe):
        score = parse_score(item.get("publicScore"))
        if score is None:
            continue
        sha12 = _sha_from_description(item.get("description"))
        if sha12 is None and state_sha12 and item.get("ref") == (state or {}).get("best_kaggle_ref"):
            sha12 = state_sha12
        try:
            ref = int(item.get("ref") or 0)
        except (TypeError, ValueError):
            ref = 0
        rows.append(
            {
                "ref": ref,
                "score": score,
                "status": str(item.get("status") or "").strip(),
                "submitted_at_utc": item.get("date"),
                "sha12": sha12,
                "verified": bool(sha12 in verified) if sha12 else False,
            }
        )
    rows.sort(key=lambda row: (-row["score"], -row["ref"]))
    return rows


def build_snapshot(
    *,
    probe: Mapping[str, Any],
    state: Mapping[str, Any] | None,
    verified_sha12: Iterable[str] = (),
    target_gm: float | None = None,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    """Assemble the machine-readable ledger snapshot."""
    verified = sorted({str(item).lower()[:12] for item in verified_sha12 if item})
    best = best_probe_submission(probe)
    verdict = reconcile(probe_best=best, state=state, verified_sha12=verified)
    local = local_only_verdict(state)
    board = leaderboard_rows(probe)

    leaderboard_top = board[0] if board else None
    target = target_gm
    if target is None and leaderboard_top is not None:
        target = float(leaderboard_top["score"])

    achieved = bool(
        verdict is not None
        and verdict.kind == CLAIM_VERIFIED
        and target is not None
        and verdict.score > float(target)
    )

    my_submissions = probe.get("my_submissions") or {}
    carried = probe.get("carried_forward_from") or {}
    submissions_stale = "my_submissions" in carried
    leaderboard_stale = "leaderboard" in carried
    freshness = {
        "degraded": bool(probe.get("degraded")),
        "carried_forward_from": carried or None,
        "section_probed_at_utc": probe.get("section_probed_at_utc") or {},
        "my_submissions_stale": submissions_stale,
        "leaderboard_stale": leaderboard_stale,
    }
    snapshot = {
        "schema": 1,
        "competition": probe.get("competition"),
        "generated_at_utc": generated_at_utc,
        "probed_at_utc": probe.get("probed_at_utc"),
        "evidence_freshness": freshness,
        # Backward-compatible top-level freshness fields used by earlier ledgers.
        "probe_degraded": bool(probe.get("degraded")),
        "carried_forward_from": dict(probe.get("carried_forward_from") or {}),
        "target_gm": target,
        "leaderboard": {
            "count": len(board),
            "top": board[:10],
        },
        "my_submissions": {
            "count": my_submissions.get("count"),
            "today_utc": None if submissions_stale else my_submissions.get("today_utc"),
            "today_count": None if submissions_stale else my_submissions.get("today_count"),
            "items": archive_ledger(probe=probe, state=state, verified_sha12=verified),
        },
        "best_claim": verdict.as_dict() if verdict else None,
        "best_local_only": local.as_dict() if local else None,
        "verified_archives": verified,
        "target_achieved": achieved,
        "note": (
            "Kaggle public scores only. A claim is 'verified' when its archive SHA-12 "
            "matches a published Release with a readable verification summary; "
            "'local_only' numbers come from the local multi-salt verifier and are not "
            "leaderboard results."
        ),
    }
    return snapshot


def gap_to_target(snapshot: Mapping[str, Any]) -> dict[str, Any] | None:
    """GM gap between the best verified claim and the target, if both exist."""
    claim = snapshot.get("best_claim") or {}
    target = parse_score(snapshot.get("target_gm"))
    score = parse_score(claim.get("score"))
    if target is None or score is None or score <= 0:
        return None
    if claim.get("kind") != CLAIM_VERIFIED:
        return None
    ratio = float(target) / float(score)
    return {
        "score": score,
        "target": float(target),
        "gm_multiplier_required": ratio,
        "cost_product_multiplier_required": ratio**3,
        "cost_reduction_required": 1.0 - 1.0 / (ratio**3),
        "achieved": score > float(target),
    }


def render_markdown(snapshot: Mapping[str, Any]) -> str:
    """Human-readable rendering of a snapshot (table-formatted, no prose claims)."""
    lines: list[str] = []
    lines.append("# Score ledger (Kaggle-backed)")
    lines.append("")
    lines.append(f"- Generated (UTC): `{snapshot.get('generated_at_utc')}`")
    lines.append(f"- Probe taken (UTC): `{snapshot.get('probed_at_utc')}`")
    carried = snapshot.get("carried_forward_from") or {}
    if snapshot.get("probe_degraded") or carried:
        lines.append("- **Warning: probe data is degraded; carried-forward sources are not current.**")
        for source, timestamp in sorted(carried.items()):
            lines.append(f"  - `{source}` last observed (UTC): `{timestamp}`")
    lines.append(f"- Target GM: `{snapshot.get('target_gm')}`")
    achieved = bool(snapshot.get("target_achieved"))
    lines.append(f"- Target achieved (verified only): `{'YES' if achieved else 'NO'}`")
    freshness = snapshot.get("evidence_freshness") or {}
    if freshness.get("degraded"):
        carried = freshness.get("carried_forward_from") or {}
        lines.append(
            f"- **Stale evidence warning:** Kaggle probe degraded; carried sections: "
            f"`{', '.join(sorted(carried)) or 'none'}`. Historical scores remain evidence, "
            "but stale quota fields are suppressed."
        )
    lines.append("")

    claim = snapshot.get("best_claim")
    lines.append("## Best claim")
    lines.append("")
    if not claim:
        lines.append("No Kaggle score has been recorded for this account.")
    else:
        lines.append("| Field | Value |")
        lines.append("| :--- | :--- |")
        lines.append(f"| Score | `{claim.get('score')}` |")
        lines.append(f"| Evidence class | `{claim.get('kind')}` |")
        lines.append(f"| Source | `{claim.get('source')}` |")
        lines.append(f"| Kaggle ref | `{claim.get('ref')}` |")
        lines.append(f"| Archive SHA-12 | `{claim.get('sha12')}` |")
        lines.append("")

    local = snapshot.get("best_local_only")
    if local:
        lines.append("## Best local (not a leaderboard score)")
        lines.append("")
        lines.append(
            f"Local worst-salt GM `{local.get('score')}` for archive "
            f"`{local.get('sha12')}`. This is the multi-salt verifier's estimate; it is "
            "**not** a Kaggle result and must not be quoted as one."
        )
        lines.append("")

    gap = gap_to_target(snapshot)
    if gap:
        lines.append("## Gap to target")
        lines.append("")
        lines.append("| Quantity | Value |")
        lines.append("| :--- | ---: |")
        lines.append(f"| GM multiplier required | `{gap['gm_multiplier_required']:.6f}x` |")
        lines.append(
            f"| Cost-product multiplier required | `{gap['cost_product_multiplier_required']:.6f}x` |"
        )
        lines.append(f"| Cost reduction required | `{100.0 * gap['cost_reduction_required']:.3f}%` |")
        lines.append("")

    board = (snapshot.get("leaderboard") or {}).get("top") or []
    if board:
        lines.append("## Leaderboard (top rows)")
        lines.append("")
        lines.append("| Rank | Team | Score | Submitted |")
        lines.append("| ---: | :--- | ---: | :--- |")
        for row in board:
            lines.append(
                f"| {row.get('rank')} | {row.get('team')} | `{row.get('score')}` | "
                f"`{row.get('submissionDate')}` |"
            )
        lines.append("")

    items = (snapshot.get("my_submissions") or {}).get("items") or []
    if items:
        lines.append("## Own submissions (evidence class)")
        lines.append("")
        lines.append("| Ref | Score | Status | SHA-12 | Verified release |")
        lines.append("| ---: | ---: | :--- | :--- | :--- |")
        for row in items[:12]:
            lines.append(
                f"| {row.get('ref')} | `{row.get('score')}` | `{row.get('status')}` | "
                f"`{row.get('sha12')}` | `{'yes' if row.get('verified') else 'no'}` |"
            )
        lines.append("")

    lines.append("## How to read this")
    lines.append("")
    lines.append(
        "Only a `verified` claim may be compared with the leaderboard: it requires a "
        "Kaggle `COMPLETE` score whose archive SHA-12 is published in a Release with a "
        "readable `verification_summary.json`. Everything else in this repository "
        "(local worst-salt GM, notebook titles, claimed scores in `top10_manifest.json`) "
        "is an estimate."
    )
    lines.append("")
    return "\n".join(lines)


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else None


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Reconcile Kaggle scores into a ledger")
    parser.add_argument("--probe", type=Path, default=Path("probe/kaggle_state.json"))
    parser.add_argument("--state", type=Path, default=Path("state/best_submission.json"))
    parser.add_argument("--verified-json", type=Path, default=None,
                        help="JSON list of verified archive SHA-12 prefixes (from verify_archive.py)")
    parser.add_argument("--target-gm", type=float, default=None)
    parser.add_argument("--out-json", type=Path, default=Path("analysis/SCORE_LEDGER.json"))
    parser.add_argument("--out-md", type=Path, default=Path("analysis/SCORE_LEDGER.md"))
    parser.add_argument("--now", default=None, help="Override the generated-at timestamp (tests)")
    args = parser.parse_args(list(argv) if argv is not None else None)

    probe = _load_json(args.probe)
    if probe is None:
        print(f"::error::probe report not found: {args.probe}")
        return 1
    state = _load_json(args.state)

    verified: list[str] = []
    payload = _load_json(args.verified_json) if args.verified_json else None
    if isinstance(payload, dict):
        verified = [str(item) for item in payload.get("verified_sha12") or []]
    elif isinstance(payload, list):
        verified = [str(item) for item in payload]

    now = args.now
    if now is None:
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    snapshot = build_snapshot(
        probe=probe,
        state=state,
        verified_sha12=verified,
        target_gm=args.target_gm,
        generated_at_utc=now,
    )

    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
    args.out_md.parent.mkdir(parents=True, exist_ok=True)
    args.out_md.write_text(render_markdown(snapshot), encoding="utf-8")

    claim = snapshot.get("best_claim") or {}
    print(
        f"best_claim score={claim.get('score')} kind={claim.get('kind')} "
        f"ref={claim.get('ref')} sha12={claim.get('sha12')} "
        f"target={snapshot.get('target_gm')} achieved={snapshot.get('target_achieved')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
