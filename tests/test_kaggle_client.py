"""Unit tests for vqcc.kaggle_client (all Kaggle SDK and HTTP calls mocked)."""

from __future__ import annotations

import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
import requests

from vqcc import COMPETITION_SLUG
from vqcc.kaggle_client import (
    BudgetTracker,
    KaggleClient,
    _is_retryable_kaggle_error,
    _retry_kaggle_call,
    prepare_bundle_dir,
)


def _make_zip_bytes(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return buf.getvalue()


class FakeHTTPResponse:
    def __init__(self, content: bytes, status_code: int = 200, headers: dict[str, str] | None = None) -> None:
        self._content = content
        self.status_code = status_code
        self.headers = headers if headers is not None else {"Content-Length": str(len(content))}
        self.closed = False

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def iter_content(self, chunk_size: int = 1024):
        for i in range(0, len(self._content), chunk_size):
            yield self._content[i : i + chunk_size]

    def close(self) -> None:
        self.closed = True


class FakeHTTPSession:
    def __init__(self, url_map: dict[str, bytes]) -> None:
        self.url_map = url_map
        self.methods_called: list[tuple[str, str]] = []

    def get(self, url: str, stream: bool = True, timeout: int = 300) -> FakeHTTPResponse:
        self.methods_called.append(("GET", url))
        return FakeHTTPResponse(self.url_map[url])

    def head(self, *args, **kwargs):  # pragma: no cover - must never be called
        raise AssertionError("HTTP HEAD must never be called on signed GCS URLs")


class FakeKaggleApi:
    def __init__(self, kernels, metadata_by_ref, output_pages_by_ref, comp_files=None, dataset_files=None) -> None:
        self._kernels = kernels
        self._metadata_by_ref = metadata_by_ref
        self._output_pages_by_ref = output_pages_by_ref
        self._comp_files = comp_files or []
        self._dataset_files = dataset_files or {}
        self.kernels_list_kwargs: list[dict] = []
        self.downloaded_comp_files: list[str] = []
        self.downloaded_ds_files: list[tuple[str, str]] = []

    def competition_list_files(self, competition: str, page_token=None, page_size: int = 100):
        idx = 0 if page_token is None else int(page_token)
        page = self._comp_files[idx : idx + 1]
        next_tok = str(idx + 1) if idx + 1 < len(self._comp_files) else None
        return SimpleNamespace(files=page, next_page_token=next_tok)

    def competition_download_file(self, competition: str, file_name: str, path=None, quiet=True, unzip=False):
        self.downloaded_comp_files.append(file_name)
        dest = Path(path) / file_name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"comp-data-" + file_name.encode("utf-8"))

    def kernels_list(self, **kwargs):
        if "excludeNonAccessedDatasources" in kwargs:
            raise AssertionError("excludeNonAccessedDatasources causes HTTP 400 on /api/v1/kernels/list")
        self.kernels_list_kwargs.append(kwargs)
        return self._kernels

    def kernels_pull(self, ref: str, path: str, metadata: bool = False, quiet: bool = True):
        out = Path(path)
        out.mkdir(parents=True, exist_ok=True)
        meta = self._metadata_by_ref[ref]
        code_file = meta.get("code_file", f"{ref.split('/')[-1]}.ipynb")
        (out / code_file).write_text(
            json.dumps(
                {
                    "cells": [
                        {"cell_type": "markdown", "source": [f"# {meta['title']}\nGM Score: 33.62520"]},
                        {"cell_type": "code", "source": ["import numpy as np\nprint('ok')"]},
                    ]
                }
            ),
            encoding="utf-8",
        )
        if metadata:
            (out / "kernel-metadata.json").write_text(json.dumps(meta), encoding="utf-8")
        return str(out)

    def list_kernel_session_output_page(self, owner: str, slug: str, page_token=None, page_size: int = 50):
        ref = f"{owner}/{slug}"
        pages = self._output_pages_by_ref.get(ref, [SimpleNamespace(files=[], log="", next_page_token=None)])
        idx = 0 if page_token is None else int(page_token)
        return pages[idx]

    def dataset_list_files(self, dataset: str, page_token=None, page_size: int = 100):
        files = self._dataset_files.get(dataset, [])
        return SimpleNamespace(files=files, next_page_token=None)

    def dataset_download_file(self, dataset: str, file_name: str, path=None, quiet=True, unzip=False):
        self.downloaded_ds_files.append((dataset, file_name))
        dest = Path(path) / file_name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"ds-bytes")


def test_authenticate_requires_kaggle_api_token(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("KAGGLE_API_TOKEN", raising=False)
    client = KaggleClient(work_dir=tmp_path)
    with pytest.raises(RuntimeError, match="KAGGLE_API_TOKEN"):
        client.authenticate()


def test_fetch_top_kernels_filters_paginates_dedups_and_unpacks(tmp_path: Path) -> None:
    sub_zip = _make_zip_bytes(
        {
            "invsqrt.kmb": b"INVSQRT_KMB_BYTES",
            "dqi.kmb": b"DQI_KMB_BYTES",
            "dfthcsos/angle_k_0.kmb": b"ANGLE0",
            "dfthcsos/submission.npz": b"NPZ_PAYLOAD",
            "../../evil.txt": b"blocked",
        }
    )
    url_map = {
        "https://gcs.example/k1/submission.zip": sub_zip,
        "https://gcs.example/k1/receipt.json": b'{"gm_score": 33.62520}',
        "https://gcs.example/k3/invsqrt.kmb": b"INVSQRT_KMB_BYTES",  # identical SHA-256 to k1's? Different filename in k1 vs k3
    }
    session = FakeHTTPSession(url_map)

    kernels = [
        SimpleNamespace(ref="u1/k-valid-1", title="SOTA 33.62520", author="u1", last_run_time=datetime(2026, 12, 1, tzinfo=timezone.utc), total_votes=20),
        SimpleNamespace(ref="u0/k-unrelated", title="No Comp Source", author="u0", last_run_time=None, total_votes=99),
        SimpleNamespace(ref="u2/k-empty", title="Empty Output Kernel", author="u2", last_run_time=None, total_votes=5),
        SimpleNamespace(ref="u3/k-valid-2", title="Valid 33.62347", author="u3", last_run_time=None, total_votes=12),
    ]
    meta_by_ref = {
        "u1/k-valid-1": {
            "title": "SOTA 33.62520",
            "code_file": "k-valid-1.ipynb",
            "competition_sources": [COMPETITION_SLUG],
            "dataset_sources": ["ds_owner/small_ds", "ds_owner/huge_ds"],
            "kernel_sources": ["u3/k-valid-2", "aux_owner/aux-kernel"],
            "model_sources": [],
        },
        "u0/k-unrelated": {
            "title": "No Comp Source",
            "code_file": "k-unrelated.ipynb",
            "competition_sources": [],
            "dataset_sources": [],
            "kernel_sources": [],
            "model_sources": [],
        },
        "u2/k-empty": {
            "title": "Empty Output Kernel",
            "code_file": "k-empty.ipynb",
            "competition_sources": [COMPETITION_SLUG],
            "dataset_sources": [],
            "kernel_sources": [],
            "model_sources": [],
        },
        "u3/k-valid-2": {
            "title": "Valid 33.62347",
            "code_file": "k-valid-2.ipynb",
            "competition_sources": [COMPETITION_SLUG],
            "dataset_sources": [],
            "kernel_sources": [],
            "model_sources": [],
        },
        "aux_owner/aux-kernel": {
            "title": "Aux Kernel",
            "code_file": "aux-kernel.ipynb",
            "competition_sources": [COMPETITION_SLUG],
            "dataset_sources": [],
            "kernel_sources": [],
            "model_sources": [],
        },
    }
    output_pages = {
        "u1/k-valid-1": [
            SimpleNamespace(
                files=[SimpleNamespace(file_name="submission.zip", url="https://gcs.example/k1/submission.zip")],
                log="GM score: 33.62520\n",
                next_page_token="1",
            ),
            SimpleNamespace(
                files=[SimpleNamespace(file_name="receipt.json", url="https://gcs.example/k1/receipt.json")],
                log="",
                next_page_token="",
            ),
        ],
        "u2/k-empty": [SimpleNamespace(files=[], log="", next_page_token="")],
        "u3/k-valid-2": [
            SimpleNamespace(
                files=[SimpleNamespace(file_name="invsqrt.kmb", url="https://gcs.example/k3/invsqrt.kmb")],
                log="done",
                next_page_token="",
            )
        ],
        "aux_owner/aux-kernel": [SimpleNamespace(files=[], log="aux log", next_page_token="")],
    }
    comp_files = [
        SimpleNamespace(name="kickmix/kickmix.so", total_bytes=128),
        SimpleNamespace(name="verifiers/invsqrt/verify_submission_invsqrt.py", total_bytes=64),
    ]
    dataset_files = {
        "ds_owner/small_ds": [SimpleNamespace(name="cache.bin", total_bytes=1024)],
        "ds_owner/huge_ds": [SimpleNamespace(name="giant.bin", total_bytes=2 * 1024 * 1024 * 1024)],
    }

    api = FakeKaggleApi(kernels, meta_by_ref, output_pages, comp_files=comp_files, dataset_files=dataset_files)
    client = KaggleClient(work_dir=tmp_path, api=api, http_session=session, min_free_disk_bytes=1024)

    manifest = client.run_download(
        output_dir="downloads",
        manifest_path="analysis/top10_manifest.json",
        limit=3,
    )

    assert api.kernels_list_kwargs[0]["sort_by"] == "scoreDescending"
    assert len(api.downloaded_comp_files) == 2
    assert all(m == "GET" for m, _ in session.methods_called)

    # u0/k-unrelated filtered out; 3 remaining valid entries kept
    refs = [e["ref"] for e in manifest["entries"]]
    assert refs == ["u1/k-valid-1", "u2/k-empty", "u3/k-valid-2"]

    e1, e2, e3 = manifest["entries"]
    assert e1["rank"] == 1
    assert e1["output_status"] == "ok"
    assert e1["notebook_path"] == "downloads/top10/01_u1__k-valid-1/k-valid-1.ipynb"
    assert len(e1["output_files"]) == 2
    assert len(e1["extracted_candidates"]["invsqrt"]) == 1
    assert len(e1["extracted_candidates"]["dqi"]) == 1
    assert e1["extracted_candidates"]["dfthcsos"][0]["angle_count"] == 1
    assert not (tmp_path / "evil.txt").exists()

    assert e2["output_status"] == "empty_output"
    assert e2["log_path"] is None

    # Deduplication check: e3's invsqrt.kmb has same bytes as e1's unpacked? Wait: e3 downloaded via stream_download
    # Verify auxiliary sources: small_ds downloaded, huge_ds skipped by 1.5 GB cap, aux_owner/aux-kernel downloaded
    ds_status = {d["ref"]: d["status"] for d in manifest["auxiliary_sources"]["datasets"]}
    assert ds_status["ds_owner/small_ds"] == "ok"
    assert ds_status["ds_owner/huge_ds"] == "skipped_budget"
    ks_refs = [k["ref"] for k in manifest["auxiliary_sources"]["kernels"]]
    assert ks_refs == ["aux_owner/aux-kernel"]  # u3/k-valid-2 skipped because already in top entries

    # Bundle prep check (<450 MB, deduplicates and excludes redundant submission.zip)
    bundle_dir = tmp_path / "artifacts" / "top10_bundle"
    stats = prepare_bundle_dir(tmp_path, "analysis/top10_manifest.json", bundle_dir, max_bytes=10 * 1024 * 1024)
    assert stats["copied_files"] > 0
    assert (bundle_dir / "downloads" / "top10" / "01_u1__k-valid-1" / "k-valid-1.ipynb").is_file()
    assert not (bundle_dir / "downloads" / "top10" / "01_u1__k-valid-1" / "output" / "submission.zip").exists()


def test_budget_tracker_enforces_total_and_disk_guards(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    tracker = BudgetTracker(max_total_bytes=1000, min_free_disk_bytes=500, max_source_bytes=600)
    monkeypatch.setattr("shutil.disk_usage", lambda _p: SimpleNamespace(total=10000, used=9000, free=1000))
    ok, _ = tracker.check_available(tmp_path, 400)
    assert ok
    tracker.record(400)

    # Exceeds per-source cap
    ok_src, reason_src = tracker.check_available(tmp_path, 700)
    assert not ok_src
    assert "per-source" in reason_src

    # Drops below min_free_disk_bytes (1000 - 550 < 500)
    ok_disk, reason_disk = tracker.check_available(tmp_path, 550)
    assert not ok_disk
    assert "minimum guard" in reason_disk


def test_duplicate_submission_zip_skips_unpack_and_tracks_budget(tmp_path: Path) -> None:
    sub_zip = _make_zip_bytes(
        {
            "invsqrt.kmb": b"INVSQRT_KMB_BYTES",
            "dfthcsos/angle_k_0.kmb": b"ANGLE0",
            "dfthcsos/submission.npz": b"NPZ_PAYLOAD",
        }
    )
    url_map = {
        "https://gcs.example/k1/submission.zip": sub_zip,
        "https://gcs.example/k2/submission.zip": sub_zip,
        "https://gcs.example/k3/submission.zip": b"NOT_A_VALID_ZIP",
    }
    session = FakeHTTPSession(url_map)
    kernels = [
        SimpleNamespace(ref="u1/k1", title="K1", author="u1", last_run_time=None, total_votes=10),
        SimpleNamespace(ref="u2/k2", title="K2", author="u2", last_run_time=None, total_votes=9),
        SimpleNamespace(ref="u3/k3", title="K3", author="u3", last_run_time=None, total_votes=8),
    ]
    meta_by_ref = {
        "u1/k1": {"title": "K1", "code_file": "k1.ipynb", "competition_sources": [COMPETITION_SLUG]},
        "u2/k2": {"title": "K2", "code_file": "k2.ipynb", "competition_sources": [COMPETITION_SLUG]},
        "u3/k3": {"title": "K3", "code_file": "k3.ipynb", "competition_sources": [COMPETITION_SLUG]},
    }
    output_pages = {
        "u1/k1": [SimpleNamespace(files=[SimpleNamespace(file_name="submission.zip", url="https://gcs.example/k1/submission.zip")], log="", next_page_token="")],
        "u2/k2": [SimpleNamespace(files=[SimpleNamespace(file_name="submission.zip", url="https://gcs.example/k2/submission.zip")], log="", next_page_token="")],
        "u3/k3": [SimpleNamespace(files=[SimpleNamespace(file_name="submission.zip", url="https://gcs.example/k3/submission.zip")], log="", next_page_token="")],
    }

    api = FakeKaggleApi(kernels, meta_by_ref, output_pages)
    client = KaggleClient(work_dir=tmp_path, api=api, http_session=session, min_free_disk_bytes=1024)
    entries = client.fetch_top_kernels(output_dir="downloads", limit=3)

    assert entries[0]["output_files"][0]["unpack_status"] == "unpacked"
    # Second kernel has identical submission.zip SHA-256 -> deduplicated and unpack skipped
    assert entries[1]["output_files"][0]["deduplicated"] is True
    assert entries[1]["output_files"][0]["unpack_status"] == "skipped_duplicate"
    assert not (tmp_path / "downloads" / "top10" / "02_u2__k2" / "output" / "_unpacked").exists()

    # Third kernel has corrupt zip -> single output entry with unpack_status == "error"
    assert len(entries[2]["output_files"]) == 1
    assert entries[2]["output_files"][0]["unpack_status"] == "error"
    assert "unpack_error" in entries[2]["output_files"][0]
    # Budget tracked both compressed zip and extracted bytes for k1
    expected_unpacked = len(b"INVSQRT_KMB_BYTES") + len(b"ANGLE0") + len(b"NPZ_PAYLOAD")
    assert client.budget.downloaded_bytes >= len(sub_zip) + expected_unpacked


def test_http_429_retry_backoff_and_retry_after(tmp_path: Path) -> None:
    sleeps: list[float] = []
    attempts = 0

    def _flaky_call() -> str:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            resp = SimpleNamespace(status_code=429, headers={"Retry-After": "12"})
            raise requests.exceptions.HTTPError("429 Client Error: Too Many Requests", response=resp)
        if attempts == 2:
            raise requests.exceptions.Timeout("timed out")
        return "ok"

    assert _is_retryable_kaggle_error(requests.exceptions.ConnectionError("reset")) is True
    assert _is_retryable_kaggle_error(ValueError("bad input")) is False

    result = _retry_kaggle_call(_flaky_call, sleep_fn=sleeps.append, max_attempts=4, base_delay=5.0, max_delay=90.0)
    assert result == "ok"
    assert attempts == 3
    assert sleeps == [12.0, 10.0]

    # Verify KaggleClient wraps API calls and _stream_download with retry
    class _FlakyStreamSession(FakeHTTPSession):
        def __init__(self, url_map: dict[str, bytes]) -> None:
            super().__init__(url_map)
            self.calls = 0

        def get(self, url: str, stream: bool = True, timeout: int = 300) -> FakeHTTPResponse:
            self.methods_called.append(("GET", url))
            self.calls += 1
            if self.calls == 1:
                return FakeHTTPResponse(b"rate-limited", status_code=429, headers={"Retry-After": "3"})
            return FakeHTTPResponse(self.url_map[url])

    class _FlakyApi(FakeKaggleApi):
        def __init__(self, *args, **kwargs) -> None:
            super().__init__(*args, **kwargs)
            self.list_attempts = 0

        def competition_list_files(self, competition: str, page_token=None, page_size: int = 100):
            self.list_attempts += 1
            if self.list_attempts == 1:
                resp = SimpleNamespace(status_code=429, headers={})
                raise requests.exceptions.HTTPError("429 Client Error: Too Many Requests", response=resp)
            return super().competition_list_files(competition, page_token=page_token, page_size=page_size)

    kernels = [SimpleNamespace(ref="u1/k1", title="K1", author="u1", last_run_time=None, total_votes=5)]
    meta = {"u1/k1": {"title": "K1", "code_file": "k1.ipynb", "competition_sources": [COMPETITION_SLUG]}}
    pages = {
        "u1/k1": [SimpleNamespace(files=[SimpleNamespace(file_name="invsqrt.kmb", url="https://gcs.example/inv.kmb")], log="ok", next_page_token="")]
    }
    comp_files = [SimpleNamespace(name="kickmix/kickmix.so", total_bytes=16)]
    api = _FlakyApi(kernels, meta, pages, comp_files=comp_files)
    session = _FlakyStreamSession({"https://gcs.example/inv.kmb": b"INV_DATA"})
    client_sleeps: list[float] = []
    client = KaggleClient(
        work_dir=tmp_path,
        api=api,
        http_session=session,
        min_free_disk_bytes=1024,
        sleep_fn=client_sleeps.append,
    )

    manifest = client.run_download(
        output_dir="downloads",
        manifest_path="analysis/top10_manifest.json",
        limit=1,
        download_aux_sources=False,
    )
    assert len(manifest["competition_files"]) == 1
    assert len(manifest["entries"]) == 1
    assert len(client_sleeps) == 2


def test_download_competition_files_skips_existing_and_bundles_comp_dirs(tmp_path: Path) -> None:
    comp_dir = tmp_path / "downloads" / "competition"
    existing_so = comp_dir / "kickmix" / "kickmix.so"
    existing_so.parent.mkdir(parents=True, exist_ok=True)
    existing_so.write_bytes(b"cached-kickmix-so")

    empty_file = comp_dir / "verifiers" / "invsqrt" / "empty.py"
    empty_file.parent.mkdir(parents=True, exist_ok=True)
    empty_file.write_bytes(b"")

    comp_files = [
        SimpleNamespace(name="kickmix/kickmix.so", total_bytes=128),
        SimpleNamespace(name="verifiers/invsqrt/empty.py", total_bytes=32),
        SimpleNamespace(name="verifiers/dfthcsos/FeMoCo76o113e.fcidump", total_bytes=64),
    ]
    api = FakeKaggleApi([], {}, {}, comp_files=comp_files)
    client = KaggleClient(work_dir=tmp_path, api=api, min_free_disk_bytes=1024, sleep_fn=lambda _: None)

    downloaded = client.download_competition_files(output_dir="downloads")
    assert [d["name"] for d in downloaded] == [
        "kickmix/kickmix.so",
        "verifiers/invsqrt/empty.py",
        "verifiers/dfthcsos/FeMoCo76o113e.fcidump",
    ]
    assert downloaded[0]["size_bytes"] == len(b"cached-kickmix-so")
    assert existing_so.read_bytes() == b"cached-kickmix-so"
    # Existing non-empty file skipped; empty & missing files downloaded
    assert api.downloaded_comp_files == [
        "verifiers/invsqrt/empty.py",
        "verifiers/dfthcsos/FeMoCo76o113e.fcidump",
    ]

    # Bundle prep includes downloads/competition/kickmix and downloads/competition/verifiers
    manifest_path = tmp_path / "analysis" / "top10_manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps({"entries": []}), encoding="utf-8")
    bundle_dir = tmp_path / "artifacts" / "top10_bundle"
    stats = prepare_bundle_dir(tmp_path, manifest_path, bundle_dir, max_bytes=10 * 1024 * 1024)
    assert stats["copied_files"] == 3
    assert (bundle_dir / "downloads" / "competition" / "kickmix" / "kickmix.so").read_bytes() == b"cached-kickmix-so"
    assert (bundle_dir / "downloads" / "competition" / "verifiers" / "dfthcsos" / "FeMoCo76o113e.fcidump").is_file()

