"""One auditable record round: measure -> select -> verify -> submit -> record.

This is the module the `Final Push` workflow drives. It exists because the sandbox
that edits this repository cannot read GitHub Actions logs and cannot reach Kaggle, so
*every* result of a round must be committed to git as machine-readable JSON.

Policy implemented here (operator instruction for this session):

* the highest-scoring `submission.zip` that exists **must** be submitted;
* a submission is only described as a record when Kaggle returns a `COMPLETE`
  `publicScore` strictly greater than :data:`vqcc.TARGET_GM_SCORE`;
* nothing is submitted twice in the same UTC day when the archive SHA-256 was already
  scored, because the account has 5 slots/UTC-day and re-uploading a known archive
  burns one for no information.

The module is deliberately conservative about *claims* and aggressive about
*submitting*: it prefers to spend a quota slot on real evidence.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import sys
import tempfile
import time
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from vqcc import MAX_DAILY_SUBMISSIONS, REF_COST, TARGET_GM_SCORE

STATE_PATH = Path("state/best_submission.json")
LEDGER_PATH = Path("analysis/SCORE_LEDGER.json")
PROBE_PATH = Path("probe/kaggle_state.json")
ROUND_DIR = Path("analysis/rounds")


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Quota / already-scored accounting (uses only committed evidence)
# ---------------------------------------------------------------------------


def submissions_today(probe: Mapping[str, Any] | None, *, today: str | None = None) -> list[dict[str, Any]]:
    """Submission records the probe attributes to ``today`` (UTC)."""
    day = today or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    items = ((probe or {}).get("my_submissions") or {}).get("items") or []
    out = []
    for it in items:
        when = str(it.get("date") or it.get("submitted_at_utc") or "")
        if when.startswith(day):
            out.append(it)
    return out


def already_scored(probe: Mapping[str, Any] | None, sha256: str) -> dict[str, Any] | None:
    """Return the prior submission record for this archive hash, if any.

    The probe's own records do not carry the archive hash, but the pipeline writes it
    into the submission ``description`` (``sha256=<sha12>``), which Kaggle echoes back.
    """
    sha12 = sha256[:12]
    items = ((probe or {}).get("my_submissions") or {}).get("items") or []
    for it in items:
        desc = str(it.get("description") or "")
        if sha12 in desc and str(it.get("status") or "").lower() == "complete":
            return it
    return None


# ---------------------------------------------------------------------------
# Score arithmetic on a measured verification summary
# ---------------------------------------------------------------------------


def gm_from_costs(costs: Mapping[str, float]) -> float:
    """Exact competition GM from the three per-task costs."""
    ratios = []
    for task, ref in REF_COST.items():
        cost = float(costs.get(task) or 0.0)
        if cost <= 0:
            return 0.0
        ratios.append(ref / cost)
    return float(math.prod(ratios) ** (1.0 / 3.0))


def summary_gm(summary: Mapping[str, Any]) -> float | None:
    """Read the worst-salt GM out of an official verification summary."""
    for key in ("worst_salt_gm_score", "best_local_worst_salt_gm_score"):
        v = summary.get(key)
        if isinstance(v, (int, float)) and v > 0:
            return float(v)
    salts = summary.get("salts") or {}
    values = [
        float(s.get("gm_score"))
        for s in salts.values()
        if isinstance(s, Mapping) and isinstance(s.get("gm_score"), (int, float))
    ]
    return min(values) if values else None


def summary_all_pass(summary: Mapping[str, Any]) -> bool:
    if "all_salts_pass" in summary:
        return bool(summary["all_salts_pass"])
    salts = summary.get("salts") or {}
    if not salts:
        return False
    return all(bool(s.get("passed")) for s in salts.values() if isinstance(s, Mapping))


# ---------------------------------------------------------------------------
# Round
# ---------------------------------------------------------------------------


@dataclass
class RoundResult:
    status: str
    detail: str
    archive: str | None = None
    sha256: str | None = None
    local_gm: float | None = None
    submitted: bool = False
    submission_ref: int | None = None
    public_score: float | None = None
    record: bool = False
    extra: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        d = {
            "generated_at_utc": _utc_now(),
            "target_gm": TARGET_GM_SCORE,
            "status": self.status,
            "detail": self.detail,
            "archive": self.archive,
            "sha256": self.sha256,
            "local_worst_salt_gm": self.local_gm,
            "submitted": self.submitted,
            "submission_ref": self.submission_ref,
            "public_score": self.public_score,
            "record_achieved": self.record,
        }
        d.update(self.extra)
        return d


def write_round(result: RoundResult, *, state_path: Path = STATE_PATH) -> Path:
    """Write the round record into the repo and update the canonical state."""
    ROUND_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = ROUND_DIR / f"round_{stamp}.json"
    path.write_text(json.dumps(result.as_dict(), indent=2) + "\n", encoding="utf-8")

    state: dict[str, Any] = {}
    if state_path.is_file():
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
        except ValueError:
            state = {}
    history = state.get("history") or []
    history.append(result.as_dict())
    state["history"] = history[-40:]
    if result.public_score is not None and result.public_score > float(state.get("best_kaggle_score") or 0):
        state["best_kaggle_score"] = result.public_score
        state["best_kaggle_ref"] = result.submission_ref
    if result.local_gm is not None and result.local_gm > float(state.get("best_local_worst_salt_gm_score") or 0):
        state["best_local_worst_salt_gm_score"] = result.local_gm
    if result.sha256 and (result.local_gm or 0) >= float(state.get("best_local_worst_salt_gm_score") or 0):
        state["best_submission_sha256"] = result.sha256
    state["last_checked_utc"] = _utc_now()
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    return path


def submit_archive(
    zip_path: Path,
    *,
    summary_path: Path | None,
    description: str,
    dry_run: bool = False,
    poll_timeout_s: float = 2400.0,
    ignore_quota: bool = False,
) -> dict[str, Any]:
    """Submit through the repo's proven `kaggle_api` transport and poll.

    Delegates to :func:`vqcc.arena_submit.submit_archive`, which enforces the four-salt
    Stage-B summary and SHA-256 pin before it uploads. Quota is *not* re-checked there
    when ``ignore_quota`` is set, because :func:`run_round` has already done that
    accounting against the committed probe.
    """
    from vqcc.arena_submit import submit_archive as _submit

    return _submit(
        zip_path=zip_path,
        summary_path=summary_path,
        state_path=STATE_PATH,
        description=description,
        dry_run=dry_run,
        ignore_quota=ignore_quota,
        poll_timeout_s=poll_timeout_s,
    )


def run_round(
    *,
    candidate_zip: Path | None,
    fallback_zip: Path | None,
    probe: Mapping[str, Any] | None,
    submit: bool,
    dry_run: bool,
    min_local_gm: float,
    force: bool = False,
) -> RoundResult:
    """Choose the archive per policy, submit it, and describe the outcome truthfully."""
    chosen: Path | None = None
    local_gm: float | None = None
    summary: dict[str, Any] = {}
    source = "none"

    if candidate_zip is not None and candidate_zip.is_file():
        s = candidate_zip.with_name("verification_summary.json")
        if s.is_file():
            summary = json.loads(s.read_text(encoding="utf-8"))
            local_gm = summary_gm(summary)
        if summary and summary_all_pass(summary) and local_gm is not None and local_gm >= min_local_gm:
            chosen, source = candidate_zip, "candidate"
        else:
            if not submit:
                chosen = candidate_zip
                source = "candidate-unverified"

    if chosen is None and fallback_zip is not None and fallback_zip.is_file():
        chosen, source = fallback_zip, "fallback"
        s = fallback_zip.with_name("verification_summary.json")
        if s.is_file():
            summary = json.loads(s.read_text(encoding="utf-8"))
            local_gm = summary_gm(summary)

    if chosen is None:
        return RoundResult(
            status="no_archive",
            detail="Neither a candidate nor a fallback archive was available; nothing submitted.",
        )

    sha = _sha256(chosen)
    result = RoundResult(
        status="selected",
        detail=f"selected the {source} archive",
        archive=str(chosen),
        sha256=sha,
        local_gm=local_gm,
        extra={"source": source, "summary_all_pass": summary_all_pass(summary) if summary else None},
    )

    # A fallback archive is only admissible when its own summary passes every salt and
    # pins this exact zip; otherwise we would spend a quota slot on bytes whose
    # acceptance is unproven (the competition zeroes a submission if any task fails).
    if source == "fallback":
        pinned = summary.get("submission_zip_sha256")
        verified = (
            summary_all_pass(summary)
            and local_gm is not None
            and local_gm >= min_local_gm
            and isinstance(pinned, str)
            and pinned.lower() == sha.lower()
        )
        result.extra["fallback_verified"] = bool(verified)
        if not verified:
            result.status = "skipped_unverified_fallback"
            result.detail = (
                "the fallback archive is not pinned by a passing summary "
                f"(all_salts_pass={summary_all_pass(summary) if summary else None}, "
                f"sha_pinned={(pinned or '')[:12] if isinstance(pinned, str) else None} vs {sha[:12]}); "
                "refusing to spend a daily slot on an archive whose acceptance is unproven."
            )
            return result

    prior = already_scored(probe, sha)
    today = submissions_today(probe)
    result.extra["submissions_today_before"] = len(today)
    result.extra["already_scored_ref"] = (prior or {}).get("ref")

    if not submit:
        result.status = "dry_run"
        result.detail = "submission disabled by request (dry run); the archive was selected and hashed only."
        return result
    if prior is not None and not force:
        result.status = "skipped_already_scored"
        result.detail = (
            f"archive {sha[:12]} already scored on Kaggle as ref {prior.get('ref')} "
            f"({prior.get('publicScore')}); re-uploading would burn a daily slot for no information."
        )
        result.submission_ref = int(prior.get("ref") or 0) or None
        try:
            result.public_score = float(prior.get("publicScore")) if prior.get("publicScore") else None
        except (TypeError, ValueError):
            result.public_score = None
        return result
    if len(today) >= MAX_DAILY_SUBMISSIONS and not force:
        result.status = "skipped_quota"
        result.detail = f"{len(today)}/{MAX_DAILY_SUBMISSIONS} submissions already used today (UTC)."
        return result

    desc = f"vqcc {source} sha256={sha[:12]} gm={local_gm if local_gm is not None else 'n/a'} target={TARGET_GM_SCORE}"
    candidate_summary = chosen.with_name("verification_summary.json")
    try:
        outcome = submit_archive(
            chosen,
            summary_path=candidate_summary if candidate_summary.is_file() else None,
            description=desc,
            dry_run=dry_run,
            poll_timeout_s=float(os.environ.get("VQCC_POLL_TIMEOUT_S", "2400")),
            ignore_quota=force,
        )
    except Exception as exc:  # noqa: BLE001
        result.status = "submit_error"
        result.detail = f"{type(exc).__name__}: {exc}"
        return result

    result.submitted = bool(outcome.get("submitted"))
    ref = outcome.get("submission_ref")
    result.submission_ref = int(ref) if isinstance(ref, (int, float)) else None
    score = outcome.get("public_score")
    try:
        result.public_score = float(score) if score not in (None, "") else None
    except (TypeError, ValueError):
        result.public_score = None
    result.extra["kaggle_status"] = outcome.get("status")
    result.extra["transport"] = outcome.get("transport")
    result.extra["description"] = desc

    if result.public_score is not None:
        result.record = result.public_score > TARGET_GM_SCORE
        result.status = "complete"
        result.detail = (
            f"Kaggle returned {result.public_score} for ref {result.submission_ref}; "
            + (
                f"this EXCEEDS the {TARGET_GM_SCORE} target."
                if result.record
                else f"the {TARGET_GM_SCORE} target is NOT reached."
            )
        )
    else:
        result.status = "submitted_pending"
        result.detail = "the submission was accepted but no final score was observed in the poll window."
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run one auditable record round")
    parser.add_argument("--candidate-zip", type=Path, default=None)
    parser.add_argument("--fallback-zip", type=Path, default=None)
    parser.add_argument("--probe", type=Path, default=PROBE_PATH)
    parser.add_argument("--submit", action="store_true", default=True)
    parser.add_argument("--no-submit", dest="submit", action="store_false")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--min-local-gm", type=float, default=33.6)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--out", type=Path, default=Path("analysis/ROUND_RESULT.json"))
    args = parser.parse_args(list(argv) if argv is not None else None)

    probe: dict[str, Any] | None = None
    if args.probe.is_file():
        try:
            probe = json.loads(args.probe.read_text(encoding="utf-8"))
        except ValueError:
            probe = None

    result = run_round(
        candidate_zip=args.candidate_zip,
        fallback_zip=args.fallback_zip,
        probe=probe,
        submit=args.submit,
        dry_run=args.dry_run,
        min_local_gm=args.min_local_gm,
        force=args.force,
    )
    write_round(result)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result.as_dict(), indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result.as_dict(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
