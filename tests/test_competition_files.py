from __future__ import annotations

import io
import zipfile
from pathlib import Path

from vqcc import competition_files


class FakeResponse:
    def __init__(self, payload: bytes, url: str):
        self.payload = payload
        self.request = type("Request", (), {"url": url})()

    def iter_content(self, chunk_size: int):
        assert chunk_size > 0
        yield self.payload[:3]
        yield b""
        yield self.payload[3:]


def _zip_bytes(name: str, body: bytes) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(name, body)
    return out.getvalue()


def test_materialize_unwraps_kaggle_single_file_wrapper_at_requested_path(tmp_path: Path):
    target = tmp_path / "verifiers" / "dfthcsos" / "reference.bin"
    response = FakeResponse(
        _zip_bytes("opaque-server-member", b"reference payload"),
        "https://storage.example/reference.bin.zip?signature=ignored",
    )
    result = competition_files._materialize_response(
        response, "verifiers/dfthcsos/reference.bin", target
    )
    assert target.read_bytes() == b"reference payload"
    assert result["size_bytes"] == len(b"reference payload")
    assert not target.with_name("reference.bin.zip").exists()


def test_materialize_preserves_a_requested_zip_file(tmp_path: Path):
    target = tmp_path / "sample.zip"
    payload = _zip_bytes("inside.txt", b"keep this archive intact")
    response = FakeResponse(payload, "https://storage.example/sample.zip?signature=ignored")
    competition_files._materialize_response(response, "sample.zip", target)
    assert target.read_bytes() == payload
    with zipfile.ZipFile(target) as zf:
        assert zf.read("inside.txt") == b"keep this archive intact"


def test_materialize_writes_uncompressed_file(tmp_path: Path):
    target = tmp_path / "kickmix.so"
    response = FakeResponse(b"ELF bytes", "https://storage.example/kickmix.so?signature=ignored")
    competition_files._materialize_response(response, "kickmix/kickmix.so", target)
    assert target.read_bytes() == b"ELF bytes"


def test_essentials_match_the_canonical_download_manifest():
    from vqcc.kaggle_client import COMPETITION_ESSENTIAL_FILES

    assert competition_files.ESSENTIALS == COMPETITION_ESSENTIAL_FILES
    assert set(competition_files.MEASUREMENT_CRITICAL) <= set(competition_files.ESSENTIALS)


def test_report_marks_only_missing_measurement_critical_files():
    report = competition_files.FetchReport(failed={"kickmix/kickmix.so": "HTTP 429"})
    payload = report.as_dict()
    assert payload["missing"] == ["kickmix/kickmix.so"]
    assert payload["measurement_critical_missing"] == ["kickmix/kickmix.so"]
