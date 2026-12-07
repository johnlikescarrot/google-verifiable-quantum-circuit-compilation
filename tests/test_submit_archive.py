"""Offline tests for the explicit verified-archive submitter."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vqcc.submit_archive import main, sha256_file, submit


class _FakeApi:
    def __init__(self, statuses):
        self.statuses = list(statuses)
        self.submitted: list[tuple[str, str, str]] = []
        self.message = ""

    def competition_submit(self, path, message, competition):
        self.submitted.append((path, message, competition))
        self.message = message

    def competition_submissions(self, competition):  # noqa: ARG002
        status = self.statuses.pop(0) if self.statuses else "complete"
        return [
            {
                "ref": 4242,
                "description": self.message,
                "status": status,
                "publicScore": "33.62520",
                "privateScore": None,
                "errorDescription": None,
            }
        ]


@pytest.fixture()
def zip_file(tmp_path: Path) -> Path:
    p = tmp_path / "submission.zip"
    p.write_bytes(b"PK\x03\x04fake-archive")
    return p


def test_submit_records_score_and_sha(zip_file: Path):
    api = _FakeApi(["pending", "complete"])
    sleeps: list[float] = []
    record = submit(
        zip_file,
        "verified frontier portfolio",
        api=api,
        sleep_fn=sleeps.append,
        clock=lambda: 0.0,
        poll_timeout_s=3600.0,
    )
    assert api.submitted and api.submitted[0][2] == "google-verifiable-quantum-circuit-compilation"
    assert record["zip_sha256"] == sha256_file(zip_file)
    assert record["zip_bytes"] == zip_file.stat().st_size
    assert record["status"] == "complete"
    assert record["public_score"] == "33.62520"
    assert record["ref"] == 4242
    assert sleeps == [120.0]  # one poll while pending
    assert "sha256=" in record["message"]


def test_submit_reports_error_status(zip_file: Path):
    api = _FakeApi(["error"])
    record = submit(zip_file, "x", api=api, sleep_fn=lambda _s: None, clock=lambda: 0.0)
    assert record["status"] == "error"


def test_submit_requires_existing_zip(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        submit(tmp_path / "missing.zip", "x", api=_FakeApi(["complete"]))


def test_cli_writes_record(zip_file: Path, tmp_path: Path, monkeypatch, capsys):
    api = _FakeApi(["complete"])
    monkeypatch.setattr("vqcc.submit_archive.submit", lambda *a, **k: {
        "status": "complete", "public_score": "33.62520", "ref": 1,
        "zip_sha256": sha256_file(zip_file),
    })
    out = tmp_path / "record.json"
    assert main(["--zip", str(zip_file), "--out", str(out)]) == 0
    assert json.loads(out.read_text())["status"] == "complete"
    assert "33.62520" in capsys.readouterr().out


class _FlakyApi(_FakeApi):
    def __init__(self, statuses, failures: int):
        super().__init__(statuses)
        self.failures = failures

    def competition_submissions(self, competition):  # noqa: ARG002
        if self.failures > 0:
            self.failures -= 1
            raise RuntimeError("HTTP 429 Too Many Requests")
        return super().competition_submissions(competition)


def test_submit_tolerates_transient_poll_errors(zip_file: Path):
    api = _FlakyApi(["pending", "complete"], failures=2)
    record = submit(zip_file, "x", api=api, sleep_fn=lambda _s: None, clock=lambda: 0.0)
    assert record["status"] == "complete"
    assert record["public_score"] == "33.62520"


def test_submit_gives_up_after_repeated_poll_errors(zip_file: Path):
    api = _FlakyApi(["complete"], failures=99)
    record = submit(
        zip_file, "x", api=api, sleep_fn=lambda _s: None, clock=lambda: 0.0, poll_after=True
    )
    assert record["status"] == "unknown"
    assert api.submitted  # the submission itself still happened


def test_poll_stops_at_deadline(zip_file: Path):
    api = _FakeApi(["pending"] * 100)
    ticks = iter(range(0, 10_000, 100))
    record = submit(
        zip_file, "x", api=api, sleep_fn=lambda _s: None,
        clock=lambda: float(next(ticks)), poll_timeout_s=500.0,
    )
    assert record["status"] == "pending"
