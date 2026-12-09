"""Reliable, token-only downloads of Kaggle competition files.

Kaggle's API does not return the requested file bytes directly. Its download endpoint
returns a streamed HTTP response whose URL identifies a server-generated archive (often
``<requested-name>.zip``). The official Kaggle client resolves that URL, writes the
response, and unwraps only that exact auto-compression wrapper. This module follows the
same protocol using the ``kagglesdk`` transport already used by the submission client.

Downloads are isolated per requested file, retried without logging credentials, and
reported only after the expected file exists at its competition-relative path.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Sequence
from urllib.parse import unquote, urlsplit

from vqcc.kaggle_client import COMPETITION_ESSENTIAL_FILES

COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"
ESSENTIALS: tuple[str, ...] = COMPETITION_ESSENTIAL_FILES
MEASUREMENT_CRITICAL: tuple[str, ...] = (
    "kickmix/kickmix.so",
    "verifiers/dfthcsos/verify.py",
    "verifiers/dfthcsos/scoreinfra/costs_prepare.py",
    "verifiers/dfthcsos/scoreinfra/circuits.py",
    "verifiers/dfthcsos/scoreinfra/dfthc_math.py",
)
_RETRYABLE = frozenset({408, 429, 500, 502, 503, 504})


@dataclass
class FetchReport:
    """Per-file outcome of an essentials fetch."""

    present: dict[str, int] = field(default_factory=dict)
    fetched: dict[str, int] = field(default_factory=dict)
    failed: dict[str, str] = field(default_factory=dict)

    @property
    def missing(self) -> list[str]:
        return sorted(set(self.failed) - set(self.present) - set(self.fetched))

    def as_dict(self) -> dict[str, Any]:
        return {
            "present": self.present,
            "fetched": self.fetched,
            "failed": self.failed,
            "missing": self.missing,
            "measurement_critical_missing": [
                f for f in MEASUREMENT_CRITICAL if f in self.missing
            ],
        }


def _materialize_response(response: Any, file_name: str, target: Path) -> dict[str, Any]:
    """Save the SDK's streamed response using Kaggle's auto-zip naming contract."""
    target.parent.mkdir(parents=True, exist_ok=True)
    request_url = getattr(getattr(response, "request", None), "url", None) or getattr(response, "url", "")
    basename = unquote(urlsplit(request_url).path.rsplit("/", 1)[-1])
    requested_name = Path(file_name).name
    auto_compressed = basename == requested_name + ".zip"
    archive = target.with_name(basename or (target.name + ".download"))
    if archive.resolve() == target.resolve():
        archive = target.with_name(target.name + ".download")

    try:
        with archive.open("wb") as out:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    out.write(chunk)
        if auto_compressed:
            try:
                with zipfile.ZipFile(archive) as zf:
                    members = [name for name in zf.namelist() if not name.endswith("/")]
                    if len(members) == 1:
                        # Ignore the member's internal name; the request path is canonical.
                        with zf.open(members[0]) as src, target.open("wb") as dst:
                            shutil.copyfileobj(src, dst)
                    else:
                        zf.extractall(target.parent)
            except zipfile.BadZipFile as exc:
                raise ValueError(f"Kaggle returned a corrupt archive for {file_name}") from exc
        else:
            archive.replace(target)
    finally:
        archive.unlink(missing_ok=True)

    if not target.is_file() or target.stat().st_size == 0:
        return {"error": "expected file missing or empty after download"}
    return {"size_bytes": target.stat().st_size, "transport": "kagglesdk"}


def _download_response(file_name: str, target: Path, *, token: str) -> dict[str, Any]:
    """Fetch through Kaggle's generated SDK and safely materialize one file."""
    import kagglesdk  # type: ignore
    from kagglesdk.competitions.types.competition_api_service import (  # type: ignore
        ApiDownloadDataFileRequest,
    )

    sdk = kagglesdk.KaggleClient(api_token=token)
    with sdk as client:
        request = ApiDownloadDataFileRequest()
        request.competition_name = COMPETITION_SLUG
        request.file_name = file_name
        response = client.competitions.competition_api_client.download_data_file(request)
        response.raise_for_status()
        return _materialize_response(response, file_name, target)


def fetch_essentials(
    *,
    root: Path,
    token: str | None = None,
    names: Sequence[str] | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
    passes: int = 4,
    max_attempts: int = 5,
) -> FetchReport:
    """Ensure each requested file exists under ``root`` (downloads/competition)."""
    token = (token if token is not None else os.environ.get("KAGGLE_API_TOKEN", "")).strip()
    if not token:
        raise RuntimeError("KAGGLE_API_TOKEN is required to fetch competition files")
    wanted = list(names if names is not None else ESSENTIALS)
    report = FetchReport()
    for rel in wanted:
        target = Path(root) / rel
        if target.is_file() and target.stat().st_size > 0:
            report.present[rel] = target.stat().st_size

    for pass_no in range(1, max(1, int(passes)) + 1):
        still = [rel for rel in wanted if rel not in report.present and rel not in report.fetched]
        if not still:
            break
        for rel in still:
            target = Path(root) / rel
            error = "unknown failure"
            for attempt in range(1, max(1, int(max_attempts)) + 1):
                try:
                    result = _download_response(rel, target, token=token)
                    if "size_bytes" in result:
                        report.fetched[rel] = int(result["size_bytes"])
                        report.failed.pop(rel, None)
                        error = ""
                        break
                    error = str(result.get("error", error))
                except Exception as exc:  # noqa: BLE001 - capture independently per file
                    # Exception text from HTTP clients may contain request URLs; retain
                    # only type and status to ensure credentials/signed URLs never enter logs.
                    response = getattr(exc, "response", None)
                    status = getattr(response, "status_code", None)
                    error = f"{type(exc).__name__}" + (f" HTTP {status}" if status else "")
                    # Retry transport failures and status-less HTTP client errors; stop
                    # immediately on a definitive non-retryable Kaggle response (for
                    # example 403/404) rather than issuing redundant requests.
                    if status is not None and status not in _RETRYABLE:
                        break
                if attempt < max_attempts:
                    sleep_fn(min(60.0, 5.0 * 2 ** (attempt - 1)))
            if error:
                report.failed[rel] = error
        if pass_no < passes:
            sleep_fn(10.0 * pass_no)
    return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fetch competition essentials reliably")
    parser.add_argument("--root", type=Path, default=Path("downloads/competition"))
    parser.add_argument("--token", default=None)
    parser.add_argument("--json-out", type=Path, default=Path("analysis/ESSENTIALS_DIAG.json"))
    parser.add_argument("--passes", type=int, default=4)
    args = parser.parse_args(list(argv) if argv is not None else None)
    report = fetch_essentials(root=args.root, token=args.token, passes=args.passes)
    payload = report.as_dict()
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0 if not payload["measurement_critical_missing"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
