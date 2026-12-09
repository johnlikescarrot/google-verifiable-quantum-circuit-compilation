"""Read-only Kaggle state probe (competition leaderboard, own submissions, public code frontier).

Writes a single JSON report (never the token) so that GitHub Actions runs can be
inspected from the repository, since Actions logs are not always retrievable.

Usage:
    KAGGLE_API_TOKEN=... PYTHONPATH=src python -m vqcc.probe_kaggle \
        --out probe/kaggle_state.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping

import requests

from vqcc import COMPETITION_ID, COMPETITION_SLUG

BASE = "https://www.kaggle.com/api/v1"
TIMEOUT = 60


def _session() -> requests.Session:
    token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if not token:
        raise RuntimeError("KAGGLE_API_TOKEN is missing or empty")
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/json"})
    return s


#: Status codes worth retrying: Kaggle rate-limits per endpoint, and the probe
#: hits three endpoints in a row (a 2026-12-08 run lost both the submission list
#: and the code frontier to 429s that a short backoff would have ridden out).
RETRYABLE_STATUS = frozenset({408, 425, 429, 500, 502, 503, 504})
MAX_ATTEMPTS = 5
BASE_DELAY_S = 4.0
MAX_DELAY_S = 90.0
PACING_S = 1.5


def _retry_after_seconds(resp: requests.Response) -> float | None:
    headers = getattr(resp, "headers", None) or {}
    raw = headers.get("Retry-After") or headers.get("retry-after")
    if raw is None:
        return None
    try:
        val = float(str(raw).strip())
    except ValueError:
        return None
    return val if val > 0 else None


def _get(
    sess: requests.Session,
    path: str,
    *,
    sleep_fn: Callable[[float], None] = time.sleep,
    max_attempts: int = MAX_ATTEMPTS,
    **params: Any,
) -> Any:
    """GET one Kaggle endpoint with bounded, Retry-After-aware backoff on 429/5xx."""
    url = f"{BASE}{path}"
    last: dict[str, Any] = {"__error__": "no attempt made", "__url__": path}
    for attempt in range(1, max(1, int(max_attempts)) + 1):
        resp = sess.get(url, params=params or None, timeout=TIMEOUT)
        if resp.status_code < 400:
            try:
                return resp.json()
            except ValueError:
                return {"__error__": "non-json", "__url__": path, "__body__": resp.text[:500]}
        last = {
            "__error__": f"HTTP {resp.status_code}",
            "__url__": path,
            "__body__": resp.text[:500],
        }
        if resp.status_code not in RETRYABLE_STATUS or attempt >= max_attempts:
            last["__attempts__"] = attempt
            return last
        delay = min(MAX_DELAY_S, BASE_DELAY_S * (2 ** (attempt - 1)))
        retry_after = _retry_after_seconds(resp)
        if retry_after is not None:
            delay = min(MAX_DELAY_S, max(delay, retry_after))
        print(f"  {path}: HTTP {resp.status_code}, retrying in {delay:.0f}s (attempt {attempt})")
        sleep_fn(delay)
    last["__attempts__"] = max_attempts
    return last





def has_error(payload: Any) -> bool:
    """True when a probe section carries an ``__error__`` payload."""
    if isinstance(payload, dict):
        if "__error__" in payload:
            return True
        errors = payload.get("errors")
        if isinstance(errors, list) and errors:
            return True
    return False


def probe_is_degraded(report: Mapping[str, Any]) -> bool:
    """True when any critical section of a probe report failed.

    ``disk`` is excluded on purpose: it never needs the network, so its presence
    says nothing about whether Kaggle answered.
    """
    for key in ("leaderboard", "my_submissions"):
        if has_error(report.get(key)):
            return True
    if report.get("code_entries") is not None and has_error(report.get("code_entries")):
        return True
    return False


#: Sections that are worth carrying forward from the previous report when a run
#: degrades.  ``meta`` and ``disk`` are always current and are excluded.
CARRIED_SECTIONS = ("leaderboard", "my_submissions", "code_entries", "code_frontier", "meta")


def merge_reports(previous: Mapping[str, Any] | None, current: Mapping[str, Any]) -> dict[str, Any]:
    """Keep the freshest *successful* section of a previous report.

    A degraded run (every endpoint 429, for instance) must never destroy good
    data.  For each carried section the current payload wins when it is not an
    error; otherwise the previous successful payload is kept and the section is
    recorded in ``carried_forward_from`` so no reader mistakes it for fresh
    evidence.  ``disk`` is always current.  The result is a new object.
    """
    merged = dict(current)
    previous = previous or {}
    carried: dict[str, Any] = {}
    for key in CARRIED_SECTIONS:
        if key not in previous:
            continue
        if has_error(merged.get(key)) and not has_error(previous.get(key)):
            merged[key] = previous[key]
            carried[key] = previous.get("probed_at_utc")
    merged["my_submissions"] = recount_today(merged.get("my_submissions"))
    merged["carried_forward_from"] = carried or None
    merged["degraded"] = probe_is_degraded(current)
    return merged


def probe_leaderboard(sess: requests.Session, top: int = 60) -> dict[str, Any]:
    data = _get(sess, f"/competitions/{COMPETITION_SLUG}/leaderboard/view")
    if "__error__" in data:
        return data
    submissions = (data.get("submissions") or [])[:top]
    rows = []
    for s in submissions:
        rows.append(
            {
                "rank": s.get("rank"),
                "team": s.get("teamName") or s.get("teamNameNullable") or s.get("displayName"),
                "score": s.get("score"),
                "submissionDate": s.get("submissionDate"),
                "isPublic": s.get("isPublic"),
            }
        )
    return {"count": len(rows), "top": rows}


def probe_my_submissions(sess: requests.Session) -> dict[str, Any]:
    data = _get(sess, f"/competitions/submissions/list/{COMPETITION_SLUG}")
    if isinstance(data, dict) and "__error__" in data:
        return data
    rows = []
    for s in data or []:
        rows.append(
            {
                "ref": s.get("ref"),
                "date": s.get("date"),
                "description": (s.get("description") or "")[:400],
                "status": s.get("status"),
                "publicScore": s.get("publicScore"),
                "privateScore": s.get("privateScore"),
                "fileName": s.get("fileName"),
                "errorDescription": s.get("errorDescription"),
            }
        )
    today = datetime.now(timezone.utc).date().isoformat()
    todays = [r for r in rows if str(r.get("date", "")).startswith(today)]
    today_count = len(todays)
    #: UTC dates of the counted rows. ``merge_reports`` re-derives the counters from
    #: these, so a carried-forward section can never claim a *yesterday* count for
    #: *today* (the bug that made the ledger say "5/5 used today" on 2026-12-09).
    today_refs = [r.get("ref") for r in todays]
    # The best public score already on the board is what any new upload has to beat;
    # recording it here keeps the submission guard honest without a second API call.
    scored = [
        (float(r["publicScore"]), r.get("ref"))
        for r in rows
        if r.get("status") == "complete" and r.get("publicScore") not in (None, "")
    ]
    best_score, best_ref = (max(scored, key=lambda t: t[0]) if scored else (None, None))
    return {
        "count": len(rows),
        "today_utc": today,
        "today_count": today_count,
        "today_refs": today_refs,
        "counted_at_utc": datetime.now(timezone.utc).isoformat(),
        "best_public_score": best_score,
        "best_public_ref": best_ref,
        "items": rows,
    }


def recount_today(section: Mapping[str, Any] | None, now_utc: datetime | None = None) -> dict[str, Any]:
    """Re-derive ``today_count`` / ``today_utc`` from a ``my_submissions`` payload.

    The counters are a *derived* view of ``items`` and of the current UTC date, so
    they must never be carried forward verbatim.  When the authoritative
    ``submissions/list`` endpoint is rate-limited the probe keeps the previously
    fetched ``items`` (which is the correct thing to do -- the history is
    append-only) but recomputes the two counters for *today*.  If the payload has
    no item list at all the counters are left untouched, because then the numbers
    are the only evidence available.
    """
    if not isinstance(section, dict) or has_error(section):
        return dict(section) if isinstance(section, dict) else {}
    items = section.get("items")
    if not isinstance(items, list) or not items:
        return dict(section)
    now = now_utc or datetime.now(timezone.utc)
    today = now.astimezone(timezone.utc).date().isoformat()
    todays = [r for r in items if str(r.get("date", "")).startswith(today)]
    out = dict(section)
    out["today_utc"] = today
    out["today_count"] = len(todays)
    out["today_refs"] = [r.get("ref") for r in todays]
    out["counted_at_utc"] = now.astimezone(timezone.utc).isoformat()
    return out


def probe_competition_meta(sess: requests.Session) -> dict[str, Any]:
    """Competition metadata (deadline, reward, team count) when the API exposes it.

    ``/competitions/list`` is the only competition-discovery endpoint that has
    answered with a list in this repository's probes; the per-slug endpoint has
    returned 403 for a participant token. Both are tried, and the function is
    explicit about which one produced the payload so a later reader can tell
    "the API has no such field" from "we never asked".
    """
    candidates = (
        (f"/competitions/list", {"search": COMPETITION_SLUG}),
        (f"/competitions/{COMPETITION_SLUG}", None),
    )
    for path, params in candidates:
        data = _get(sess, path, **(params or {}))
        if isinstance(data, dict) and "__error__" in data:
            continue
        rows = data if isinstance(data, list) else [data]
        for row in rows:
            if not isinstance(row, dict):
                continue
            slug = row.get("ref") or row.get("slug") or row.get("competitionName")
            if slug and COMPETITION_SLUG not in str(slug):
                continue
            keys = ("ref", "title", "deadline", "reward", "category", "teamCount",
                    "maxTeamSize", "evaluationMetric", "enableTeamModel", "userHasEntered")
            return {"source": path, **{key: row.get(key) for key in keys if key in row}}
    return {"source": None, "note": "no competition metadata endpoint answered"}


def probe_competition_kernels(
    sess: requests.Session,
    page_size: int = 100,
    max_pages: int = 5,
) -> dict[str, Any]:
    """Enumerate the competition's code entries (the "top-10 source code" list).

    Kaggle's public code listing for a competition is
    ``/kernels/list?competition=<slug>&sortBy=scoreDescending``. The response
    carries no leaderboard score for most entries, so this function records what
    the API actually returns (``score`` may be ``None``) instead of inventing a
    number from a notebook title.  Pagination stops on a short page, on an error
    payload, or at ``max_pages``.
    """
    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for page in range(1, max_pages + 1):
        data = _get(
            sess,
            "/kernels/list",
            competition=COMPETITION_SLUG,
            sortBy="scoreDescending",
            pageSize=page_size,
            page=page,
        )
        if isinstance(data, dict) and "__error__" in data:
            errors.append(data)
            break
        batch = data if isinstance(data, list) else []
        for item in batch:
            if not isinstance(item, dict):
                continue
            rows.append(
                {
                    "ref": item.get("ref"),
                    "title": item.get("title"),
                    "author": item.get("author"),
                    "score": item.get("score"),
                    "totalVotes": item.get("totalVotes"),
                    "lastRunTime": item.get("lastRunTime"),
                    "language": item.get("language"),
                }
            )
        if len(batch) < page_size:
            break
    return {
        "count": len(rows),
        "pages_probed": min(max_pages, page if rows or errors else 1),
        "errors": errors,
        "items": rows,
    }


def probe_code_frontier(sess: requests.Session, page_size: int = 40) -> dict[str, Any]:
    data = _get(
        sess,
        "/kernels/list",
        competition=COMPETITION_SLUG,
        sortBy="scoreDescending",
        pageSize=page_size,
    )
    if isinstance(data, dict) and "__error__" in data:
        return data
    rows = []
    for k in data or []:
        rows.append(
            {
                "ref": k.get("ref"),
                "title": k.get("title"),
                "score": k.get("score"),
                "totalVotes": k.get("totalVotes"),
                "lastRunTime": k.get("lastRunTime"),
                "author": k.get("author"),
            }
        )
    return {"count": len(rows), "items": rows}


def probe_disk(work_dir: str = ".") -> dict[str, Any]:
    """Free disk and the size of the directories the harvest needs.

    ``downloads/top10`` for ten 151 MB archives plus the 2.3 GB competition
    bundle is the binding constraint on a GitHub-hosted runner (about 14 GB
    free after the standard pruning).  Reporting it in the probe file makes a
    later "download failed" report interpretable without the Actions log.
    """
    import shutil

    root = Path(work_dir)
    out: dict[str, Any] = {"work_dir": str(root.resolve())}
    try:
        usage = shutil.disk_usage(root.resolve())
        out.update({"free_bytes": usage.free, "total_bytes": usage.total})
    except OSError as exc:  # pragma: no cover - environment specific
        out["error"] = str(exc)
    sizes: dict[str, int] = {}
    for name in ("downloads", "downloads/competition", "downloads/top10", "artifacts"):
        path = root / name
        total = 0
        if path.is_dir():
            for item in path.rglob("*"):
                try:
                    if item.is_file():
                        total += item.stat().st_size
                except OSError:  # pragma: no cover
                    continue
        sizes[name] = total
    out["dir_bytes"] = sizes
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", default="probe/kaggle_state.json")
    p.add_argument("--top", type=int, default=60)
    p.add_argument("--work-dir", default=".")
    p.add_argument("--max-attempts", type=int, default=MAX_ATTEMPTS)
    p.add_argument("--pacing", type=float, default=PACING_S)
    args = p.parse_args(argv)

    sess = _session()

    # Space the endpoints out: Kaggle rate-limits per caller, and an earlier run of
    # this probe lost two of three endpoints to back-to-back 429s.
    def _probe(probe: Callable[..., dict[str, Any]], **kw: Any) -> dict[str, Any]:
        time.sleep(max(0.0, args.pacing))
        return probe(sess, **kw)

    report = {
        "competition": COMPETITION_SLUG,
        "competition_id": COMPETITION_ID,
        "probed_at_utc": datetime.now(timezone.utc).isoformat(),
        "max_attempts": args.max_attempts,
        "meta": _probe(probe_competition_meta),
        "leaderboard": _probe(probe_leaderboard, top=args.top),
        "my_submissions": _probe(probe_my_submissions),
        "code_frontier": _probe(probe_code_frontier),
        "code_entries": _probe(probe_competition_kernels),
        "disk": probe_disk(args.work_dir),
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    previous: dict[str, Any] | None = None
    if out.is_file():
        try:
            loaded = json.loads(out.read_text(encoding="utf-8"))
            previous = loaded if isinstance(loaded, dict) else None
        except ValueError:
            previous = None
    report = merge_reports(previous, report)
    tmp = out.with_suffix(out.suffix + ".tmp")
    tmp.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, out)

    lb = report["leaderboard"]
    top_score = None
    if isinstance(lb, dict) and lb.get("top"):
        top_score = lb["top"][0].get("score")
    print(f"leaderboard top: {top_score}")
    print(f"my submissions: {report['my_submissions'].get('count')} "
          f"(today {report['my_submissions'].get('today_count')})")
    if report.get("degraded"):
        print(f"::warning::probe degraded (endpoint errors); carried forward: "
              f"{report.get('carried_forward_from')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
