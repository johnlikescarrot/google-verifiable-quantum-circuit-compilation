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
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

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


def _get(sess: requests.Session, path: str, **params: Any) -> Any:
    url = f"{BASE}{path}"
    resp = sess.get(url, params=params or None, timeout=TIMEOUT)
    if resp.status_code >= 400:
        return {"__error__": f"HTTP {resp.status_code}", "__url__": path,
                "__body__": resp.text[:500]}
    try:
        return resp.json()
    except ValueError:
        return {"__error__": "non-json", "__url__": path, "__body__": resp.text[:500]}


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
    return {"count": len(rows), "today_utc": today, "today_count": len(todays), "items": rows}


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
    args = p.parse_args(argv)

    sess = _session()
    report = {
        "competition": COMPETITION_SLUG,
        "competition_id": COMPETITION_ID,
        "probed_at_utc": datetime.now(timezone.utc).isoformat(),
        "meta": probe_competition_meta(sess),
        "leaderboard": probe_leaderboard(sess, args.top),
        "my_submissions": probe_my_submissions(sess),
        "code_frontier": probe_code_frontier(sess),
        "code_entries": probe_competition_kernels(sess),
        "disk": probe_disk(args.work_dir),
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    lb = report["leaderboard"]
    top_score = None
    if isinstance(lb, dict) and lb.get("top"):
        top_score = lb["top"][0].get("score")
    print(f"leaderboard top: {top_score}")
    print(f"my submissions: {report['my_submissions'].get('count')} "
          f"(today {report['my_submissions'].get('today_count')})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
