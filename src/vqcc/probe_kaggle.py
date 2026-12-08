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
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

from vqcc import COMPETITION_ID, COMPETITION_SLUG

BASE = "https://www.kaggle.com/api/v1"
TIMEOUT = 60
_RETRYABLE = frozenset({429, 500, 502, 503, 504})


def _session() -> requests.Session:
    token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if not token:
        raise RuntimeError("KAGGLE_API_TOKEN is missing or empty")
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/json"})
    return s


def _get_once(sess: requests.Session, path: str, **params: Any) -> tuple[int, Any]:
    url = f"{BASE}{path}"
    resp = sess.get(url, params=params or None, timeout=TIMEOUT)
    if resp.status_code >= 400:
        return resp.status_code, {"__error__": f"HTTP {resp.status_code}", "__url__": path,
                                  "__body__": resp.text[:500]}
    try:
        return resp.status_code, resp.json()
    except ValueError:
        return resp.status_code, {"__error__": "non-json", "__url__": path,
                                  "__body__": resp.text[:500]}


def _get(sess: requests.Session, path: str, **params: Any) -> Any:
    """GET with bounded exponential backoff; this account is shared across sessions."""
    attempts = 8
    delay = 5.0
    last: Any = {"__error__": "unreachable", "__url__": path}
    for attempt in range(1, attempts + 1):
        try:
            status, payload = _get_once(sess, path, **params)
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as exc:
            last = {"__error__": f"network: {type(exc).__name__}", "__url__": path}
            if attempt >= attempts:
                return last
            time.sleep(delay + random.uniform(0.0, 2.0))
            delay = min(60.0, delay * 2.0)
            continue
        if status in _RETRYABLE and attempt < attempts:
            retry_after = None
            last = payload
            time.sleep(delay + random.uniform(0.0, 2.0))
            delay = min(60.0, delay * 2.0)
            continue
        return payload
    return last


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


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", default="probe/kaggle_state.json")
    p.add_argument("--top", type=int, default=60)
    args = p.parse_args(argv)

    sess = _session()
    report = {
        "competition": COMPETITION_SLUG,
        "competition_id": COMPETITION_ID,
        "probed_at_utc": datetime.now(timezone.utc).isoformat(),
        "leaderboard": probe_leaderboard(sess, args.top),
        "my_submissions": probe_my_submissions(sess),
        "code_frontier": probe_code_frontier(sess),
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
