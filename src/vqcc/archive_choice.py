"""Decide whether a fresh build may replace the measured-best archive.

Why this exists
---------------
The pipeline's upload path is deliberately "always submit": an archive that is
built and verified is uploaded rather than held back.  That is the right default
while a build is improving, but on 2026-12-10 it cost five Kaggle slots and
produced five *regressions*:

* the ten highest-scoring public entries share one ``invsqrt.kmb`` and one
  ``dqi.kmb`` (byte-identical to the incumbent's) and differ only in the
  ``dfthcsos`` factorization;
* a rebuild from those variants verified locally at ``33.6251325`` (four salts,
  all PASS) — statistically identical to the recorded best ``33.6251437``
  (margin ``-1.1e-5``, i.e. *below* it) — and scored ``33.57394`` publicly,
  ``0.05126`` worse than the incumbent's ``33.62520``.

The local four-salt GM therefore cannot certify a public improvement of that
size, so a fresh archive that does not beat the recorded best by at least
:data:`vqcc.MIN_SUBMISSION_DELTA` must not displace the archive that already
holds the score.  ``choose_archive`` is that rule, in one testable place.

Usage::

    PYTHONPATH=src python -m vqcc.archive_choice \
        --fresh-summary artifacts/verification_summary.json \
        --state state/best_submission.json \
        --json-out artifacts/archive_choice.json
    # prints "fresh" or "incumbent"
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Mapping

from vqcc import MIN_SUBMISSION_DELTA

__all__ = ["choose_archive", "read_json", "main"]


def read_json(path: Path | str) -> dict[str, Any] | None:
    """Return a parsed JSON object, or ``None`` when the file is absent/invalid."""
    p = Path(path)
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _num(value: Any) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if out == out else None  # NaN guard


def choose_archive(
    fresh_gm: float | None,
    recorded_best_gm: float | None,
    *,
    delta: float = MIN_SUBMISSION_DELTA,
    fresh_present: bool = True,
) -> dict[str, Any]:
    """Decide between the fresh build and the archive that holds the record.

    Parameters
    ----------
    fresh_gm:
        Worst-salt geometric-mean score of the freshly built archive
        (``verification_summary.json`` → ``worst_salt_gm_score``).
    recorded_best_gm:
        Worst-salt score of the archive that currently holds the best Kaggle
        result (``state/best_submission.json`` →
        ``best_local_worst_salt_gm_score``).
    delta:
        Minimum local improvement required to justify spending a Kaggle slot on
        a *new* archive.  Defaults to :data:`vqcc.MIN_SUBMISSION_DELTA`.
    fresh_present:
        ``False`` when no fresh archive was produced at all.

    Returns
    -------
    dict with ``choice`` (``"fresh"`` or ``"incumbent"``), ``margin``,
    ``required_margin`` and a human-readable ``reason``.
    """
    req = float(delta)
    if not fresh_present or fresh_gm is None:
        return {
            "choice": "incumbent",
            "margin": None,
            "required_margin": req,
            "reason": "no verified fresh archive was produced",
        }
    fresh = float(fresh_gm)
    if recorded_best_gm is None:
        return {
            "choice": "fresh",
            "margin": None,
            "required_margin": req,
            "reason": "no recorded best local score to defend; a verified fresh build is the best evidence available",
        }
    best = float(recorded_best_gm)
    margin = fresh - best
    if margin >= req:
        return {
            "choice": "fresh",
            "margin": margin,
            "required_margin": req,
            "reason": "fresh build improves the recorded best by at least the required margin",
        }
    return {
        "choice": "incumbent",
        "margin": margin,
        "required_margin": req,
        "reason": (
            "fresh build does not beat the recorded best by the required margin; "
            "keep the archive that already holds the score"
        ),
    }


def decide_from_files(
    fresh_summary: Mapping[str, Any] | None,
    state: Mapping[str, Any] | None,
    *,
    delta: float = MIN_SUBMISSION_DELTA,
) -> dict[str, Any]:
    """Convenience wrapper over :func:`choose_archive` for the two JSON files."""
    fresh_gm = _num((fresh_summary or {}).get("worst_salt_gm_score"))
    best_gm = _num((state or {}).get("best_local_worst_salt_gm_score"))
    return choose_archive(
        fresh_gm,
        best_gm,
        delta=delta,
        fresh_present=fresh_summary is not None,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh-summary", default="artifacts/verification_summary.json")
    parser.add_argument("--state", default="state/best_submission.json")
    parser.add_argument("--delta", type=float, default=MIN_SUBMISSION_DELTA)
    parser.add_argument("--json-out", default=None)
    args = parser.parse_args(argv)

    fresh = read_json(args.fresh_summary)
    state = read_json(args.state)
    decision = decide_from_files(fresh, state, delta=args.delta)
    decision["fresh_summary_present"] = fresh is not None
    decision["state_present"] = state is not None
    decision["best_release_tag"] = (state or {}).get("best_release_tag")
    decision["best_submission_sha256"] = (state or {}).get("best_submission_sha256")

    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(decision, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(decision["choice"])
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
