"""Promote the best already-verified candidate Release into the submit path.

A scheduled ``build_verify_submit`` round can legitimately end without a fresh
certificate (harvest-only round, optimizer infeasible, verification budget
spent).  In that case the repository must still submit the strongest archive it
has ever verified, otherwise the "always submit the highest-scoring
submission.zip" requirement is silently violated.

This module is the deterministic, unit-tested core of that fallback:

1. discover ``candidate-*`` Release tags,
2. read each release's ``verification_summary.json`` (worst-salt GM + all-pass),
3. pick the best *all-salts-passing* candidate,
4. materialise its ``submission.zip`` next to its summary in a certificate
   directory that :mod:`vqcc.portfolio_rank` already understands.

It never talks to GitHub's API itself; the workflow collects summaries and the
archive (``gh release download``), and passes plain paths in.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence

DEFAULT_PREFIX = "candidate-"


class PromoteError(RuntimeError):
    """Raised when no submit-safe candidate can be promoted."""


@dataclass(frozen=True)
class Candidate:
    """One release-level candidate archive."""

    tag: str
    summary_path: Path
    worst_salt_gm_score: float
    all_salts_pass: bool
    zip_path: Path | None = None

    @property
    def rank_key(self) -> tuple[float, int]:
        return (self.worst_salt_gm_score, 1 if self.all_salts_pass else 0)


def _score_of(summary_path: Path) -> tuple[float, bool]:
    try:
        data: Any = json.loads(summary_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return (0.0, False)
    if not isinstance(data, dict):
        return (0.0, False)
    worst = data.get("worst_salt_gm_score")
    try:
        worst_f = float(worst) if worst is not None else 0.0
    except (TypeError, ValueError):
        worst_f = 0.0
    all_pass = bool(data.get("all_salts_pass"))
    per_salt = data.get("per_salt")
    if isinstance(per_salt, dict):
        for info in per_salt.values():
            if isinstance(info, dict) and info.get("all_pass") is False:
                all_pass = False
    return (worst_f, all_pass)


def discover(release_dir: Path, prefix: str = DEFAULT_PREFIX) -> list[Candidate]:
    """Every ``<release_dir>/<tag>/verification_summary.json`` under *release_dir*."""
    root = Path(release_dir)
    if not root.is_dir():
        return []
    out: list[Candidate] = []
    for child in sorted(root.iterdir()):
        if not child.is_dir():
            continue
        if prefix and not child.name.startswith(prefix):
            continue
        summary = child / "verification_summary.json"
        if not summary.is_file():
            continue
        worst, all_pass = _score_of(summary)
        zip_path = child / "submission.zip"
        out.append(
            Candidate(
                tag=child.name,
                summary_path=summary,
                worst_salt_gm_score=worst,
                all_salts_pass=all_pass,
                zip_path=zip_path if zip_path.is_file() else None,
            )
        )
    return out


def select(
    candidates: Iterable[Candidate],
    *,
    require_all_pass: bool = True,
    min_score: float | None = None,
) -> Candidate:
    """Best candidate by (worst-salt GM, all-pass) among submit-safe ones."""
    pool = [c for c in candidates if c.zip_path is not None]
    if require_all_pass:
        pool = [c for c in pool if c.all_salts_pass]
    if min_score is not None:
        pool = [c for c in pool if c.worst_salt_gm_score >= float(min_score)]
    if not pool:
        raise PromoteError("no submit-safe candidate archive available")
    return max(pool, key=lambda c: c.rank_key)


def stage(candidate: Candidate, cert_dir: Path) -> Path:
    """Copy the candidate into ``<cert_dir>/<tag>/`` and return the zip path."""
    dest = Path(cert_dir) / candidate.tag
    dest.mkdir(parents=True, exist_ok=True)
    zip_path = candidate.zip_path
    if zip_path is None or not zip_path.is_file():
        raise PromoteError(f"{candidate.tag} has no submission.zip")
    out = dest / "submission.zip"
    if out.resolve() != zip_path.resolve():
        shutil.copyfile(zip_path, out)
    if candidate.summary_path.is_file():
        shutil.copyfile(candidate.summary_path, dest / "verification_summary.json")
    return out


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Promote the best verified candidate Release")
    p.add_argument("--release-dir", type=Path, default=Path("artifacts/releases"))
    p.add_argument("--cert-dir", type=Path, default=Path("artifacts/certificates"))
    p.add_argument("--prefix", default=DEFAULT_PREFIX)
    p.add_argument("--min-score", type=float, default=None)
    p.add_argument("--allow-partial", action="store_true", help="accept non-all-pass candidates")
    p.add_argument("--out", type=Path, default=None, help="write promotion record JSON here")
    p.add_argument("--print-zip", action="store_true")
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    cands = discover(args.release_dir, prefix=args.prefix)
    if not cands:
        print(f"::warning::no candidate releases under {args.release_dir}", file=sys.stderr)
        return 1
    for c in cands:
        print(
            f"candidate {c.tag}: worst_salt={c.worst_salt_gm_score:.5f} "
            f"all_pass={c.all_salts_pass} zip={'yes' if c.zip_path else 'no'}"
        )
    try:
        best = select(cands, require_all_pass=not args.allow_partial, min_score=args.min_score)
        zip_path = stage(best, args.cert_dir)
    except PromoteError as exc:
        print(f"::warning::{exc}", file=sys.stderr)
        return 1
    record = {
        "promoted_tag": best.tag,
        "worst_salt_gm_score": best.worst_salt_gm_score,
        "all_salts_pass": best.all_salts_pass,
        "zip": str(zip_path),
    }
    text = json.dumps(record, indent=2)
    print(text)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    if args.print_zip:
        print(zip_path)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
