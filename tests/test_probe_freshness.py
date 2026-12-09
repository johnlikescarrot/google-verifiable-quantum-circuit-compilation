"""Guard the probe's own freshness: a carried-forward quota snapshot must be stale.

Observed on 2026-12-09: `probe/my_submissions.today_utc` still read `2026-12-08`
with `today_count = 5` on a brand-new UTC day, because every endpoint was 429ing
and the whole section was carried forward.  Read literally, the archive guard
would have seen "5/5 used today" and refused to submit for the rest of the day.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from vqcc import probe_kaggle as pk


def _report(items: list[dict], *, probed_at: datetime) -> dict:
    return {
        "probed_at_utc": probed_at.isoformat(),
        "leaderboard": {"count": 1, "top": [{"team": "x", "score": "35.60678"}]},
        "my_submissions": {
            "count": len(items),
            "today_utc": "2026-12-08",
            "today_count": 5,
            "items": items,
        },
    }


def test_my_submissions_records_a_snapshot_timestamp() -> None:
    source = open(pk.__file__, encoding="utf-8").read()
    assert '"snapshot_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ")' in source


def test_quota_snapshot_and_section_share_one_clock() -> None:
    """``today_utc`` must come from the same ``now`` that writes ``snapshot_utc``."""
    source = open(pk.__file__, encoding="utf-8").read()
    start = source.index("def probe_my_submissions(")
    end = source.index("def merge_reports(") if "def merge_reports(" in source[start:] else source.index("def main(")
    body = source[start:end]
    assert body.index("now = datetime.now(timezone.utc)") < body.index("today = now.date().isoformat()")
    assert body.index("today = now.date()") < body.index("snapshot_utc")


def test_stale_carried_snapshot_is_detectable() -> None:
    from vqcc.evidence import snapshot_is_stale  # noqa: PLC0415

    now = datetime(2026, 12, 9, 14, 0, tzinfo=timezone.utc)
    carried = _report([], probed_at=now - timedelta(hours=26))
    assert snapshot_is_stale(carried, now=now) is True
    assert snapshot_is_stale(_report([], probed_at=now), now=now) is False
    assert snapshot_is_stale({}, now=now) is True


def test_freshness_helper_reads_the_latest_stamp() -> None:
    from vqcc.evidence import latest_snapshot_age_seconds  # noqa: PLC0415

    now = datetime(2026, 12, 9, 14, 0, tzinfo=timezone.utc)
    fresh = {"snapshot_utc": (now - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    stale = {"snapshot_utc": (now - timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    assert latest_snapshot_age_seconds(fresh, now=now) == 300
    assert latest_snapshot_age_seconds(stale, now=now) == 30 * 3600
    assert latest_snapshot_age_seconds({}, now=now) is None
