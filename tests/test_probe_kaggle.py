"""Unit tests for the read-only Kaggle probe (no network, no token required)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from vqcc import probe_kaggle


class _Resp:
    def __init__(self, payload, status_code: int = 200, text: str = ""):
        self._payload = payload
        self.status_code = status_code
        self.text = text or json.dumps(payload)

    def json(self):
        return self._payload


class _Session:
    """Minimal stand-in for requests.Session recording requested paths."""

    def __init__(self, responses):
        self.headers: dict[str, str] = {}
        self.responses = responses
        self.calls: list[tuple[str, dict | None]] = []

    def get(self, url, params=None, timeout=None):  # noqa: ARG002
        path = url.replace(probe_kaggle.BASE, "")
        self.calls.append((path, params))
        payload = self.responses.get(path)
        if isinstance(payload, _Resp):
            return payload
        return _Resp(payload if payload is not None else [])


def test_session_requires_token(monkeypatch):
    monkeypatch.delenv("KAGGLE_API_TOKEN", raising=False)
    with pytest.raises(RuntimeError):
        probe_kaggle._session()


def test_session_sets_bearer_header(monkeypatch):
    monkeypatch.setenv("KAGGLE_API_TOKEN", "KGAT_" + "0" * 32)
    sess = probe_kaggle._session()
    assert sess.headers["Authorization"].startswith("Bearer ")


def test_probe_leaderboard_truncates_and_shapes():
    payload = {
        "submissions": [
            {"teamName": f"t{i}", "score": f"{35.5 - i:.5f}", "submissionDate": "2026-12-07"}
            for i in range(5)
        ]
    }
    sess = _Session({"/competitions/google-verifiable-quantum-circuit-compilation/leaderboard/view": payload})
    out = probe_kaggle.probe_leaderboard(sess, top=3)
    assert out["count"] == 3
    assert out["top"][0]["team"] == "t0"
    assert out["top"][0]["score"] == "35.50000"
    assert set(out["top"][0]) == {"rank", "team", "score", "submissionDate", "isPublic"}


def test_probe_my_submissions_counts_today():
    today = datetime.now(timezone.utc).date().isoformat()
    payload = [
        {"ref": 2, "date": f"{today}T01:00:00Z", "status": "complete", "publicScore": "33.62520"},
        {"ref": 1, "date": "2026-01-01T01:00:00Z", "status": "complete", "publicScore": "1.00000"},
    ]
    sess = _Session({"/competitions/submissions/list/google-verifiable-quantum-circuit-compilation": payload})
    out = probe_kaggle.probe_my_submissions(sess)
    assert out["count"] == 2
    assert out["today_count"] == 1
    assert out["items"][0]["status"] == "complete"
    assert len(out["items"][1]["description"]) <= 400


def test_probe_code_frontier_sends_sort_params():
    sess = _Session({"/kernels/list": [{"ref": "a/b", "title": "t", "score": None}]})
    out = probe_kaggle.probe_code_frontier(sess, page_size=7)
    assert out["count"] == 1
    path, params = sess.calls[0]
    assert params["sortBy"] == "scoreDescending"
    assert params["pageSize"] == 7


def test_http_error_is_reported_not_raised():
    sess = _Session({"/kernels/list": _Resp({}, status_code=403, text="forbidden")})
    out = probe_kaggle.probe_code_frontier(sess)
    assert out["__error__"] == "HTTP 403"
    assert out["__body__"] == "forbidden"


def test_main_writes_report(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("KAGGLE_API_TOKEN", "KGAT_" + "0" * 32)
    sess = _Session(
        {
            "/competitions/google-verifiable-quantum-circuit-compilation/leaderboard/view": {
                "submissions": [{"teamName": "Entangled Team", "score": "35.49916"}]
            },
            "/competitions/submissions/list/google-verifiable-quantum-circuit-compilation": [],
            "/kernels/list": [],
        }
    )
    monkeypatch.setattr(probe_kaggle, "_session", lambda: sess)
    out_path = tmp_path / "probe" / "kaggle_state.json"
    assert probe_kaggle.main(["--out", str(out_path), "--top", "1"]) == 0
    report = json.loads(out_path.read_text(encoding="utf-8"))
    assert report["competition"] == "google-verifiable-quantum-circuit-compilation"
    assert report["leaderboard"]["top"][0]["score"] == "35.49916"
    assert "probed_at_utc" in report



def test_probe_competition_kernels_paginates_and_stops_on_short_page():
    """A short page ends pagination; a full page asks for the next one."""
    full = [{"ref": f"o/k{i}", "title": "t", "score": None} for i in range(3)]
    short = [{"ref": "o/last", "title": "t2", "score": 33.6}]

    class _Paged(_Session):
        def get(self, url, params=None, timeout=None):
            path = url.replace(probe_kaggle.BASE, "")
            self.calls.append((path, params))
            return _Resp(full if params.get("page") == 1 else short)

    sess = _Paged({})
    out = probe_kaggle.probe_competition_kernels(sess, page_size=3, max_pages=5)
    assert out["count"] == 4
    assert [p["page"] for _, p in sess.calls] == [1, 2]
    assert out["items"][-1]["ref"] == "o/last"
    assert out["errors"] == []


def test_probe_competition_kernels_stops_at_max_pages():
    page = [{"ref": "o/k", "title": "t"} for _ in range(2)]

    class _Always(_Session):
        def get(self, url, params=None, timeout=None):
            self.calls.append((url, params))
            return _Resp(page)

    sess = _Always({})
    out = probe_kaggle.probe_competition_kernels(sess, page_size=2, max_pages=3)
    assert len(sess.calls) == 3
    assert out["count"] == 6


def test_probe_competition_kernels_records_errors_without_raising(monkeypatch):
    monkeypatch.setattr(probe_kaggle, "MAX_ATTEMPTS", 1)
    monkeypatch.setattr(probe_kaggle, "BASE_DELAY_S", 0.0)
    sess = _Session({"/kernels/list": _Resp({}, status_code=429, text="slow down")})
    out = probe_kaggle.probe_competition_kernels(sess)
    assert out["count"] == 0
    assert out["errors"][0]["__error__"] == "HTTP 429"


def test_probe_competition_meta_falls_back_to_the_second_endpoint():
    sess = _Session(
        {
            "/competitions/list": _Resp({}, status_code=403, text="forbidden"),
            "/competitions/google-verifiable-quantum-circuit-compilation": {
                "ref": "google-verifiable-quantum-circuit-compilation",
                "title": "VQCC",
                "deadline": "2027-01-13T00:00:00Z",
            },
        }
    )
    meta = probe_kaggle.probe_competition_meta(sess)
    assert meta["title"] == "VQCC"
    assert meta["deadline"].startswith("2027-01-13")


def test_probe_competition_meta_reports_when_nothing_answers():
    sess = _Session({})
    meta = probe_kaggle.probe_competition_meta(sess)
    assert meta["source"] is None
    assert "no competition metadata endpoint answered" in meta["note"]


def test_probe_disk_reports_sizes_and_free_space(tmp_path: Path):
    (tmp_path / "downloads" / "top10").mkdir(parents=True)
    (tmp_path / "downloads" / "top10" / "blob").write_bytes(b"x" * 11)
    info = probe_kaggle.probe_disk(str(tmp_path))
    assert info["dir_bytes"]["downloads/top10"] == 11
    assert info["free_bytes"] > 0

def test_get_retries_429_then_succeeds(monkeypatch) -> None:
    """A 429 must be retried, not recorded as a terminal error.

    The 2026-12-08 probe lost both the submission list and the code frontier to
    back-to-back 429s, so the retry behaviour is part of the contract.
    """
    from vqcc import probe_kaggle as pk

    class _Resp:
        def __init__(self, code, payload=None, headers=None):
            self.status_code = code
            self._payload = payload or {}
            self.headers = headers or {}
            self.text = json.dumps(self._payload)[:500]

        def json(self):
            return self._payload

    class _Sess:
        def __init__(self):
            self.calls = 0

        def get(self, *a, **kw):
            self.calls += 1
            if self.calls < 3:
                return _Resp(429, {"message": "TooManyRequests"})
            return _Resp(200, {"ok": True})

    sess = _Sess()
    slept: list[float] = []
    out = pk._get(sess, "/kernels/list", sleep_fn=slept.append)
    assert out == {"ok": True}
    assert sess.calls == 3
    assert len(slept) == 2 and all(d > 0 for d in slept)


def test_get_honours_retry_after_and_gives_up_bounded(monkeypatch) -> None:
    from vqcc import probe_kaggle as pk

    class _Resp:
        def __init__(self, code, headers=None):
            self.status_code = code
            self.headers = headers or {}
            self.text = "rate limited"

        def json(self):
            return {}

    class _Sess:
        def __init__(self):
            self.calls = 0

        def get(self, *a, **kw):
            self.calls += 1
            return _Resp(429, {"Retry-After": "45"})

    sess = _Sess()
    slept: list[float] = []
    out = pk._get(sess, "/competitions/submissions/list/x", sleep_fn=slept.append, max_attempts=3)
    assert out["__error__"] == "HTTP 429"
    assert out["__attempts__"] == 3
    assert sess.calls == 3
    assert slept == [45.0, 45.0]  # Retry-After dominates the exponential backoff


def test_get_does_not_retry_client_errors() -> None:
    from vqcc import probe_kaggle as pk

    class _Resp:
        status_code = 403
        headers: dict = {}
        text = "forbidden"

        def json(self):
            return {}

    class _Sess:
        def __init__(self):
            self.calls = 0

        def get(self, *a, **kw):
            self.calls += 1
            return _Resp()

    sess = _Sess()
    slept: list[float] = []
    out = pk._get(sess, "/x", sleep_fn=slept.append, max_attempts=5)
    assert out["__error__"] == "HTTP 403"
    assert sess.calls == 1 and slept == []


def test_degraded_probe_carries_previous_sections_forward():
    """A rate-limited run must refresh nothing rather than erase evidence."""
    good = {
        "probed_at_utc": "2026-12-07T19:06:22Z",
        "leaderboard": {"count": 1, "top": [{"score": "35.60678", "team": "Entangled Team"}]},
        "my_submissions": {"count": 1, "items": [{"ref": 1, "publicScore": "33.62520"}]},
        "code_entries": {"count": 2, "items": [{"ref": "a/b"}], "errors": []},
    }
    degraded = {
        "probed_at_utc": "2026-12-08T03:56:48Z",
        "leaderboard": {"__error__": "HTTP 429"},
        "my_submissions": {"__error__": "HTTP 429"},
        "code_entries": {"count": 0, "items": [], "errors": [{"__error__": "HTTP 429"}]},
        "disk": {"free_bytes": 10},
    }
    assert probe_kaggle.probe_is_degraded(degraded) is True
    merged = probe_kaggle.merge_reports(good, degraded)
    assert merged["leaderboard"]["top"][0]["score"] == "35.60678"
    assert merged["my_submissions"]["count"] == 1
    assert merged["code_entries"]["count"] == 2
    assert merged["degraded"] is True
    assert merged["carried_forward_from"]["leaderboard"] == "2026-12-07T19:06:22Z"
    assert merged["section_probed_at_utc"]["leaderboard"] == "2026-12-07T19:06:22Z"
    assert merged["section_probed_at_utc"]["my_submissions"] == "2026-12-07T19:06:22Z"
    assert merged["disk"]["free_bytes"] == 10


def test_fresh_sections_win_over_carried_forward_ones():
    previous = {
        "leaderboard": {"count": 1, "top": [{"score": "35.0"}]},
        "my_submissions": {"count": 1, "items": []},
    }
    current = {
        "leaderboard": {"count": 2, "top": [{"score": "35.60678"}]},
        "my_submissions": {"count": 2, "items": []},
    }
    merged = probe_kaggle.merge_reports(previous, current)
    assert merged["leaderboard"]["top"][0]["score"] == "35.60678"
    assert merged["carried_forward_from"] is None
    assert merged["degraded"] is False


def test_main_keeps_the_committed_report_when_kaggle_is_rate_limited(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("KAGGLE_API_TOKEN", "KGAT_" + "0" * 32)
    out_path = tmp_path / "kaggle_state.json"
    out_path.write_text(json.dumps({
        "competition": "google-verifiable-quantum-circuit-compilation",
        "probed_at_utc": "2026-12-07T19:06:22Z",
        "leaderboard": {"count": 1, "top": [{"score": "35.60678", "team": "Entangled Team"}]},
        "my_submissions": {"count": 1, "today_count": 4, "items": [{"ref": 59500120}]},
    }), encoding="utf-8")

    class _Always429(_Session):
        def get(self, url, params=None, timeout=None):
            self.calls.append((url, params))
            return _Resp({}, status_code=429, text="slow down")

    monkeypatch.setattr(probe_kaggle, "_session", lambda: _Always429({}))
    monkeypatch.setattr(probe_kaggle, "base_delay_s", 0.0, raising=False)
    monkeypatch.setattr(probe_kaggle, "BASE_DELAY_S", 0.0, raising=False)
    monkeypatch.setattr(probe_kaggle, "PACING_S", 0.0, raising=False)
    assert probe_kaggle.main(["--out", str(out_path), "--top", "5",
                              "--max-attempts", "1", "--pacing", "0"]) == 0
    report = json.loads(out_path.read_text(encoding="utf-8"))
    assert report["leaderboard"]["top"][0]["score"] == "35.60678"
    assert report["my_submissions"]["count"] == 1
    assert report["degraded"] is True
    assert report["carried_forward_from"]["leaderboard"] == "2026-12-07T19:06:22Z"


def test_carried_forward_submissions_recompute_todays_quota():
    """A snapshot from yesterday must not report yesterday's slots as today's.

    This is the failure mode a degraded (all-429, all-401) probe produces: the
    previous ``my_submissions`` block is kept verbatim, including
    ``today_count: 5`` from the day it was fetched.  On the following UTC day all
    five slots are free, so the recomputed count has to be zero.
    """
    previous = {
        "probed_at_utc": "2026-12-08T11:42:00Z",
        "my_submissions": {
            "count": 2,
            "today_utc": "2026-12-08",
            "today_count": 2,
            "best_public_score": 33.6252,
            "items": [
                {"ref": 2, "date": "2026-12-08T04:27:30Z", "status": "complete", "publicScore": "33.62520"},
                {"ref": 1, "date": "2026-12-07T16:26:01Z", "status": "complete", "publicScore": "33.62520"},
            ],
        },
    }
    degraded = {"my_submissions": {"__error__": "HTTP 401"}}
    now = datetime(2026, 12, 9, 14, 18, tzinfo=timezone.utc)
    merged = probe_kaggle.merge_reports(previous, degraded, now_utc=now)
    section = merged["my_submissions"]
    assert section["count"] == 2
    assert section["today_utc"] == "2026-12-09"
    assert section["today_count"] == 0
    assert section["today_recomputed"] is True
    assert section["history_as_of_utc"] == "2026-12-08T11:42:00Z"
    # the history itself is never rewritten
    assert [row["ref"] for row in section["items"]] == [2, 1]


def test_carried_forward_submissions_count_items_from_the_current_day():
    previous = {
        "probed_at_utc": "2026-12-09T00:10:00Z",
        "my_submissions": {
            "count": 3,
            "today_utc": "2026-12-08",
            "today_count": 3,
            "items": [
                {"ref": 3, "date": "2026-12-09T00:05:00Z", "status": "complete"},
                {"ref": 2, "date": "2026-12-08T23:55:00Z", "status": "complete"},
                {"ref": 1, "date": "2026-12-08T04:27:30Z", "status": "complete"},
            ],
        },
    }
    now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
    merged = probe_kaggle.merge_reports(
        previous, {"my_submissions": {"__error__": "HTTP 401"}}, now_utc=now
    )
    assert merged["my_submissions"]["today_count"] == 1


def test_fresh_submissions_section_is_not_marked_recomputed():
    previous = {"my_submissions": {"count": 1, "today_count": 5, "items": []}}
    current = {"my_submissions": {"count": 2, "today_count": 1, "items": [{"ref": 9}]}}
    merged = probe_kaggle.merge_reports(previous, current)
    assert merged["my_submissions"]["count"] == 2
    assert "today_recomputed" not in merged["my_submissions"]
    assert merged["carried_forward_from"] is None


def test_probe_my_submissions_reports_snapshot_without_recompute_marker():
    today = datetime.now(timezone.utc).date().isoformat()
    payload = [
        {"ref": 2, "date": f"{today}T01:00:00Z", "status": "complete", "publicScore": "33.62520"},
    ]
    sess = _Session({"/competitions/submissions/list/google-verifiable-quantum-circuit-compilation": payload})
    out = probe_kaggle.probe_my_submissions(sess)
    assert out["today_count"] == 1
    assert out["today_utc"] == today
    assert "snapshot_utc" in out
    assert "today_recomputed" not in out
