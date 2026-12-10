"""Unit tests for vqcc.kaggle_client (all Kaggle SDK and HTTP calls mocked)."""

from __future__ import annotations

import inspect
import io
import json
import sys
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
    main as kaggle_main,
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


class _SdkAuthExit:
    """Stand-in for the kaggle SDK failure path (print_auth_help + exit(1))."""

    CONFIG_NAME_TOKEN = "token"
    CONFIG_NAME_USER = "username"
    CONFIG_NAME_AUTH_METHOD = "auth_method"

    def __init__(self, *args, **kwargs) -> None:
        self.config_values: dict[str, str] = {}
        self._authenticated = False

    def authenticate(self) -> None:
        raise SystemExit(1)

    def _load_config(self) -> None:
        self.config_values = {}


def test_authenticate_falls_back_to_direct_token_when_sdk_exits(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """SDK introspection exit(1) must not kill the run: the bearer token is
    configured directly and every data-plane call keeps working."""

    class _FakeKaggleApi(_SdkAuthExit):
        pass

    monkeypatch.setenv("KAGGLE_API_TOKEN", "KGAT_test_token_value")
    monkeypatch.setitem(sys.modules, "kaggle", SimpleNamespace())
    monkeypatch.setitem(sys.modules, "kaggle.api", SimpleNamespace())
    monkeypatch.setitem(
        sys.modules,
        "kaggle.api.kaggle_api_extended",
        SimpleNamespace(KaggleApi=_FakeKaggleApi),
    )
    monkeypatch.setattr(
        "vqcc.kaggle_auth.ensure_kaggle_credentials", lambda **kwargs: None
    )

    class _MeSession:
        def __init__(self) -> None:
            self.headers: dict[str, str] = {}
            self.calls: list[str] = []

        def get(self, url: str, **kwargs):  # noqa: ANN001, ANN003
            self.calls.append(url)
            if url.endswith("/me"):
                return SimpleNamespace(status_code=200, json=lambda: {"userName": "tester"})
            return SimpleNamespace(status_code=404, json=lambda: {})

    from vqcc.kaggle_client import build_authenticated_kaggle_api

    session = _MeSession()
    api = build_authenticated_kaggle_api(session=session)
    assert isinstance(api, _FakeKaggleApi)
    assert api.config_values["token"] == "KGAT_test_token_value"
    assert api.config_values["username"] == "tester"
    assert api.config_values["auth_method"] == "access_token"
    assert api._authenticated is True


def test_rest_download_competition_file_writes_nested_target(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("KAGGLE_API_TOKEN", "KGAT_test_token_value")
    payload = b"SO_BYTES"
    url = f"https://www.kaggle.com/api/v1/competitions/data/download/{COMPETITION_SLUG}/kickmix/kickmix.so"
    session = FakeHTTPSession(url_map={url: payload})
    session.headers = {}
    client = KaggleClient(work_dir=tmp_path, http_session=session, min_free_disk_bytes=0)
    comp_dir = tmp_path / "downloads" / "competition"
    info = client._rest_download_competition_file("kickmix/kickmix.so", comp_dir)
    assert (comp_dir / "kickmix" / "kickmix.so").read_bytes() == payload
    assert info["name"] == "kickmix/kickmix.so"
    assert session.methods_called[-1][1] == url


def test_rest_download_competition_file_extracts_zip_payload(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("KAGGLE_API_TOKEN", "KGAT_test_token_value")
    payload = _make_zip_bytes({"verifiers/dfthcsos/verify.py": b"VERIFY"})
    url = f"https://www.kaggle.com/api/v1/competitions/data/download/{COMPETITION_SLUG}/verifiers.zip"
    session = FakeHTTPSession(url_map={url: payload})
    session.headers = {}
    client = KaggleClient(work_dir=tmp_path, http_session=session, min_free_disk_bytes=0)
    comp_dir = tmp_path / "downloads" / "competition"
    client._rest_download_competition_file("verifiers.zip", comp_dir)
    assert (comp_dir / "verifiers" / "dfthcsos" / "verify.py").read_bytes() == b"VERIFY"


def test_recently_updated_slots_prepend_newest_kernels_and_never_duplicate(tmp_path: Path) -> None:
    """A re-run can publish a better artefact than the score ranking shows.

    The score ranking is stable for days while notebooks are re-executed, so the
    harvest must be able to reserve slots for ``sortBy=dateRun``.  The fresh list
    is prepended (so it is downloaded first) and kernels already present in the
    score list are skipped instead of being pulled twice.
    """

    class _FreshnessAwareApi(FakeKaggleApi):
        def kernels_list(self, **kwargs):
            if "excludeNonAccessedDatasources" in kwargs:
                raise AssertionError("excludeNonAccessedDatasources causes HTTP 400")
            self.kernels_list_kwargs.append(kwargs)
            if kwargs.get("sort_by") == "dateRun":
                return self._fresh  # noqa: SLF001 - test double
            return self._kernels

    def _meta(title: str) -> dict:
        return {
            "title": title,
            "code_file": "k.ipynb",
            "competition_sources": [COMPETITION_SLUG],
            "dataset_sources": [],
            "kernel_sources": [],
            "model_sources": [],
        }

    scored = SimpleNamespace(ref="u1/old-sota", title="Old", author="u1", last_run_time=None, total_votes=99)
    rerun = SimpleNamespace(ref="u9/new-rerun", title="New", author="u9", last_run_time=None, total_votes=1)
    duplicate = SimpleNamespace(ref="u1/old-sota", title="Old again", author="u1", last_run_time=None, total_votes=99)

    api = _FreshnessAwareApi(
        kernels=[scored],
        metadata_by_ref={"u1/old-sota": _meta("Old"), "u9/new-rerun": _meta("New")},
        output_pages_by_ref={},
    )
    api._fresh = [duplicate, rerun]  # noqa: SLF001 - test double

    client = KaggleClient(work_dir=tmp_path, api=api, http_session=FakeHTTPSession({}), min_free_disk_bytes=0)
    entries = client.fetch_top_kernels(output_dir="downloads", limit=2, recently_updated=1, inter_kernel_delay_s=0.0)

    assert [e["ref"] for e in entries] == ["u9/new-rerun", "u1/old-sota"]
    assert [c["sort_by"] for c in api.kernels_list_kwargs] == ["scoreDescending", "dateRun"]


def test_recently_updated_zero_keeps_the_pure_score_ranking(tmp_path: Path) -> None:
    kernels = [SimpleNamespace(ref="u1/a", title="A", author="u1", last_run_time=None, total_votes=1)]
    api = FakeKaggleApi(kernels, {}, {})
    client = KaggleClient(work_dir=tmp_path, api=api, http_session=FakeHTTPSession({}), min_free_disk_bytes=0)
    client.fetch_top_kernels(output_dir="downloads", limit=1, recently_updated=0, inter_kernel_delay_s=0.0)
    assert [c["sort_by"] for c in api.kernels_list_kwargs] == ["scoreDescending"]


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

    # Bundle prep preserves the compressed archive instead of its redundant
    # unpacked members, and audits that every top-10 file is represented.
    bundle_dir = tmp_path / "artifacts" / "top10_bundle"
    stats = prepare_bundle_dir(tmp_path, "analysis/top10_manifest.json", bundle_dir, max_bytes=10 * 1024 * 1024)
    assert stats["copied_files"] > 0
    assert stats["coverage_complete"] is True
    assert stats["covered_top10_file_count"] == stats["top10_file_count"]
    assert (bundle_dir / "downloads" / "top10" / "01_u1__k-valid-1" / "k-valid-1.ipynb").is_file()
    assert (bundle_dir / "downloads" / "top10" / "01_u1__k-valid-1" / "output" / "submission.zip").is_file()
    assert not (bundle_dir / "downloads" / "top10" / "01_u1__k-valid-1" / "output" / "_unpacked" / "submission" / "dqi.kmb").exists()
    assert (bundle_dir / "_bundle_report.json").is_file()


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

    # The evidence bundle keeps one copy of the duplicate archive and accounts
    # for both entries without dropping the corrupt third archive's bytes.
    manifest_path = tmp_path / "analysis" / "top10_manifest.json"
    manifest_path.parent.mkdir(parents=True)
    manifest_path.write_text(json.dumps({"entries": entries}), encoding="utf-8")
    bundle = tmp_path / "artifacts" / "top10_bundle"
    stats = prepare_bundle_dir(tmp_path, manifest_path, bundle, max_bytes=10 * 1024 * 1024)
    assert stats["coverage_complete"] is True
    assert len(stats["preserved_archives"]) == 2  # one valid duplicate + one corrupt
    assert stats["covered_top10_file_count"] == stats["top10_file_count"]


def test_bundle_never_hides_unpacked_files_when_archive_does_not_fit(tmp_path: Path) -> None:
    manifest = tmp_path / "analysis" / "top10_manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({"entries": []}), encoding="utf-8")
    output = tmp_path / "downloads" / "top10" / "01_owner__kernel" / "output"
    archive = output / "submission.zip"
    archive.parent.mkdir(parents=True)
    archive.write_bytes(_make_zip_bytes({"dqi.kmb": b"DQI" * 100}))
    unpacked = output / "_unpacked" / "submission" / "dqi.kmb"
    unpacked.parent.mkdir(parents=True)
    unpacked.write_bytes(b"DQI" * 100)

    bundle = tmp_path / "artifacts" / "top10_bundle"
    stats = prepare_bundle_dir(tmp_path, manifest, bundle, max_bytes=1)
    assert stats["coverage_complete"] is False
    assert stats["preserved_archives"] == []
    assert any(name.endswith("dqi.kmb") for name in stats["uncovered_top10_files"])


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


def test_prepare_bundle_includes_referenced_dataset_and_kernel_sources(tmp_path: Path) -> None:
    manifest = tmp_path / "analysis" / "top10_manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({"entries": []}), encoding="utf-8")

    dataset_input = tmp_path / "downloads" / "datasets" / "owner__dataset" / "input.csv"
    dataset_input.parent.mkdir(parents=True)
    dataset_input.write_text("x,y\n1,2\n", encoding="utf-8")
    kernel_source = tmp_path / "downloads" / "kernels" / "owner__source" / "analysis.py"
    kernel_source.parent.mkdir(parents=True)
    kernel_source.write_text("print('source')\n", encoding="utf-8")

    bundle = tmp_path / "artifacts" / "top10_bundle"
    stats = prepare_bundle_dir(tmp_path, manifest, bundle, max_bytes=1024)

    assert stats["copied_files"] == 2
    assert (bundle / "downloads" / "datasets" / "owner__dataset" / "input.csv").read_text() == "x,y\n1,2\n"
    assert (bundle / "downloads" / "kernels" / "owner__source" / "analysis.py").is_file()


def test_retry_kaggle_call_defaults_and_explicit_kwargs() -> None:
    sig = inspect.signature(_retry_kaggle_call)
    assert sig.parameters["max_attempts"].default == 8
    assert sig.parameters["base_delay"].default == 5.0
    assert sig.parameters["max_delay"].default == 60.0

    sleeps_default: list[float] = []
    attempts_default = 0

    def _always_429() -> None:
        nonlocal attempts_default
        attempts_default += 1
        resp = SimpleNamespace(status_code=429, headers={})
        raise requests.exceptions.HTTPError("429 Too Many Requests", response=resp)

    with pytest.raises(requests.exceptions.HTTPError):
        _retry_kaggle_call(_always_429, sleep_fn=sleeps_default.append)

    assert attempts_default == 8
    assert sleeps_default == [5.0, 10.0, 20.0, 40.0, 60.0, 60.0, 60.0]

    sleeps_custom: list[float] = []
    attempts_custom = 0

    def _always_429_custom() -> None:
        nonlocal attempts_custom
        attempts_custom += 1
        resp = SimpleNamespace(status_code=429, headers={})
        raise requests.exceptions.HTTPError("429 Too Many Requests", response=resp)

    with pytest.raises(requests.exceptions.HTTPError):
        _retry_kaggle_call(
            _always_429_custom,
            sleep_fn=sleeps_custom.append,
            max_attempts=2,
            base_delay=1.5,
            max_delay=10.0,
        )

    assert attempts_custom == 2
    assert sleeps_custom == [1.5]


def test_download_auxiliary_sources_caps_and_inner_loop_time_budget(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entries = [
        {
            "ref": "top/k1",
            "data_sources": {
                "datasets": ["o/d1", "o/d2", "o/d3", "o/d4"],
                "kernels": ["o/k1", "o/k2", "o/k3", "o/k4"],
            },
        }
    ]
    dataset_files = {
        f"o/d{i}": [SimpleNamespace(name=f"f{i}.bin", total_bytes=16)]
        for i in range(1, 5)
    }
    meta_by_ref = {
        f"o/k{i}": {"title": f"K{i}", "code_file": f"k{i}.ipynb", "competition_sources": [COMPETITION_SLUG]}
        for i in range(1, 5)
    }
    output_pages = {
        f"o/k{i}": [SimpleNamespace(files=[SimpleNamespace(file_name="a.txt", url=f"https://gcs.example/k{i}/a.txt")], log="", next_page_token="")]
        for i in range(1, 5)
    }
    url_map = {f"https://gcs.example/k{i}/a.txt": b"data" for i in range(1, 5)}

    api = FakeKaggleApi([], meta_by_ref, output_pages, dataset_files=dataset_files)
    client = KaggleClient(
        work_dir=tmp_path,
        api=api,
        http_session=FakeHTTPSession(url_map),
        min_free_disk_bytes=1024,
        sleep_fn=lambda _: None,
    )
    res_limits = client.download_auxiliary_sources(
        entries,
        output_dir="downloads",
        max_aux_seconds=180.0,
        max_aux_kernels=2,
        max_aux_datasets=2,
        aux_spacing_s=0.0,
    )
    assert [d["status"] for d in res_limits["datasets"]] == ["ok", "ok", "skipped_limit", "skipped_limit"]
    assert [k["status"] for k in res_limits["kernels"]] == ["ok", "ok", "skipped_limit", "skipped_limit"]

    # Inner dataset `files_list` loop time-budget check
    now_ds = [100.0]
    monkeypatch.setattr("vqcc.kaggle_client.time.monotonic", lambda: now_ds[0])

    class _SlowDsApi(FakeKaggleApi):
        def dataset_download_file(self, dataset: str, file_name: str, path=None, quiet=True, unzip=False):
            super().dataset_download_file(dataset, file_name, path=path, quiet=quiet, unzip=unzip)
            if dataset == "o/ds_multi" and file_name == "f1.bin":
                now_ds[0] = 200.0  # Exceeds max_aux_seconds=10.0 inside files_list loop

    ds_entries = [{"ref": "top/k1", "data_sources": {"datasets": ["o/ds_multi", "o/ds_after"], "kernels": ["o/k_after"]}}]
    ds_files = {
        "o/ds_multi": [
            SimpleNamespace(name="f1.bin", total_bytes=8),
            SimpleNamespace(name="f2.bin", total_bytes=8),
            SimpleNamespace(name="f3.bin", total_bytes=8),
        ],
        "o/ds_after": [SimpleNamespace(name="g1.bin", total_bytes=8)],
    }
    api_ds = _SlowDsApi([], {"o/k_after": meta_by_ref["o/k1"]}, {"o/k_after": output_pages["o/k1"]}, dataset_files=ds_files)
    client_ds = KaggleClient(
        work_dir=tmp_path / "ds_case",
        api=api_ds,
        http_session=FakeHTTPSession(url_map),
        min_free_disk_bytes=1024,
        sleep_fn=lambda _: None,
    )
    res_ds_timeout = client_ds.download_auxiliary_sources(
        ds_entries,
        output_dir="downloads",
        max_aux_seconds=10.0,
        max_aux_kernels=5,
        max_aux_datasets=5,
        aux_spacing_s=0.0,
    )
    assert res_ds_timeout["datasets"][0]["status"] == "skipped_time_budget"
    assert len(res_ds_timeout["datasets"][0]["files"]) == 1
    assert res_ds_timeout["datasets"][1]["status"] == "skipped_time_budget"
    assert res_ds_timeout["kernels"][0]["status"] == "skipped_time_budget"
    assert api_ds.downloaded_ds_files == [("o/ds_multi", "f1.bin")]

    # Inner kernel `out_files` loop time-budget check
    now_ks = [500.0]
    monkeypatch.setattr("vqcc.kaggle_client.time.monotonic", lambda: now_ks[0])

    class _SlowKernelSession(FakeHTTPSession):
        def get(self, url: str, stream: bool = True, timeout: int = 300) -> FakeHTTPResponse:
            resp = super().get(url, stream=stream, timeout=timeout)
            if url.endswith("/out1.bin"):
                now_ks[0] = 600.0  # Exceeds max_aux_seconds=10.0 inside out_files loop
            return resp

    ks_entries = [{"ref": "top/k1", "data_sources": {"datasets": [], "kernels": ["o/k_multi", "o/k_next"]}}]
    ks_meta = {
        "o/k_multi": {"title": "KM", "code_file": "km.ipynb", "competition_sources": [COMPETITION_SLUG]},
        "o/k_next": {"title": "KN", "code_file": "kn.ipynb", "competition_sources": [COMPETITION_SLUG]},
    }
    ks_pages = {
        "o/k_multi": [
            SimpleNamespace(
                files=[
                    SimpleNamespace(file_name="out1.bin", url="https://gcs.example/km/out1.bin"),
                    SimpleNamespace(file_name="out2.bin", url="https://gcs.example/km/out2.bin"),
                    SimpleNamespace(file_name="out3.bin", url="https://gcs.example/km/out3.bin"),
                ],
                log="",
                next_page_token="",
            )
        ],
        "o/k_next": [SimpleNamespace(files=[], log="", next_page_token="")],
    }
    ks_urls = {
        "https://gcs.example/km/out1.bin": b"1111",
        "https://gcs.example/km/out2.bin": b"2222",
        "https://gcs.example/km/out3.bin": b"3333",
    }
    ks_session = _SlowKernelSession(ks_urls)
    client_ks = KaggleClient(
        work_dir=tmp_path / "ks_case",
        api=FakeKaggleApi([], ks_meta, ks_pages),
        http_session=ks_session,
        min_free_disk_bytes=1024,
        sleep_fn=lambda _: None,
    )
    res_ks_timeout = client_ks.download_auxiliary_sources(
        ks_entries,
        output_dir="downloads",
        max_aux_seconds=10.0,
        max_aux_kernels=5,
        max_aux_datasets=5,
        aux_spacing_s=0.0,
    )
    assert res_ks_timeout["kernels"][0]["status"] == "skipped_time_budget"
    assert res_ks_timeout["kernels"][0]["file_count"] == 1
    assert res_ks_timeout["kernels"][1]["status"] == "skipped_time_budget"
    assert [u for _, u in ks_session.methods_called] == ["https://gcs.example/km/out1.bin"]


def test_download_auxiliary_sources_bounded_retries_and_cli_flags(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    call_counts = {
        "dataset_list_files": 0,
        "dataset_download_file": 0,
        "kernels_pull": 0,
        "list_kernel_session_output_page": 0,
    }

    class _Always429AuxApi(FakeKaggleApi):
        def dataset_list_files(self, dataset: str, page_token=None, page_size: int = 100):
            if dataset == "o/ds_list_fail":
                call_counts["dataset_list_files"] += 1
                raise requests.exceptions.HTTPError("429", response=SimpleNamespace(status_code=429, headers={}))
            return super().dataset_list_files(dataset, page_token=page_token, page_size=page_size)

        def dataset_download_file(self, dataset: str, file_name: str, path=None, quiet=True, unzip=False):
            if dataset == "o/ds_dl_fail":
                call_counts["dataset_download_file"] += 1
                raise requests.exceptions.HTTPError("429", response=SimpleNamespace(status_code=429, headers={}))
            return super().dataset_download_file(dataset, file_name, path=path, quiet=quiet, unzip=unzip)

        def kernels_pull(self, ref: str, path: str, metadata: bool = False, quiet: bool = True):
            if ref == "o/k_pull_fail":
                call_counts["kernels_pull"] += 1
                raise requests.exceptions.HTTPError("429", response=SimpleNamespace(status_code=429, headers={}))
            return super().kernels_pull(ref, path, metadata=metadata, quiet=quiet)

        def list_kernel_session_output_page(self, owner: str, slug: str, page_token=None, page_size: int = 50):
            if f"{owner}/{slug}" == "o/k_out_fail":
                call_counts["list_kernel_session_output_page"] += 1
                raise requests.exceptions.HTTPError("429", response=SimpleNamespace(status_code=429, headers={}))
            return super().list_kernel_session_output_page(owner, slug, page_token=page_token, page_size=page_size)

    entries = [
        {
            "ref": "top/k1",
            "data_sources": {
                "datasets": ["o/ds_list_fail", "o/ds_dl_fail"],
                "kernels": ["o/k_pull_fail", "o/k_out_fail"],
            },
        }
    ]
    ds_files = {"o/ds_dl_fail": [SimpleNamespace(name="a.bin", total_bytes=8)]}
    meta = {
        "o/k_pull_fail": {"title": "P", "code_file": "p.ipynb", "competition_sources": [COMPETITION_SLUG]},
        "o/k_out_fail": {"title": "O", "code_file": "o.ipynb", "competition_sources": [COMPETITION_SLUG]},
    }
    sleeps: list[float] = []
    api = _Always429AuxApi([], meta, {}, dataset_files=ds_files)
    client = KaggleClient(
        work_dir=tmp_path,
        api=api,
        http_session=FakeHTTPSession({}),
        min_free_disk_bytes=1024,
        sleep_fn=sleeps.append,
    )
    res = client.download_auxiliary_sources(entries, output_dir="downloads", aux_spacing_s=0.0)
    assert [d["status"] for d in res["datasets"]] == ["error", "error"]
    assert [k["status"] for k in res["kernels"]] == ["error", "error"]
    # Each failing aux operation is capped at max_attempts=2 (1 retry sleep of 2.0s each)
    assert call_counts == {
        "dataset_list_files": 2,
        "dataset_download_file": 2,
        "kernels_pull": 2,
        "list_kernel_session_output_page": 2,
    }
    assert sleeps == [2.0, 2.0, 2.0, 2.0]

    captured: dict = {}

    def _fake_run_download(self, **kwargs):
        captured.update(kwargs)
        return {"entries": []}

    monkeypatch.setattr(KaggleClient, "run_download", _fake_run_download)
    rc = kaggle_main(
        [
            "--work-dir",
            str(tmp_path),
            "--max-aux-seconds",
            "45.5",
            "--max-aux-kernels",
            "3",
            "--max-aux-datasets",
            "4",
            "--skip-competition",
        ]
    )
    assert rc == 0
    assert captured["aux_max_seconds"] == pytest.approx(45.5)
    assert captured["aux_max_kernels"] == 3
    assert captured["aux_max_datasets"] == 4


def test_download_competition_essentials_covers_build_dependencies() -> None:
    """Essentials must include kickmix + every verifier file the build reads."""
    from vqcc.kaggle_client import COMPETITION_ESSENTIAL_FILES

    names = set(COMPETITION_ESSENTIAL_FILES)
    assert "kickmix/kickmix.so" in names
    assert "verifiers/dfthcsos/verify.py" in names
    assert "verifiers/dfthcsos/FeMoCo76o113e.fcidump" in names
    assert "verifiers/dfthcsos/FeMoCo76o113e.fixed_shifts.npz" in names
    assert "verifiers/dqi/verify_submission_dqi.py" in names
    assert "verifiers/invsqrt/verify_submission_invsqrt.py" in names
    # Sample submissions are fallback candidates only and are deliberately
    # excluded so the essentials download stays well under 200 MB.
    assert not any(n.startswith("sample_submission/") for n in names)


def test_download_competition_essentials_skips_existing_files(
    tmp_path: Path,
) -> None:
    """Re-running with a warm cache must not re-download existing files."""
    from vqcc.kaggle_client import COMPETITION_ESSENTIAL_FILES

    api = FakeKaggleApi(kernels=[], metadata_by_ref={}, output_pages_by_ref={})
    client = KaggleClient(work_dir=tmp_path, api=api, min_free_disk_bytes=1024)
    got = client.download_competition_essentials(
        output_dir="downloads", names=COMPETITION_ESSENTIAL_FILES[:3]
    )
    assert [g["name"] for g in got] == list(COMPETITION_ESSENTIAL_FILES[:3])
    assert api.downloaded_comp_files == list(COMPETITION_ESSENTIAL_FILES[:3])
    for g in got:
        assert (tmp_path / g["local_path"]).is_file()

    # Second call: nothing re-downloaded.
    again = client.download_competition_essentials(
        output_dir="downloads", names=COMPETITION_ESSENTIAL_FILES[:3]
    )
    assert api.downloaded_comp_files == list(COMPETITION_ESSENTIAL_FILES[:3])
    assert [g["name"] for g in again] == list(COMPETITION_ESSENTIAL_FILES[:3])


def test_fetch_top_kernels_survives_persistent_429_on_one_kernel(tmp_path: Path) -> None:
    """A kernel that stays rate-limited must be skipped, not abort the harvest."""

    class _PartlyRateLimited(FakeKaggleApi):
        def __init__(self, *args, **kwargs) -> None:
            super().__init__(*args, **kwargs)
            self.pull_attempts: dict[str, int] = {}

        def kernels_pull(self, ref: str, path: str, metadata: bool = False, quiet: bool = True):
            self.pull_attempts[ref] = self.pull_attempts.get(ref, 0) + 1
            if ref == "u1/blocked":
                resp = SimpleNamespace(status_code=429, headers={})
                raise requests.exceptions.HTTPError("429 Client Error: Too Many Requests", response=resp)
            return super().kernels_pull(ref, path, metadata=metadata, quiet=quiet)

    kernels = [
        SimpleNamespace(ref="u1/blocked", title="Blocked", author="u1", last_run_time=None, total_votes=1),
        SimpleNamespace(ref="u1/k1", title="K1", author="u1", last_run_time=None, total_votes=5),
    ]
    meta = {
        "u1/blocked": {"title": "Blocked", "code_file": "b.ipynb", "competition_sources": [COMPETITION_SLUG]},
        "u1/k1": {"title": "K1", "code_file": "k1.ipynb", "competition_sources": [COMPETITION_SLUG]},
    }
    pages = {
        "u1/k1": [
            SimpleNamespace(
                files=[SimpleNamespace(file_name="invsqrt.kmb", url="https://gcs.example/inv.kmb")],
                log="ok",
                next_page_token="",
            )
        ]
    }
    api = _PartlyRateLimited(kernels, meta, pages)
    session = FakeHTTPSession({"https://gcs.example/inv.kmb": b"INV_DATA"})
    client = KaggleClient(
        work_dir=tmp_path,
        api=api,
        http_session=session,
        min_free_disk_bytes=1024,
        sleep_fn=lambda _s: None,
    )

    entries = client.fetch_top_kernels(output_dir="downloads", limit=2)

    assert [e["ref"] for e in entries] == ["u1/k1"]
    assert entries[0]["rank"] == 1
    assert api.pull_attempts["u1/blocked"] == 7
    assert client.last_skipped_kernels
    assert client.last_skipped_kernels[0]["ref"] == "u1/blocked"
    assert client.last_skipped_kernels[0]["reason"] == "kernels_pull_failed"




class _RateLimitedApi(FakeKaggleApi):
    """Fake API whose output-listing endpoint always answers HTTP 429."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.listing_attempts = 0

    def list_kernel_session_output_page(self, owner: str, slug: str, page_token=None, page_size: int = 50):
        self.listing_attempts += 1
        response = SimpleNamespace(status_code=429, headers={"Retry-After": "0.01"})
        raise requests.exceptions.HTTPError("429 Client Error: Too Many Requests", response=response)


def test_fetch_top_kernels_degrades_on_persistent_429_instead_of_aborting(tmp_path: Path) -> None:
    """A per-kernel HTTP 429 must not discard the whole harvest manifest.

    Regression: overlapping harvest runs hit Kaggle's ListKernelSessionOutput
    quota, the old 4x/30s retry budget raised, and the entire download step
    failed with exit code 1 (see analysis/RUN_LOG_*.txt for 2026-12-08).
    """
    ref = "u1/k-rate-limited"
    meta = {
        "title": "Rate limited 33.62520",
        "code_file": "k-rate-limited.ipynb",
        "competition_sources": [COMPETITION_SLUG],
        "dataset_sources": [],
        "kernel_sources": [],
        "model_sources": [],
    }
    api = _RateLimitedApi(
        kernels=[
            SimpleNamespace(
                ref=ref,
                title="Rate limited 33.62520",
                author="u1",
                last_run_time=datetime(2026, 12, 8, tzinfo=timezone.utc),
                total_votes=3,
            )
        ],
        metadata_by_ref={ref: meta},
        output_pages_by_ref={},
    )
    client = KaggleClient(
        work_dir=tmp_path,
        api=api,
        min_free_disk_bytes=1024,
        sleep_fn=lambda _seconds: None,
    )

    entries = client.fetch_top_kernels(output_dir="downloads", limit=1)

    assert len(entries) == 1
    entry = entries[0]
    assert entry["ref"] == ref
    # Kernel source + metadata survive even though outputs could not be listed.
    assert entry["notebook_path"] is not None
    assert (tmp_path / entry["notebook_path"]).is_file()
    assert entry["output_status"] == "listing_error"
    assert entry["output_error"] and "429" in entry["output_error"]
    # Patient budget: the old default gave up after 4 attempts.
    assert api.listing_attempts >= 5


def test_output_listing_retry_budget_is_patient() -> None:
    """Defaults must outlast a multi-agent 429 storm (~minutes, not ~20s)."""
    sig = inspect.signature(KaggleClient._list_kernel_session_output_pages)
    params = sig.parameters
    attempts = params["max_attempts"].default
    base_delay = params["base_delay"].default
    max_delay = params["max_delay"].default
    assert attempts >= 8
    assert base_delay >= 8.0
    assert max_delay >= 90.0
    worst_case = sum(min(max_delay, base_delay * (2 ** i)) for i in range(attempts - 1))
    assert worst_case >= 300.0


# --------------------------------------------------------------------------- #
# Authentication resilience: SDK introspection vs direct Bearer REST
# --------------------------------------------------------------------------- #
def _status_session(status: int, calls: list[str] | None = None):
    class _Resp:
        status_code = status
        text = ""

    class _Sess:
        def get(self, url, params=None, headers=None, timeout=None, **_kw):
            if calls is not None:
                calls.append(url)
            return _Resp()

    return _Sess()


def _install_broken_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    """Model the observed SDK behaviour: construction succeeds, authenticate exits.

    ``KaggleApi.authenticate`` calls ``exit(1)`` when token introspection does not
    confirm the token, and ``SystemExit`` is not an ``Exception``, so the failure
    escapes every ``except Exception`` in the pipeline.
    """

    class _BrokenSDK:
        def __init__(self) -> None:
            self.config_values: dict[str, str] = {}

        def _load_config(self) -> None:  # pragma: no cover - trivial
            return None

        def authenticate(self) -> None:
            raise SystemExit(1)

    from kaggle.api import kaggle_api_extended as _kae

    monkeypatch.setattr(_kae, "KaggleApi", _BrokenSDK)


def test_authenticate_falls_back_when_only_sdk_introspection_breaks(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A valid token + broken introspection must still produce a usable client.

    This is the exact failure observed in Actions run 48324342931: the SDK's
    ``authenticate()`` called ``exit(1)`` while ``www.kaggle.com/api/v1``
    answered the same token with HTTP 200.
    """
    monkeypatch.setenv("KAGGLE_API_TOKEN", "KGAT_unit_test_token_value")
    monkeypatch.setattr("vqcc.kaggle_client.AUTH_RETRY_ATTEMPTS", 1)
    sleeps: list[float] = []
    client = KaggleClient(work_dir=tmp_path, http_session=_status_session(200), sleep_fn=sleeps.append)

    _install_broken_sdk(monkeypatch)
    api = client.authenticate()
    # The fallback client carries the token the SDK would have installed.
    assert api is not None
    assert client.api is api
    assert "KGAT_unit_test_token_value" in str(getattr(api, "config_values", {}))


def test_authenticate_raises_actionable_error_on_revoked_token(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """HTTP 401 on REST means the secret is stale: say so, do not blame the network."""
    monkeypatch.setenv("KAGGLE_API_TOKEN", "KGAT_revoked_token")
    monkeypatch.setattr("vqcc.kaggle_client.AUTH_RETRY_ATTEMPTS", 1)
    client = KaggleClient(work_dir=tmp_path, http_session=_status_session(401), sleep_fn=lambda _s: None)

    _install_broken_sdk(monkeypatch)
    with pytest.raises(RuntimeError, match="rejected by the Kaggle API"):
        client.authenticate()


def test_authenticate_distinguishes_outage_from_revocation(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("KAGGLE_API_TOKEN", "KGAT_unit_test_token_value")
    monkeypatch.setattr("vqcc.kaggle_client.AUTH_RETRY_ATTEMPTS", 1)
    client = KaggleClient(work_dir=tmp_path, http_session=_status_session(503), sleep_fn=lambda _s: None)

    _install_broken_sdk(monkeypatch)
    with pytest.raises(RuntimeError, match="network/outage"):
        client.authenticate()


def test_rest_token_status_is_none_without_a_token(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("KAGGLE_API_TOKEN", raising=False)
    client = KaggleClient(work_dir=tmp_path, http_session=_status_session(200))
    assert client.rest_token_status() is None
def test_failed_output_download_is_partial_not_ok(tmp_path: Path) -> None:
    ref = "u/k"
    api = FakeKaggleApi(
        [SimpleNamespace(ref=ref, title="K", author="u", last_run_time=None, total_votes=0)],
        {ref: {"title": "K", "code_file": "k.ipynb", "competition_sources": [COMPETITION_SLUG]}},
        {ref: [SimpleNamespace(files=[SimpleNamespace(file_name="lost.bin", url="https://example/lost")],
                               log="available log", next_page_token="")]},
    )
    client = KaggleClient(work_dir=tmp_path, api=api, http_session=FakeHTTPSession({}),
                          min_free_disk_bytes=1024, sleep_fn=lambda _: None)
    entries = client.fetch_top_kernels(limit=1)
    assert entries[0]["output_status"] == "partial_output"
    assert entries[0]["output_files_listed"] == 1
    assert entries[0]["output_files_failed"] == 1


def test_pull_retry_budget_stops_the_harvest_instead_of_sleeping_forever(tmp_path: Path, monkeypatch) -> None:
    """Run 48462947569 died at its 4 h job timeout with every kernel 429'd.

    A per-run retry budget makes the harvest degrade: once the budget is spent,
    remaining kernels are recorded as skipped and the caller still gets entries.
    """

    class _AlwaysRateLimited(FakeKaggleApi):
        def kernels_pull(self, ref, path, metadata=False, quiet=True):
            resp = SimpleNamespace(status_code=429, headers={})
            raise requests.exceptions.HTTPError("429 Client Error: Too Many Requests", response=resp)

    import vqcc.kaggle_client as kc

    monkeypatch.setattr(kc, "_KERNEL_PULL_BUDGET_S", 0.0)
    kernels = [
        SimpleNamespace(ref="u1/a", title="A", author="u1", last_run_time=None, total_votes=2),
        SimpleNamespace(ref="u1/b", title="B", author="u1", last_run_time=None, total_votes=1),
    ]
    api = _AlwaysRateLimited(kernels, {}, {})
    client = KaggleClient(work_dir=tmp_path, api=api, http_session=FakeHTTPSession({}), min_free_disk_bytes=0)
    entries = client.fetch_top_kernels(output_dir="downloads", limit=2, inter_kernel_delay_s=0.0)

    assert entries == []
    reasons = [s["reason"] for s in client.last_skipped_kernels]
    assert reasons.count("pull_retry_budget_exhausted") == 2
