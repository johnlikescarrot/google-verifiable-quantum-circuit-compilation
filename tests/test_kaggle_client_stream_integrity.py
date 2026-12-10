"""Regression tests for atomic, length-aware Kaggle download streaming."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from vqcc.kaggle_client import KaggleClient


class FakeHTTPResponse:
    def __init__(self, content: bytes, headers: dict[str, str] | None = None) -> None:
        self.content = content
        self.headers = headers if headers is not None else {"Content-Length": str(len(content))}
        self.closed = False

    def raise_for_status(self) -> None:
        return None

    def iter_content(self, chunk_size: int = 1024):
        for start in range(0, len(self.content), chunk_size):
            yield self.content[start : start + chunk_size]

    def close(self) -> None:
        self.closed = True


@pytest.mark.parametrize("declared", ["10", "2", "0"])
def test_stream_length_mismatch_never_promotes_partial_file(
    tmp_path: Path, declared: str
) -> None:
    response = FakeHTTPResponse(b"partial", headers={"Content-Length": declared})
    session = SimpleNamespace(get=lambda *args, **kwargs: response)
    client = KaggleClient(
        work_dir=tmp_path,
        api=object(),
        http_session=session,
        min_free_disk_bytes=0,
    )
    dest = tmp_path / "submission.zip"
    dest.write_bytes(b"previous-complete-file")

    with pytest.raises(RuntimeError, match="Incomplete download"):
        client._stream_download("https://example.invalid/file", dest)

    assert dest.read_bytes() == b"previous-complete-file"
    assert not (tmp_path / "submission.zip.part").exists()
    assert client.budget.downloaded_bytes == 0
    assert response.closed


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Content-Length": "unknown"},
        {"Content-Length": "3", "Content-Encoding": "gzip"},
    ],
)
def test_stream_unknown_or_encoded_length_accepts_decoded_bytes(
    tmp_path: Path, headers: dict[str, str]
) -> None:
    response = FakeHTTPResponse(b"decoded-payload", headers=headers)
    session = SimpleNamespace(get=lambda *args, **kwargs: response)
    client = KaggleClient(
        work_dir=tmp_path,
        api=object(),
        http_session=session,
        min_free_disk_bytes=0,
    )
    dest = tmp_path / "out.bin"

    info = client._stream_download("https://example.invalid/file", dest)

    assert dest.read_bytes() == b"decoded-payload"
    assert info["size_bytes"] == len(b"decoded-payload")
    assert response.closed
