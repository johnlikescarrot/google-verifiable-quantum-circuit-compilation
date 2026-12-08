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


def test_probe_competition_kernels_records_errors_without_raising():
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
