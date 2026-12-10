"""Kaggle API client and Top-10 downloader for VQCC.

Uses KAGGLE_API_TOKEN authentication exclusively (never logs or stores secrets).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import posixpath
import re
import shutil
import time
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, TypeVar
from urllib.parse import quote

import requests

from vqcc import COMPETITION_ID, COMPETITION_SLUG

# Files the build + local multi-salt verifier actually require from the
# competition data set: the kickmix simulator plus the verifier sources and
# their data (dfthcsos fcidump + fixed shifts). Everything else in the
# competition bundle (~2.3 GB, dominated by sample_submission/dqi.kmb) is
# optional candidate material and is skipped so builds survive API rate limits.
COMPETITION_ESSENTIAL_FILES: tuple[str, ...] = (
    "kickmix/kickmix.so",
    "verifiers/dfthcsos/FeMoCo76o113e.fcidump",
    "verifiers/dfthcsos/FeMoCo76o113e.fixed_shifts.npz",
    "verifiers/dfthcsos/SCORING_README.md",
    "verifiers/dfthcsos/__init__.py",
    "verifiers/dfthcsos/example_submission/angle_k_reference_circuit.py",
    "verifiers/dfthcsos/scoreinfra/__init__.py",
    "verifiers/dfthcsos/scoreinfra/circuits.py",
    "verifiers/dfthcsos/scoreinfra/costs_prepare.py",
    "verifiers/dfthcsos/scoreinfra/dfthc_math.py",
    "verifiers/dfthcsos/scoreinfra/reference.py",
    "verifiers/dfthcsos/verify.py",
    "verifiers/dqi/__init__.py",
    "verifiers/dqi/dqi_reference_circuit.py",
    "verifiers/dqi/verify_submission_dqi.py",
    "verifiers/invsqrt/__init__.py",
    "verifiers/invsqrt/nr_reference_circuit.py",
    "verifiers/invsqrt/verify_submission_invsqrt.py",
)

DEFAULT_MAX_TOTAL_BYTES = 10 * 1024 * 1024 * 1024  # 10 GB overall cap
DEFAULT_MIN_FREE_DISK_BYTES = 3 * 1024 * 1024 * 1024  # 3 GB min free disk guard
DEFAULT_MAX_SOURCE_BYTES = int(1.5 * 1024 * 1024 * 1024)  # 1.5 GB per-source cap
DEFAULT_BUNDLE_MAX_BYTES = 440 * 1024 * 1024  # < 450 MB Actions artifact cap
CHUNK_SIZE = 1024 * 1024  # 1 MiB streaming chunks
# Raw Bearer REST surface (the same api/v1 namespace probe_kaggle uses). The
# SDK's introspective auth path can fail while this surface keeps accepting the
# same KAGGLE_API_TOKEN, so downloads fall back to it per file.
REST_API_BASE = "https://www.kaggle.com/api/v1"
_RETRYABLE_HTTP_STATUSES = frozenset({429, 500, 502, 503, 504})

# Kaggle rate-limits per API token, and several harvest runs can share one
# token (one per repository), so data-file endpoints answer 429 in bursts.
# Large binary downloads are expensive to lose, so they get a far more patient
# profile than the generic 4x/3s/30s default.
KAGGLE_DATA_RETRY: dict[str, float] = {
    "max_attempts": 8,
    "base_delay": 10.0,
    "max_delay": 120.0,
}

# `kernels_pull` is the most aggressively rate-limited Kaggle endpoint. A single
# 429 during a top-N harvest must retry with a long backoff rather than abort
# the run, otherwise parallel workflows starve each other of the top-10 data.
_KERNEL_PULL_ATTEMPTS = int(os.environ.get("VQCC_KERNEL_PULL_ATTEMPTS", "7"))
_KERNEL_PULL_BASE_DELAY_S = 10.0
_KERNEL_PULL_MAX_DELAY_S = 180.0

# A pool of ~10 kernels x 7 attempts with a 180 s ceiling is ~35 minutes of pure
# sleeping, which is how an archive run died at its 4-hour job timeout with every
# kernel skipped by HTTP 429 (run 48462947569, 2026-12-10).  The retry budget is
# therefore per *run*, not per kernel: once it is spent, the remaining kernels are
# recorded as skipped instead of slept on, so the harvest always reaches its
# analysis stage with whatever it managed to pull.
_KERNEL_PULL_BUDGET_S = float(os.environ.get("VQCC_KERNEL_PULL_BUDGET_S", "900"))

#: Base URL of the REST API the Bearer header authenticates against.
KAGGLE_REST_ROOT = "https://www.kaggle.com/api/v1"

# The SDK proves a token by introspecting it against api.kaggle.com, which
# rate-limits hard when many harvest workflows share one token. Retry that gate
# before falling back to a REST-validated client (see KaggleClient.authenticate).
AUTH_RETRY_ATTEMPTS = int(os.environ.get("VQCC_AUTH_RETRY_ATTEMPTS", "3"))
AUTH_RETRY_BASE_DELAY_S = float(os.environ.get("VQCC_AUTH_RETRY_BASE_DELAY_S", "15"))
AUTH_RETRY_MAX_DELAY_S = float(os.environ.get("VQCC_AUTH_RETRY_MAX_DELAY_S", "120"))
_T = TypeVar("_T")


def _extract_http_status(exc: Exception) -> int | None:
    resp = getattr(exc, "response", None)
    for obj in (resp, exc):
        if obj is None:
            continue
        code = getattr(obj, "status_code", None)
        if code is None:
            code = getattr(obj, "status", None)
        if isinstance(code, int):
            return code
    return None


def _extract_retry_after_seconds(exc: Exception) -> float | None:
    resp = getattr(exc, "response", None)
    for obj in (resp, exc):
        if obj is None:
            continue
        headers = getattr(obj, "headers", None)
        if headers and hasattr(headers, "get"):
            raw = headers.get("Retry-After") or headers.get("retry-after")
            if raw is not None:
                try:
                    val = float(str(raw).strip())
                    if val > 0:
                        return val
                except ValueError:
                    pass
    return None


def _is_retryable_kaggle_error(exc: Exception) -> bool:
    """Return True if exc represents a transient HTTP 429/5xx or network error."""
    if isinstance(exc, (requests.exceptions.ConnectionError, requests.exceptions.Timeout)):
        return True
    if isinstance(exc, requests.exceptions.HTTPError):
        status = _extract_http_status(exc)
        if status in _RETRYABLE_HTTP_STATUSES:
            return True
    status = _extract_http_status(exc)
    if status in _RETRYABLE_HTTP_STATUSES:
        return True
    msg = str(exc).lower()
    if "too many requests" in msg or "rate limit" in msg:
        return True
    if re.search(r"\b(?:429|500|502|503|504)\b", msg):
        return True
    return False


def _retry_kaggle_call(
    fn: Callable[[], _T],
    sleep_fn: Callable[[float], None] = time.sleep,
    max_attempts: int = 8,
    base_delay: float = 5.0,
    max_delay: float = 60.0,
) -> _T:
    """Execute fn with bounded exponential backoff on transient Kaggle API / HTTP errors."""
    attempts = max(1, int(max_attempts))
    for attempt in range(1, attempts + 1):
        try:
            return fn()
        except Exception as exc:
            if attempt >= attempts or not _is_retryable_kaggle_error(exc):
                raise
            delay = min(max_delay, base_delay * (2 ** (attempt - 1)))
            retry_after = _extract_retry_after_seconds(exc)
            if retry_after is not None:
                delay = min(max_delay, max(delay, retry_after))
            sleep_fn(delay)
    raise AssertionError("unreachable")  # pragma: no cover

SCORE_PATTERNS = [
    re.compile(r"(?:gm[_\s-]*score|leaderboard|lb|public[_\s-]*score|score)\s*[:=\s|-]*([1-9]\d\.\d{2,6})", re.I),
    re.compile(r"\b([23]\d\.\d{3,5})\b"),
]


@dataclass
class BudgetTracker:
    """Tracks cumulative download footprint and enforces free-disk guards."""

    max_total_bytes: int = DEFAULT_MAX_TOTAL_BYTES
    min_free_disk_bytes: int = DEFAULT_MIN_FREE_DISK_BYTES
    max_source_bytes: int = DEFAULT_MAX_SOURCE_BYTES
    downloaded_bytes: int = 0

    def check_available(self, dest_dir: Path, expected_bytes: int = 0) -> tuple[bool, str]:
        if expected_bytes > self.max_source_bytes:
            return False, f"expected size {expected_bytes} exceeds per-source cap {self.max_source_bytes}"
        if self.downloaded_bytes + expected_bytes > self.max_total_bytes:
            return False, (
                f"projected total {self.downloaded_bytes + expected_bytes} "
                f"exceeds total cap {self.max_total_bytes}"
            )
        probe = dest_dir if dest_dir.exists() else dest_dir.parent
        while not probe.exists() and probe != probe.parent:
            probe = probe.parent
        free_bytes = shutil.disk_usage(probe).free
        if free_bytes - expected_bytes < self.min_free_disk_bytes:
            return False, (
                f"free disk {free_bytes} minus {expected_bytes} drops below "
                f"minimum guard {self.min_free_disk_bytes}"
            )
        return True, "ok"

    def record(self, num_bytes: int) -> None:
        self.downloaded_bytes += max(0, int(num_bytes))


def _safe_slug_dir(ref: str) -> str:
    owner, slug = _split_ref(ref)
    clean_owner = re.sub(r"[^A-Za-z0-9_.-]+", "_", owner)
    clean_slug = re.sub(r"[^A-Za-z0-9_.-]+", "_", slug)
    return f"{clean_owner}__{clean_slug}"


def _split_ref(ref: str) -> tuple[str, str]:
    clean = ref.split("/versions/")[0].strip("/")
    parts = clean.split("/")
    if len(parts) >= 2:
        return parts[0], parts[1]
    return "unknown", clean or "kernel"


def _item_field(item: Any, *names: str, default: Any = None) -> Any:
    """Read a field from either a Kaggle SDK model or a REST JSON mapping."""
    for name in names:
        if isinstance(item, dict) and name in item:
            value = item[name]
        else:
            value = getattr(item, name, None)
        if value is not None:
            return value
    return default


def _rel_path(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return os.path.relpath(path, root).replace(os.sep, "/")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _extract_claimed_score(title: str, notebook_text: str = "", log_text: str = "") -> float | None:
    """Extract plausible competition GM score (between 10.0 and 100.0) from text."""
    for source in (log_text, title, notebook_text):
        if not source:
            continue
        for pat in SCORE_PATTERNS:
            matches = pat.findall(source)
            for m in matches:
                try:
                    val = float(m)
                except ValueError:
                    continue
                if 10.0 <= val <= 100.0:
                    return val
    return None


def _read_notebook_text(notebook_path: Path | None) -> str:
    if not notebook_path or not notebook_path.exists():
        return ""
    try:
        raw = notebook_path.read_text(encoding="utf-8", errors="replace")
        if notebook_path.suffix == ".ipynb":
            nb = json.loads(raw)
            chunks: list[str] = []
            for cell in nb.get("cells", []):
                src = cell.get("source", [])
                if isinstance(src, list):
                    chunks.append("".join(src))
                elif isinstance(src, str):
                    chunks.append(src)
            return "\n".join(chunks)
        return raw
    except Exception:
        return ""


def _safe_unpack_zip(
    zip_path: Path,
    extract_dir: Path,
    budget: BudgetTracker | None = None,
    sha256_blobs: dict[str, Path] | None = None,
) -> list[Path]:
    """Safely extract zip contents into extract_dir, enforcing traversal, budget, and SHA-256 dedup."""
    extracted: list[Path] = []
    extract_dir.mkdir(parents=True, exist_ok=True)
    root_real = extract_dir.resolve()
    with zipfile.ZipFile(zip_path, "r") as zf:
        valid_infos: list[tuple[zipfile.ZipInfo, Path]] = []
        total_uncompressed = 0
        for info in zf.infolist():
            if info.is_dir():
                continue
            rel = posixpath.normpath(info.filename.replace("\\", "/")).lstrip("/")
            if rel.startswith("..") or "/../" in f"/{rel}":
                continue
            target = (extract_dir / rel).resolve()
            if not str(target).startswith(str(root_real) + os.sep) and target != root_real:
                continue
            valid_infos.append((info, target))
            total_uncompressed += max(0, int(getattr(info, "file_size", 0) or 0))

        if budget is not None:
            ok, reason = budget.check_available(extract_dir, total_uncompressed)
            if not ok:
                raise RuntimeError(
                    f"Unpack aborted by disk/budget guard for {zip_path.name}: {reason}"
                )

        for info, target in valid_infos:
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp_target = target.with_suffix(target.suffix + ".part")
            h = hashlib.sha256()
            written = 0
            try:
                with zf.open(info, "r") as src, tmp_target.open("wb") as dst:
                    while True:
                        chunk = src.read(CHUNK_SIZE)
                        if not chunk:
                            break
                        written += len(chunk)
                        if budget is not None and written > budget.max_source_bytes:
                            raise RuntimeError(
                                f"Unpacked entry {info.filename} exceeded per-source cap ({budget.max_source_bytes} bytes)"
                            )
                        h.update(chunk)
                        dst.write(chunk)
            except Exception:
                tmp_target.unlink(missing_ok=True)
                raise

            sha = h.hexdigest()
            existing = sha256_blobs.get(sha) if sha256_blobs is not None else None
            if existing is not None and existing.exists():
                tmp_target.unlink(missing_ok=True)
                if target.exists():
                    target.unlink()
                try:
                    os.link(existing, target)
                except OSError:
                    shutil.copy2(existing, target)
                    if budget is not None:
                        budget.record(written)
            else:
                tmp_target.replace(target)
                if sha256_blobs is not None:
                    sha256_blobs[sha] = target
                if budget is not None:
                    budget.record(written)
            extracted.append(target)
    return extracted


def _discover_candidates(output_dir: Path, work_dir: Path) -> dict[str, list[dict[str, Any]]]:
    """Scan downloaded/unpacked output files for invsqrt, dqi, and dfthcsos candidates."""
    candidates: dict[str, list[dict[str, Any]]] = {
        "invsqrt": [],
        "dqi": [],
        "dfthcsos": [],
    }
    if not output_dir.exists():
        return candidates

    seen_invsqrt: set[str] = set()
    seen_dqi: set[str] = set()
    seen_dfth_dirs: set[Path] = set()

    for path in sorted(output_dir.rglob("*")):
        if not path.is_file():
            continue
        lower_name = path.name.lower()
        if lower_name.startswith("invsqrt") and lower_name.endswith(".kmb"):
            sha = _sha256_file(path)
            if sha not in seen_invsqrt:
                seen_invsqrt.add(sha)
                candidates["invsqrt"].append({"path": _rel_path(path, work_dir), "sha256": sha})
        elif lower_name.startswith("dqi") and lower_name.endswith(".kmb"):
            sha = _sha256_file(path)
            if sha not in seen_dqi:
                seen_dqi.add(sha)
                candidates["dqi"].append({"path": _rel_path(path, work_dir), "sha256": sha})
        elif lower_name == "submission.npz":
            parent = path.parent
            if parent in seen_dfth_dirs:
                continue
            seen_dfth_dirs.add(parent)
            angles = sorted(
                [p for p in parent.iterdir() if p.is_file() and re.match(r"^angle_k_\d+\.(kmb|kmx)$", p.name)],
                key=lambda p: int(re.search(r"(\d+)", p.name).group(1)),  # type: ignore[union-attr]
            )
            candidates["dfthcsos"].append(
                {
                    "dir": _rel_path(parent, work_dir),
                    "npz_sha256": _sha256_file(path),
                    "angle_count": len(angles),
                    "angle_files": [_rel_path(p, work_dir) for p in angles],
                }
            )
    return candidates


def _whoami_username(token: str, session: Any | None = None) -> str | None:
    """Best-effort username lookup on the raw Bearer REST surface."""
    sess = session or requests.Session()
    try:
        resp = sess.get(
            f"{REST_API_BASE}/me",
            headers={"Authorization": f"Bearer {token}"},
            timeout=60,
        )
        if resp.status_code == 200:
            data = resp.json() or {}
            for key in ("userName", "username", "name"):
                value = data.get(key)
                if isinstance(value, str) and value:
                    return value
    except Exception:  # noqa: BLE001 - username is cosmetic for these calls
        return None
    return None


def build_authenticated_kaggle_api(token: str | None = None, session: Any | None = None) -> Any:
    """Return a usable ``KaggleApi`` even when SDK introspection refuses the token.

    Complements :meth:`KaggleClient.authenticate` for callers outside the client
    (``submission_guard``, ``submit_archive``). The kaggle SDK's
    ``authenticate()`` validates the token against
    ``api.kaggle.com/api/v1/oauth2/introspect`` and *exits the whole process*
    (``print_auth_help()`` + ``exit(1)``) when that endpoint cannot confirm it,
    even when the data plane still accepts the same bearer token (raw REST
    against ``www.kaggle.com/api/v1`` keeps working). Every call this package
    makes goes through the data plane, so on that path the token is configured
    directly instead of failing the run.
    """
    tok = (token if token is not None else os.environ.get("KAGGLE_API_TOKEN", "")).strip()
    if not tok:
        raise RuntimeError(
            "KAGGLE_API_TOKEN environment variable is missing or empty. "
            "Set KAGGLE_API_TOKEN before invoking KaggleClient."
        )

    # Newer SDK builds only consume the token from ~/.kaggle/access_token.
    from vqcc.kaggle_auth import ensure_kaggle_credentials

    ensure_kaggle_credentials(token=tok)

    # Lazy import so unit tests using mocked `api` do not trigger kaggle.__init__ auto-auth.
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    try:
        api.authenticate()
    except (SystemExit, Exception) as exc:  # noqa: BLE001 - documented fallback below
        username = _whoami_username(tok, session) or "kaggle-api-token-user"
        try:
            api._load_config()
        except Exception:  # noqa: BLE001 - config is optional for token auth
            pass
        api.config_values[api.CONFIG_NAME_TOKEN] = tok
        api.config_values[api.CONFIG_NAME_USER] = username
        api.config_values[api.CONFIG_NAME_AUTH_METHOD] = "access_token"
        api._authenticated = True
        print(
            "kaggle SDK introspective auth unavailable "
            f"({type(exc).__name__}); configured KAGGLE_API_TOKEN directly "
            f"for data-plane calls (user={username})."
        )
    return api


class KaggleClient:
    """Wrapper over Kaggle SDK/API v2.2.5 enforcing token auth, pagination, and disk budgets."""

    def __init__(
        self,
        work_dir: Path | str = ".",
        api: Any | None = None,
        http_session: Any | None = None,
        max_total_bytes: int = DEFAULT_MAX_TOTAL_BYTES,
        min_free_disk_bytes: int = DEFAULT_MIN_FREE_DISK_BYTES,
        max_source_bytes: int = DEFAULT_MAX_SOURCE_BYTES,
        max_output_file_bytes: int | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.work_dir = Path(work_dir).resolve()
        self.api = api
        self.http_session = http_session or requests.Session()
        self.max_output_file_bytes = max_output_file_bytes
        self._sleep_fn = sleep_fn
        self.budget = BudgetTracker(
            max_total_bytes=max_total_bytes,
            min_free_disk_bytes=min_free_disk_bytes,
            max_source_bytes=max_source_bytes,
        )
        self._sha256_blobs: dict[str, Path] = {}
        self._unpacked_zip_shas: set[str] = set()
        # Populated by `fetch_top_kernels` when individual kernels are skipped
        # because Kaggle kept returning a transient error (HTTP 429/5xx).
        self.last_skipped_kernels: list[dict[str, Any]] = []

    def rest_token_status(self, token: str | None = None) -> int | None:
        """HTTP status of a direct Bearer call, or None when the call itself failed.

        The official SDK proves a token by asking ``api.kaggle.com`` to introspect
        it (``KaggleApi._authenticate_with_access_token`` -> ``_introspect_token``)
        and then calls ``exit(1)`` -- a ``BaseException`` that ``except Exception``
        never sees -- when that round-trip does not confirm the token.  The data
        and submission paths only need ``www.kaggle.com/api/v1`` with a Bearer
        header, so this probe is the ground truth for "is the token usable".
        """
        tok = (token if token is not None else os.environ.get("KAGGLE_API_TOKEN", "")).strip()
        if not tok:
            return None
        url = f"{KAGGLE_REST_ROOT}/competitions/data/list/{COMPETITION_SLUG}"
        try:
            resp = self.http_session.get(
                url,
                params={"pageSize": 1},
                headers={"Authorization": f"Bearer {tok}", "Accept": "application/json"},
                timeout=60,
            )
            return int(getattr(resp, "status_code", 0) or 0)
        except Exception:
            return None

    def _fallback_api_from_token(self, token: str) -> Any:
        """Build a usable ``KaggleApi`` when only introspection is broken.

        Verification has already established that the token is accepted by the
        REST API (HTTP 200).  The SDK object is constructed with ``authenticate``
        stubbed out, then its config is filled in exactly as the SDK would fill it
        on a successful access-token authentication, so every SDK call keeps
        working and no caller has to change.
        """
        from kaggle.api.kaggle_api_extended import KaggleApi

        real_authenticate = KaggleApi.authenticate
        KaggleApi.authenticate = lambda _self: None  # type: ignore[assignment]
        try:
            api = KaggleApi()
        finally:
            KaggleApi.authenticate = real_authenticate  # type: ignore[assignment]

        load_config = getattr(api, "_load_config", None)
        if callable(load_config):
            try:
                load_config()
            except BaseException:  # pragma: no cover - config is optional here
                pass
        values = getattr(api, "config_values", None)
        if not isinstance(values, dict):  # pragma: no cover - defensive
            values = {}
            api.config_values = values
        values.setdefault("token", token)
        values["token"] = token
        values.setdefault("username", "kaggle-access-token")
        values["auth_method"] = "ACCESS_TOKEN"
        try:
            api._authenticated = True
        except BaseException:  # pragma: no cover - read-only property in some SDKs
            pass
        return api

    def authenticate(self) -> Any:
        """Return an authenticated ``KaggleApi``, tolerating a flaky introspection.

        Order of operations:

        1. the SDK path (what the upstream docs recommend), retried with backoff
           because ``api.kaggle.com`` rate-limits under concurrent harvests;
        2. if the SDK still refuses, the token is re-validated against the REST
           API and the SDK client is rebuilt from that token (no introspection);
        3. if REST also refuses, raise a *clear* error naming the real problem
           instead of letting the SDK's ``exit(1)`` look like a crash.
        """
        if self.api is not None:
            return self.api

        token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
        if not token:
            raise RuntimeError(
                "KAGGLE_API_TOKEN environment variable is missing or empty. "
                "Set KAGGLE_API_TOKEN before invoking KaggleClient."
            )

        # The SDK only picks the token up when it is materialised in its own
        # credential file (a run died here with "Authentication required" while
        # KAGGLE_API_TOKEN was present in the environment).  `ensure_...` also
        # keeps the token out of the working tree — it writes to $HOME only.
        from vqcc.kaggle_auth import ensure_kaggle_credentials

        ensure_kaggle_credentials(token=token)

        # Lazy import so unit tests using mocked `api` do not trigger kaggle.__init__ auto-auth.
        from kaggle.api.kaggle_api_extended import KaggleApi

        last_error: BaseException | None = None
        for attempt in range(1, int(AUTH_RETRY_ATTEMPTS) + 1):
            try:
                api = KaggleApi()
                api.authenticate()
                self.api = api
                return api
            except BaseException as exc:  # noqa: BLE001 - SDK exits instead of raising
                last_error = exc
                if attempt >= int(AUTH_RETRY_ATTEMPTS):
                    break
                delay = min(float(AUTH_RETRY_MAX_DELAY_S), float(AUTH_RETRY_BASE_DELAY_S) * (2 ** (attempt - 1)))
                print(
                    f"::warning::kaggle SDK authentication attempt {attempt}/"
                    f"{AUTH_RETRY_ATTEMPTS} failed ({type(exc).__name__}); retrying in {delay:.0f}s"
                )
                self._sleep_fn(delay)

        status = self.rest_token_status(token)
        if status == 200:
            print(
                "::warning::kaggle SDK introspection is unavailable but the token is "
                "accepted by the REST API (HTTP 200); continuing with a REST-validated "
                "SDK client"
            )
            api = self._fallback_api_from_token(token)
            self.api = api
            return api

        if status in (401, 403):
            raise RuntimeError(
                "KAGGLE_API_TOKEN was rejected by the Kaggle API "
                f"(HTTP {status} on competitions/data/list). The Actions secret is "
                "expired or revoked: rotate the token at https://www.kaggle.com/settings/api "
                "and update the repository secret KAGGLE_API_TOKEN."
            )
        raise RuntimeError(
            "Kaggle authentication failed for both transports "
            f"(SDK: {type(last_error).__name__ if last_error else 'unknown'}, "
            f"REST status: {status}). This is a network/outage problem, not a credential "
            "format problem; re-run the workflow."
        )

    def _rest_download_competition_file(self, file_name: str, comp_dir: Path) -> dict[str, Any]:
        """Download one competition file over the raw Bearer REST surface.

        Mirrors ``api.competition_download_file(..., unzip=True)``: zip payloads
        are extracted into ``comp_dir``; anything else lands at
        ``comp_dir / file_name`` (nested names such as ``kickmix/kickmix.so``
        keep their layout).
        """
        token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
        if not token:
            raise RuntimeError(
                "KAGGLE_API_TOKEN missing; cannot REST-download competition file " + file_name
            )
        from urllib.parse import quote

        comp_dir.mkdir(parents=True, exist_ok=True)
        url = (
            f"{REST_API_BASE}/competitions/data/download/{COMPETITION_SLUG}/"
            f"{quote(file_name, safe='/')}"
        )
        self.http_session.headers.setdefault("Authorization", f"Bearer {token}")
        dest = comp_dir / file_name
        info = self._stream_download(url, dest)
        # Zip parity with the SDK's unzip=True flag.
        try:
            with dest.open("rb") as fh:
                magic = fh.read(4)
        except OSError:
            magic = b""
        if magic[:2] == b"PK":
            with zipfile.ZipFile(dest) as zf:
                zf.extractall(comp_dir)
        info["name"] = file_name
        info["local_path"] = _rel_path(dest, self.work_dir)
        return info

    def _stream_download(
        self,
        url: str,
        dest_path: Path,
        *,
        max_attempts: int = 4,
        base_delay: float = 3.0,
        max_delay: float = 30.0,
    ) -> dict[str, Any]:
        """Download via streaming GET (never HEAD), checking Content-Length and deduplicating SHA-256."""
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        def _open_stream() -> Any:
            r = self.http_session.get(url, stream=True, timeout=300)
            try:
                r.raise_for_status()
            except Exception:
                r.close()
                raise
            return r

        resp = _retry_kaggle_call(
            _open_stream,
            sleep_fn=self._sleep_fn,
            max_attempts=max_attempts,
            base_delay=base_delay,
            max_delay=max_delay,
        )

        content_length_raw = resp.headers.get("Content-Length") or resp.headers.get("content-length")
        expected_bytes = 0
        if content_length_raw is not None:
            try:
                expected_bytes = int(content_length_raw)
            except ValueError:
                expected_bytes = 0
                content_length_raw = None

        if self.max_output_file_bytes is not None and expected_bytes > self.max_output_file_bytes:
            resp.close()
            raise RuntimeError(
                f"Download skipped for {dest_path.name}: Content-Length {expected_bytes} "
                f"exceeds max_output_file_bytes {self.max_output_file_bytes}"
            )

        ok, reason = self.budget.check_available(dest_path.parent, expected_bytes)
        if not ok:
            resp.close()
            raise RuntimeError(f"Download aborted by disk/budget guard for {dest_path.name}: {reason}")

        tmp_path = dest_path.with_suffix(dest_path.suffix + ".part")
        h = hashlib.sha256()
        total_written = 0
        try:
            with tmp_path.open("wb") as f:
                for chunk in resp.iter_content(chunk_size=CHUNK_SIZE):
                    if not chunk:
                        continue
                    total_written += len(chunk)
                    if total_written > self.budget.max_source_bytes:
                        raise RuntimeError(
                            f"Stream exceeded per-source cap ({self.budget.max_source_bytes} bytes) for {dest_path.name}"
                        )
                    h.update(chunk)
                    f.write(chunk)
            # requests decodes Content-Encoding while streaming, so compare the
            # wire Content-Length only for an identity response. Never promote a
            # truncated .part file to a complete, hash-inventoried artifact.
            encoding = (resp.headers.get("Content-Encoding") or
                        resp.headers.get("content-encoding") or "identity").lower()
            if content_length_raw is not None and encoding == "identity" and expected_bytes >= 0:
                if total_written != expected_bytes:
                    raise RuntimeError(
                        f"Incomplete download for {dest_path.name}: "
                        f"expected {expected_bytes} bytes, received {total_written}"
                    )
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise
        finally:
            resp.close()

        sha = h.hexdigest()
        deduplicated = False
        existing = self._sha256_blobs.get(sha)
        if existing is not None and existing.exists():
            tmp_path.unlink(missing_ok=True)
            if dest_path.exists():
                dest_path.unlink()
            try:
                os.link(existing, dest_path)
                deduplicated = True
            except OSError:
                shutil.copy2(existing, dest_path)
                self.budget.record(total_written)
        else:
            tmp_path.replace(dest_path)
            self._sha256_blobs[sha] = dest_path
            self.budget.record(total_written)

        return {
            "size_bytes": total_written,
            "sha256": sha,
            "deduplicated": deduplicated,
            "local_path": _rel_path(dest_path, self.work_dir),
        }

    def download_competition_files(self, output_dir: Path | str = "downloads") -> list[dict[str, Any]]:
        """Download all competition files (kickmix/, verifiers/, pdf, sample_submission/)."""
        api = self.authenticate()
        out_root = Path(output_dir)
        if not out_root.is_absolute():
            out_root = self.work_dir / out_root
        comp_dir = out_root / "competition"
        comp_dir.mkdir(parents=True, exist_ok=True)

        downloaded: list[dict[str, Any]] = []
        page_token: str | None = None
        while True:
            resp = _retry_kaggle_call(
                lambda tok=page_token: api.competition_list_files(
                    COMPETITION_SLUG, page_token=tok, page_size=100
                ),
                sleep_fn=self._sleep_fn,
            )
            files = getattr(resp, "files", None) or []
            for item in files:
                file_name = getattr(item, "name", None) or getattr(item, "ref", "")
                total_bytes = int(getattr(item, "total_bytes", 0) or 0)
                if not file_name:
                    continue
                target = comp_dir / file_name
                if target.exists() and target.stat().st_size > 0:
                    actual_size = target.stat().st_size
                    downloaded.append(
                        {
                            "name": file_name,
                            "size_bytes": actual_size,
                            "local_path": _rel_path(target, self.work_dir),
                        }
                    )
                    continue
                ok, reason = self.budget.check_available(comp_dir, total_bytes)
                if not ok:
                    raise RuntimeError(f"Competition download stopped for {file_name}: {reason}")
                try:
                    _retry_kaggle_call(
                        lambda fn=file_name: api.competition_download_file(
                            COMPETITION_SLUG,
                            file_name=fn,
                            path=str(comp_dir),
                            quiet=True,
                            unzip=True,
                        ),
                        sleep_fn=self._sleep_fn,
                        **KAGGLE_DATA_RETRY,
                    )
                except Exception as exc:  # noqa: BLE001 - fall back to raw Bearer REST
                    print(
                        f"SDK download failed for {file_name} "
                        f"({type(exc).__name__}: {exc}); retrying via REST fallback"
                    )
                    self._rest_download_competition_file(file_name, comp_dir)
                actual_size = target.stat().st_size if target.exists() else total_bytes
                self.budget.record(actual_size)
                downloaded.append(
                    {
                        "name": file_name,
                        "size_bytes": actual_size,
                        "local_path": _rel_path(target, self.work_dir),
                    }
                )
            page_token = getattr(resp, "next_page_token", None) or None
            if not page_token:
                break
        return downloaded

    def download_competition_essentials(
        self,
        output_dir: Path | str = "downloads",
        names: tuple[str, ...] | None = None,
    ) -> list[dict[str, Any]]:
        """Download only the files the build + local verifiers require.

        The full competition data set is ~2.3 GB (mostly ``sample_submission/``
        which is merely a last-resort candidate fallback), while the build and
        multi-salt verifier need only ``kickmix/kickmix.so`` plus the
        ``verifiers/`` tree (which embeds the dfthcsos fcidump and fixed
        shifts). Downloading just those ~135 MB keeps builds possible under
        Kaggle API rate limits (HTTP 429) and existing files are skipped so
        progress accumulates across runs via the Actions cache.
        """
        wanted = names if names is not None else COMPETITION_ESSENTIAL_FILES
        api = self.authenticate()
        out_root = Path(output_dir)
        if not out_root.is_absolute():
            out_root = self.work_dir / out_root
        comp_dir = out_root / "competition"
        comp_dir.mkdir(parents=True, exist_ok=True)

        downloaded: list[dict[str, Any]] = []
        for file_name in wanted:
            target = comp_dir / file_name
            if target.exists() and target.stat().st_size > 0:
                downloaded.append(
                    {
                        "name": file_name,
                        "size_bytes": target.stat().st_size,
                        "local_path": _rel_path(target, self.work_dir),
                    }
                )
                continue
            try:
                _retry_kaggle_call(
                    lambda fn=file_name: api.competition_download_file(
                        COMPETITION_SLUG,
                        file_name=fn,
                        path=str(comp_dir),
                        quiet=True,
                        unzip=True,
                    ),
                    sleep_fn=self._sleep_fn,
                )
            except Exception as exc:  # noqa: BLE001 - fall back to raw Bearer REST
                print(
                    f"SDK download failed for {file_name} "
                    f"({type(exc).__name__}: {exc}); retrying via REST fallback"
                )
                self._rest_download_competition_file(file_name, comp_dir)
            actual_size = target.stat().st_size if target.exists() else 0
            self.budget.record(actual_size)
            downloaded.append(
                {
                    "name": file_name,
                    "size_bytes": actual_size,
                    "local_path": _rel_path(target, self.work_dir),
                }
            )
        return downloaded

    def _list_kernel_session_output_pages(
        self,
        owner: str,
        slug: str,
        *,
        max_attempts: int = 9,
        base_delay: float = 10.0,
        max_delay: float = 120.0,
    ) -> tuple[list[dict[str, str]], str]:
        """Paginate list_kernel_session_output across all nextPageToken pages.

        Kaggle enforces a per-account/per-minute quota on
        ``kernels.KernelsApiService/ListKernelSessionOutput`` and answers HTTP
        429 when several harvest runs overlap.  A short 4x/30s budget (the old
        default) burned through ~21s and killed the whole download, so the
        defaults here are deliberately patient: 9 attempts with exponential
        backoff capped at 120s, plus any ``Retry-After`` value the server
        sends.  Callers that only need a best-effort listing may still catch
        the exception -- ``fetch_top_kernels`` degrades per kernel instead of
        aborting the entire manifest.
        """
        """Paginate list_kernel_session_output across all nextPageToken pages."""
        api = self.authenticate()
        all_files: list[dict[str, str]] = []
        combined_log = ""
        page_token: str | None = None

        while True:
            if hasattr(api, "list_kernel_session_output_page"):
                resp = _retry_kaggle_call(
                    lambda tok=page_token: api.list_kernel_session_output_page(
                        owner, slug, page_token=tok, page_size=50
                    ),
                    sleep_fn=self._sleep_fn,
                    max_attempts=max_attempts,
                    base_delay=base_delay,
                    max_delay=max_delay,
                )
            else:
                from kagglesdk.kernels.types.kernels_api_service import ApiListKernelSessionOutputRequest

                def _sdk_list_output(tok: str | None = page_token) -> Any:
                    with api.build_kaggle_client() as kc:
                        req = ApiListKernelSessionOutputRequest()
                        req.user_name = owner
                        req.kernel_slug = slug
                        req.page_size = 50
                        if tok:
                            req.page_token = tok
                        return kc.kernels.kernels_api_client.list_kernel_session_output(req)

                resp = _retry_kaggle_call(
                    _sdk_list_output,
                    sleep_fn=self._sleep_fn,
                    max_attempts=max_attempts,
                    base_delay=base_delay,
                    max_delay=max_delay,
                )

            for item in getattr(resp, "files", None) or []:
                fname = getattr(item, "file_name", "") or ""
                url = getattr(item, "url", "") or ""
                if not fname or not url:
                    raise RuntimeError("Kaggle listed an output without a filename or a download URL")
                all_files.append({"file_name": fname, "url": url})

            if not combined_log:
                combined_log = getattr(resp, "log", "") or ""

            page_token = getattr(resp, "next_page_token", None) or None
            if not page_token:
                break

        return all_files, combined_log

    def fetch_top_kernels(
        self,
        output_dir: Path | str = "downloads",
        limit: int = 10,
        page_size: int = 40,
        inter_kernel_delay_s: float = 5.0,
        recently_updated: int = 0,
    ) -> list[dict[str, Any]]:
        """Fetch top-N competition kernels matching excludeNonAccessedDatasources=true.

        ``inter_kernel_delay_s`` spaces consecutive kernels so a single harvest
        stays under Kaggle's ListKernelSessionOutput quota; concurrent runs from
        other branches otherwise collide on HTTP 429.

        ``recently_updated`` reserves that many of the ``limit`` slots for the
        *newest* competition kernels (a second ``kernels_list`` call sorted by
        ``dateRun``) instead of filling every slot from the score ranking.  Score
        ranking alone ages out: on 2026-12-10 the ten score-tied kernels all
        shipped the same three artefacts, while a re-run published the previous
        evening claimed ``33.63185`` and was never downloaded.  Kernels already
        selected by score are skipped, so the two lists never duplicate.
        """
        api = self.authenticate()
        out_root = Path(output_dir)
        if not out_root.is_absolute():
            out_root = self.work_dir / out_root
        top_dir = out_root / "top10"
        staging_dir = out_root / "_staging_kernels"
        top_dir.mkdir(parents=True, exist_ok=True)
        staging_dir.mkdir(parents=True, exist_ok=True)

        # Never pass excludeNonAccessedDatasources=true directly (causes HTTP 400 on /api/v1/kernels/list).
        raw_kernels = _retry_kaggle_call(
            lambda: api.kernels_list(
                competition=COMPETITION_SLUG,
                sort_by="scoreDescending",
                page_size=page_size,
            ),
            sleep_fn=self._sleep_fn,
            **KAGGLE_DATA_RETRY,
        ) or []

        n_fresh = max(0, min(int(recently_updated), int(limit) - 1))
        if n_fresh:
            # Newest re-runs first. `dateRun` is the ordering Kaggle exposes for
            # "recently executed", which is what a stale score ranking misses.
            try:
                recent = _retry_kaggle_call(
                    lambda: api.kernels_list(
                        competition=COMPETITION_SLUG,
                        sort_by="dateRun",
                        page_size=page_size,
                    ),
                    sleep_fn=self._sleep_fn,
                    **KAGGLE_DATA_RETRY,
                ) or []
            except Exception as exc:  # freshness is an optimisation, never a blocker
                print(f"::warning::recent-kernel listing failed ({type(exc).__name__}: {exc}); "
                      f"falling back to the score ranking only")
                recent = []
            score_refs = {getattr(k, "ref", "") for k in raw_kernels}
            fresh = [k for k in recent if getattr(k, "ref", "") not in score_refs][:n_fresh]
            if fresh:
                # Keep `limit` total: score ranking fills the remainder.
                raw_kernels = fresh + list(raw_kernels)
                print(f"[kaggle_client] reserving {len(fresh)} slot(s) for recently run kernels: "
                      f"{[getattr(k, 'ref', '') for k in fresh]}")

        entries: list[dict[str, Any]] = []
        skipped: list[dict[str, Any]] = []
        pull_budget_left_s = _KERNEL_PULL_BUDGET_S
        try:
            for item in raw_kernels:
                if len(entries) >= limit:
                    break
                ref = _item_field(item, "ref", "kernel_ref", default="") or ""
                if not isinstance(ref, str) or not ref:
                    continue
                owner, slug = _split_ref(ref)
                probe_dir = staging_dir / _safe_slug_dir(ref)
                if probe_dir.exists():
                    shutil.rmtree(probe_dir)
                probe_dir.mkdir(parents=True, exist_ok=True)

                # Kaggle hard-rate-limits `kernels_pull` (HTTP 429) when many
                # workflows harvest at once. Retry patiently with a growing
                # backoff, and record/degrade instead of aborting the whole
                # harvest when one kernel stays unavailable.
                if pull_budget_left_s <= 0:
                    skipped.append(
                        {
                            "ref": ref,
                            "reason": "pull_retry_budget_exhausted",
                            "error": (
                                f"per-run retry budget of {_KERNEL_PULL_BUDGET_S:.0f}s spent on HTTP 429; "
                                "not attempted"
                            ),
                        }
                    )
                    continue
                pull_t0 = time.monotonic()
                try:
                    _retry_kaggle_call(
                        lambda r=ref, p=str(probe_dir): api.kernels_pull(r, path=p, metadata=True, quiet=True),
                        sleep_fn=self._sleep_fn,
                        max_attempts=int(_KERNEL_PULL_ATTEMPTS),
                        base_delay=float(_KERNEL_PULL_BASE_DELAY_S),
                        max_delay=float(_KERNEL_PULL_MAX_DELAY_S),
                    )
                except Exception as exc:
                    skipped.append(
                        {
                            "ref": ref,
                            "reason": "kernels_pull_failed",
                            "error": f"{type(exc).__name__}: {exc}"[:400],
                        }
                    )
                    print(f"::warning::skipping kernel {ref}: {type(exc).__name__}: {exc}")
                    shutil.rmtree(probe_dir, ignore_errors=True)
                    continue
                finally:
                    pull_budget_left_s -= (time.monotonic() - pull_t0)
                meta_file = probe_dir / "kernel-metadata.json"
                if not meta_file.exists():
                    skipped.append({"ref": ref, "reason": "missing_kernel_metadata"})
                    continue
                meta = json.loads(meta_file.read_text(encoding="utf-8"))
                comp_sources = list(meta.get("competition_sources") or [])
                if COMPETITION_SLUG not in comp_sources:
                    continue

                rank = len(entries) + 1
                entry_dir = top_dir / f"{rank:02d}_{_safe_slug_dir(ref)}"
                if entry_dir.exists():
                    shutil.rmtree(entry_dir)
                shutil.move(str(probe_dir), str(entry_dir))

                code_file = meta.get("code_file") or f"{slug}.ipynb"
                notebook_path = entry_dir / code_file
                if not notebook_path.exists():
                    candidates_nb = sorted(
                        [p for p in entry_dir.iterdir() if p.is_file() and p.suffix in {".ipynb", ".py", ".R", ".jl"}]
                    )
                    notebook_path = candidates_nb[0] if candidates_nb else entry_dir / f"{slug}.ipynb"

                output_files_raw: list[dict[str, str]] = []
                log_text = ""
                output_error: str | None = None
                try:
                    output_files_raw, log_text = self._list_kernel_session_output_pages(owner, slug)
                except Exception as exc:  # e.g. persistent HTTP 429 across the retry budget
                    # Never let one kernel's rate limit discard the whole harvest:
                    # the notebook + metadata are already on disk and the entry
                    # stays in the manifest with an explicit error marker.
                    output_error = str(exc)
                    print(f"[kaggle_client] warning: output listing failed for {ref}: {exc}")
                log_path: Path | None = None
                if log_text:
                    log_path = entry_dir / f"{slug}.log"
                    log_path.write_text(log_text, encoding="utf-8")

                out_sub_dir = entry_dir / "output"
                out_sub_dir.mkdir(parents=True, exist_ok=True)
                downloaded_outputs: list[dict[str, Any]] = []
                for out_item in output_files_raw:
                    rel_name = posixpath.normpath(out_item["file_name"].replace("\\", "/")).lstrip("/")
                    if rel_name.startswith("..") or "/../" in f"/{rel_name}":
                        continue
                    dest = (out_sub_dir / rel_name).resolve()
                    if not str(dest).startswith(str(out_sub_dir.resolve())):
                        continue
                    try:
                        info = self._stream_download(out_item["url"], dest)
                        info["name"] = rel_name
                    except Exception as exc:
                        downloaded_outputs.append(
                            {
                                "name": rel_name,
                                "size_bytes": 0,
                                "sha256": None,
                                "local_path": None,
                                "error": str(exc),
                            }
                        )
                        continue

                    if dest.suffix.lower() == ".zip" and dest.name.lower() == "submission.zip":
                        zip_sha = info.get("sha256")
                        if info.get("deduplicated") or (zip_sha and zip_sha in self._unpacked_zip_shas):
                            info["unpack_status"] = "skipped_duplicate"
                        else:
                            try:
                                _safe_unpack_zip(
                                    dest,
                                    out_sub_dir / "_unpacked" / dest.stem,
                                    budget=self.budget,
                                    sha256_blobs=self._sha256_blobs,
                                )
                                if zip_sha:
                                    self._unpacked_zip_shas.add(zip_sha)
                                info["unpack_status"] = "unpacked"
                            except Exception as exc:
                                info["unpack_status"] = "error"
                                info["unpack_error"] = str(exc)

                    downloaded_outputs.append(info)

                output_status = "ok" if (downloaded_outputs or log_text) else "empty_output"
                if any(item.get("error") for item in downloaded_outputs):
                    output_status = "partial_output"
                if output_error is not None:
                    output_status = "listing_error"
                nb_text = _read_notebook_text(notebook_path if notebook_path.exists() else None)
                title = _item_field(item, "title", default=None) or meta.get("title") or ref
                last_run = _item_field(item, "last_run_time", "lastRunTime", default=None)
                if isinstance(last_run, datetime):
                    last_run_str = last_run.astimezone(timezone.utc).isoformat()
                elif last_run is not None:
                    last_run_str = str(last_run)
                else:
                    last_run_str = None

                claimed_score = _extract_claimed_score(title, nb_text, log_text)
                extracted_candidates = _discover_candidates(out_sub_dir, self.work_dir)

                entries.append(
                    {
                        "rank": rank,
                        "ref": ref,
                        "title": title,
                        "author": _item_field(item, "author", "author_user_name", default=owner) or owner,
                        "last_run_time": last_run_str,
                        "total_votes": int(_item_field(item, "total_votes", "totalVotes", default=0) or 0),
                        "claimed_score": claimed_score,
                        "output_status": output_status,
                        "output_error": output_error,
                        "notebook_path": _rel_path(notebook_path, self.work_dir) if notebook_path.exists() else None,
                        "metadata_path": _rel_path(entry_dir / "kernel-metadata.json", self.work_dir),
                        "log_path": _rel_path(log_path, self.work_dir) if log_path else None,
                        "output_files": downloaded_outputs,
                        "output_files_listed": len(output_files_raw),
                        "output_files_failed": sum(bool(f.get("error")) for f in downloaded_outputs),
                        "data_sources": {
                            "competition": comp_sources,
                            "datasets": list(meta.get("dataset_sources") or []),
                            "kernels": list(meta.get("kernel_sources") or []),
                            "models": list(meta.get("model_sources") or []),
                        },
                        "extracted_candidates": extracted_candidates,
                    }
                )
                if inter_kernel_delay_s > 0 and len(entries) < limit:
                    self._sleep_fn(float(inter_kernel_delay_s))
        finally:
            if staging_dir.exists():
                shutil.rmtree(staging_dir, ignore_errors=True)

        self.last_skipped_kernels = skipped
        return entries

    def download_auxiliary_sources(
        self,
        entries: list[dict[str, Any]],
        output_dir: Path | str = "downloads",
        max_aux_seconds: float = 180.0,
        max_aux_kernels: int = 12,
        max_aux_datasets: int = 12,
        aux_spacing_s: float = 0.2,
    ) -> dict[str, Any]:
        """Download unique dataset_sources and depth-1 kernel_sources within budget guards."""
        api = self.authenticate()
        aux_t0 = time.monotonic()
        out_root = Path(output_dir)
        if not out_root.is_absolute():
            out_root = self.work_dir / out_root

        unique_datasets: list[str] = []
        unique_kernels: list[str] = []
        seen_ds: set[str] = set()
        seen_ks: set[str] = set()
        top_refs = {e["ref"] for e in entries}

        for entry in entries:
            ds = entry.get("data_sources", {})
            for d in ds.get("datasets", []) or []:
                if d and d not in seen_ds:
                    seen_ds.add(d)
                    unique_datasets.append(d)
            for k in ds.get("kernels", []) or []:
                if k and k not in seen_ks and k not in top_refs:
                    seen_ks.add(k)
                    unique_kernels.append(k)

        made_api_call = False

        def _budget_exceeded() -> bool:
            return (time.monotonic() - aux_t0) >= max_aux_seconds

        def _space() -> None:
            nonlocal made_api_call
            if made_api_call and aux_spacing_s > 0 and not _budget_exceeded():
                self._sleep_fn(aux_spacing_s)
            made_api_call = True

        ds_results: list[dict[str, Any]] = []
        for ds_idx, ds_ref in enumerate(unique_datasets):
            if ds_idx >= max_aux_datasets:
                ds_results.append(
                    {
                        "ref": ds_ref,
                        "status": "skipped_limit",
                        "reason": f"exceeded max_aux_datasets={max_aux_datasets}",
                    }
                )
                continue
            if _budget_exceeded():
                ds_results.append(
                    {
                        "ref": ds_ref,
                        "status": "skipped_time_budget",
                        "reason": f"exceeded max_aux_seconds={max_aux_seconds}",
                    }
                )
                continue

            ds_dir = out_root / "datasets" / _safe_slug_dir(ds_ref)
            try:
                files_list: list[tuple[str, int]] = []
                total_ds_bytes = 0
                page_token: str | None = None
                timed_out = False
                while True:
                    if _budget_exceeded():
                        timed_out = True
                        break
                    _space()
                    resp = _retry_kaggle_call(
                        lambda dr=ds_ref, tok=page_token: api.dataset_list_files(dr, page_token=tok, page_size=100),
                        sleep_fn=self._sleep_fn,
                        max_attempts=2,
                        base_delay=2.0,
                        max_delay=10.0,
                    )
                    for f in getattr(resp, "files", None) or []:
                        fname = getattr(f, "name", "") or ""
                        fbytes = int(getattr(f, "total_bytes", 0) or 0)
                        if fname:
                            files_list.append((fname, fbytes))
                            total_ds_bytes += fbytes
                    page_token = getattr(resp, "next_page_token", None) or None
                    if not page_token:
                        break

                if timed_out:
                    ds_results.append(
                        {
                            "ref": ds_ref,
                            "status": "skipped_time_budget",
                            "reason": f"exceeded max_aux_seconds={max_aux_seconds}",
                        }
                    )
                    continue

                ok, reason = self.budget.check_available(ds_dir, total_ds_bytes)
                if not ok:
                    ds_results.append({"ref": ds_ref, "status": "skipped_budget", "reason": reason, "total_bytes": total_ds_bytes})
                    continue

                ds_dir.mkdir(parents=True, exist_ok=True)
                downloaded_files: list[str] = []
                for fname, fbytes in files_list:
                    if _budget_exceeded():
                        timed_out = True
                        break
                    _space()
                    _retry_kaggle_call(
                        lambda dr=ds_ref, fn=fname, dp=str(ds_dir): api.dataset_download_file(
                            dr, file_name=fn, path=dp, quiet=True, unzip=True
                        ),
                        sleep_fn=self._sleep_fn,
                        max_attempts=2,
                        base_delay=2.0,
                        max_delay=10.0,
                    )
                    target = ds_dir / fname
                    actual = target.stat().st_size if target.exists() else fbytes
                    self.budget.record(actual)
                    downloaded_files.append(_rel_path(target, self.work_dir))

                if timed_out:
                    ds_results.append(
                        {
                            "ref": ds_ref,
                            "status": "skipped_time_budget",
                            "reason": f"exceeded max_aux_seconds={max_aux_seconds}",
                            "total_bytes": total_ds_bytes,
                            "files": downloaded_files,
                        }
                    )
                else:
                    ds_results.append(
                        {
                            "ref": ds_ref,
                            "status": "ok",
                            "total_bytes": total_ds_bytes,
                            "files": downloaded_files,
                        }
                    )
            except Exception as exc:
                ds_results.append({"ref": ds_ref, "status": "error", "error": str(exc)})

        ks_results: list[dict[str, Any]] = []
        for ks_idx, ks_ref in enumerate(unique_kernels):
            if ks_idx >= max_aux_kernels:
                ks_results.append(
                    {
                        "ref": ks_ref,
                        "status": "skipped_limit",
                        "reason": f"exceeded max_aux_kernels={max_aux_kernels}",
                    }
                )
                continue
            if _budget_exceeded():
                ks_results.append(
                    {
                        "ref": ks_ref,
                        "status": "skipped_time_budget",
                        "reason": f"exceeded max_aux_seconds={max_aux_seconds}",
                    }
                )
                continue

            ks_dir = out_root / "aux_kernels" / _safe_slug_dir(ks_ref)
            ok, reason = self.budget.check_available(ks_dir, 0)
            if not ok:
                ks_results.append({"ref": ks_ref, "status": "skipped_budget", "reason": reason})
                continue
            try:
                ks_dir.mkdir(parents=True, exist_ok=True)
                _space()
                _retry_kaggle_call(
                    lambda kr=ks_ref, kp=str(ks_dir): api.kernels_pull(kr, path=kp, metadata=True, quiet=True),
                    sleep_fn=self._sleep_fn,
                    max_attempts=2,
                    base_delay=2.0,
                    max_delay=10.0,
                )
                if _budget_exceeded():
                    ks_results.append(
                        {
                            "ref": ks_ref,
                            "status": "skipped_time_budget",
                            "reason": f"exceeded max_aux_seconds={max_aux_seconds}",
                            "dir": _rel_path(ks_dir, self.work_dir),
                        }
                    )
                    continue

                owner, slug = _split_ref(ks_ref)
                _space()
                out_files, log_text = self._list_kernel_session_output_pages(
                    owner,
                    slug,
                    max_attempts=2,
                    base_delay=2.0,
                    max_delay=10.0,
                )
                if log_text:
                    (ks_dir / f"{slug}.log").write_text(log_text, encoding="utf-8")
                ks_out_dir = ks_dir / "output"
                downloaded_ks_files: list[dict[str, Any]] = []
                timed_out = False
                for out_item in out_files:
                    if _budget_exceeded():
                        timed_out = True
                        break
                    rel_name = posixpath.normpath(out_item["file_name"].replace("\\", "/")).lstrip("/")
                    if rel_name.startswith("..") or "/../" in f"/{rel_name}":
                        continue
                    dest = (ks_out_dir / rel_name).resolve()
                    if not str(dest).startswith(str(ks_out_dir.resolve())):
                        continue
                    _space()
                    info = self._stream_download(
                        out_item["url"],
                        dest,
                        max_attempts=2,
                        base_delay=2.0,
                        max_delay=10.0,
                    )
                    info["name"] = rel_name
                    downloaded_ks_files.append(info)

                if timed_out:
                    ks_results.append(
                        {
                            "ref": ks_ref,
                            "status": "skipped_time_budget",
                            "reason": f"exceeded max_aux_seconds={max_aux_seconds}",
                            "file_count": len(downloaded_ks_files),
                            "dir": _rel_path(ks_dir, self.work_dir),
                        }
                    )
                else:
                    ks_results.append(
                        {
                            "ref": ks_ref,
                            "status": "ok",
                            "file_count": len(downloaded_ks_files),
                            "dir": _rel_path(ks_dir, self.work_dir),
                        }
                    )
            except Exception as exc:
                ks_results.append({"ref": ks_ref, "status": "error", "error": str(exc)})

        return {"datasets": ds_results, "kernels": ks_results}

    def run_download(
        self,
        output_dir: Path | str = "downloads",
        manifest_path: Path | str = "analysis/top10_manifest.json",
        limit: int = 10,
        download_competition: bool = True,
        download_aux_sources: bool = True,
        aux_max_seconds: float | None = None,
        aux_max_kernels: int | None = None,
        aux_max_datasets: int | None = None,
        recently_updated: int = 0,
    ) -> dict[str, Any]:
        """Execute full R1 download pipeline and emit analysis/top10_manifest.json."""
        comp_files: list[dict[str, Any]] = []
        if download_competition:
            comp_files = self.download_competition_files(output_dir=output_dir)

        entries = self.fetch_top_kernels(
            output_dir=output_dir, limit=limit, recently_updated=recently_updated
        )
        aux_sources: dict[str, Any] = {"datasets": [], "kernels": []}
        if download_aux_sources:
            aux_kwargs: dict[str, Any] = {}
            if aux_max_seconds is not None:
                aux_kwargs["max_aux_seconds"] = float(aux_max_seconds)
            if aux_max_kernels is not None:
                aux_kwargs["max_aux_kernels"] = int(aux_max_kernels)
            if aux_max_datasets is not None:
                aux_kwargs["max_aux_datasets"] = int(aux_max_datasets)
            aux_sources = self.download_auxiliary_sources(entries, output_dir=output_dir, **aux_kwargs)

        manifest = {
            "competition": COMPETITION_SLUG,
            "competition_id": COMPETITION_ID,
            "query": {
                "sortBy": "scoreDescending",
                "excludeNonAccessedDatasources": True,
                "limit": limit,
                "recentlyUpdatedSlots": int(recently_updated),
            },
            "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
            "downloaded_bytes": self.budget.downloaded_bytes,
            "competition_files": comp_files,
            "auxiliary_sources": aux_sources,
            "skipped_kernels": self.last_skipped_kernels,
            "entries": entries,
        }

        m_path = Path(manifest_path)
        if not m_path.is_absolute():
            m_path = self.work_dir / m_path
        m_path.parent.mkdir(parents=True, exist_ok=True)
        m_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return manifest


def prepare_bundle_dir(
    work_dir: Path | str,
    manifest_path: Path | str,
    bundle_dir: Path | str,
    max_bytes: int = DEFAULT_BUNDLE_MAX_BYTES,
) -> dict[str, Any]:
    """Build a bounded, lossless-as-possible top-10 evidence bundle.

    The raw Actions download can be several GB because every ``submission.zip``
    is also unpacked.  GitHub's artifact quota is much smaller.  Compressed
    archives are therefore preserved *instead of* their redundant unpacked
    members.  The returned audit maps every top-10 file either to a bundled
    file, a deduplicated blob, or a member of a preserved archive; anything not
    represented is listed explicitly in ``uncovered_top10_files``.

    Notebooks, metadata, logs, receipts, competition essentials and referenced
    auxiliary sources retain the priority policy of the original bundler.
    """
    root = Path(work_dir).resolve()
    m_path = Path(manifest_path)
    if not m_path.is_absolute():
        m_path = root / m_path
    b_dir = Path(bundle_dir)
    if not b_dir.is_absolute():
        b_dir = root / b_dir

    if b_dir.exists():
        shutil.rmtree(b_dir)
    b_dir.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    downloads_root = root / "downloads"
    top10_root = downloads_root / "top10"
    comp_root = downloads_root / "competition"
    kickmix_dir = comp_root / "kickmix"
    verifiers_dir = comp_root / "verifiers"
    sample_dir = comp_root / "sample_submission"
    auxiliary_roots = (downloads_root / "datasets", downloads_root / "kernels")
    if not any(
        path.is_dir()
        for path in (top10_root, kickmix_dir, verifiers_dir, sample_dir, *auxiliary_roots)
    ):
        return {
            "copied_files": 0,
            "total_bytes": 0,
            "skipped_files": 0,
            "top10_file_count": 0,
            "covered_top10_file_count": 0,
            "uncovered_top10_files": [],
            "coverage_complete": True,
            "preserved_archives": [],
        }

    top10_files = sorted(p for p in top10_root.rglob("*") if p.is_file()) if top10_root.exists() else []
    representations: dict[Path, str] = {}
    preserved_archives: list[dict[str, Any]] = []
    preserved_archive_by_source: dict[Path, Path] = {}
    archive_sources = [p for p in top10_files if p.suffix.lower() == ".zip"]
    archive_source_set = set(archive_sources)
    total_bytes = 0
    copied_files = 0
    skipped_files = 0

    def _copy(source: Path, destination: Path) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)

    # Preserve compressed outputs first.  A single 150 MB submission.zip is a
    # much better artifact citizen than its ~1 GB unpacked dqi.kmb member.
    seen_archive_hashes: dict[str, Path] = {}
    for source in sorted(archive_sources, key=lambda p: (p.stat().st_size, str(p))):
        rel = source.relative_to(root)
        destination = b_dir / rel
        sha = _sha256_file(source)
        duplicate = seen_archive_hashes.get(sha)
        if duplicate is not None:
            preserved_archive_by_source[source] = duplicate
            representations[source] = f"deduplicated_archive:{duplicate.relative_to(b_dir).as_posix()}"
            skipped_files += 1
            continue
        size = source.stat().st_size
        if total_bytes + size > max_bytes:
            skipped_files += 1
            continue
        try:
            _copy(source, destination)
        except OSError:
            skipped_files += 1
            continue
        seen_archive_hashes[sha] = destination
        preserved_archive_by_source[source] = destination
        representations[source] = f"archive:{destination.relative_to(b_dir).as_posix()}"
        total_bytes += size
        copied_files += 1
        members: list[dict[str, Any]] = []
        try:
            with zipfile.ZipFile(destination) as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    name = posixpath.normpath(info.filename.replace("\\", "/")).lstrip("/")
                    if not name or name.startswith("../") or "/../" in f"/{name}":
                        continue
                    members.append({"name": name, "size_bytes": info.file_size})
        except (OSError, zipfile.BadZipFile):
            # Keep the bytes anyway: the download audit records corrupt archives.
            pass
        preserved_archives.append(
            {
                "source": rel.as_posix(),
                "bundle_path": destination.relative_to(b_dir).as_posix(),
                "sha256": sha,
                "size_bytes": size,
                "members": members,
            }
        )

    def _covered_archive_member(source: Path) -> tuple[Path, str, int] | None:
        """Return this entry's preserved ZIP member for an unpacked file."""
        try:
            parts = source.relative_to(top10_root).parts
        except ValueError:
            return None
        try:
            idx = parts.index("_unpacked")
        except ValueError:
            return None
        if idx + 2 >= len(parts):
            return None
        archive_source = top10_root.joinpath(*parts[:idx]) / "submission.zip"
        archive_path = preserved_archive_by_source.get(archive_source)
        if archive_path is None:
            return None
        member = posixpath.join(*parts[idx + 2 :])
        try:
            with zipfile.ZipFile(archive_path) as zf:
                info = zf.getinfo(member)
        except (OSError, KeyError, zipfile.BadZipFile):
            return None
        if source.stat().st_size != info.file_size:
            return None
        return archive_path, info.filename, info.file_size

    candidates: list[tuple[int, int, Path, Path]] = []

    def add_candidate(priority: int, source: Path) -> None:
        """Add only workspace-contained regular files; never follow a path outside root."""
        try:
            resolved = source.resolve(strict=True)
            rel = resolved.relative_to(root)
        except (OSError, ValueError):
            return
        if not resolved.is_file():
            return
        candidates.append((priority, resolved.stat().st_size, resolved, b_dir / rel))

    for p in top10_files:
        if p in archive_source_set:
            continue
        covered = _covered_archive_member(p)
        if covered is not None:
            archive_path, original_name, _ = covered
            representations[p] = (
                f"archive_member:{archive_path.relative_to(b_dir).as_posix()}!{original_name}"
            )
            continue
        rel = _rel_path(p, root)
        lname = p.name.lower()
        if p.suffix.lower() in {".ipynb", ".py", ".json", ".log", ".md", ".txt"}:
            prio = 0
        elif lname.startswith("invsqrt") or "dfthcsos" in rel.lower() or lname.startswith("angle_k_") or lname == "submission.npz":
            prio = 1
        elif lname.startswith("dqi") and lname.endswith(".kmb"):
            prio = 3
        else:
            prio = 2
        add_candidate(prio, p)

    for comp_sub, priority in (
        (kickmix_dir, 1),
        (verifiers_dir, 1),
        (sample_dir, 3),
    ):
        if comp_sub.is_dir():
            for p in sorted(comp_sub.rglob("*")):
                if p.is_file():
                    add_candidate(priority, p)

    for source_root in auxiliary_roots:
        if not source_root.is_dir():
            continue
        for p in sorted(source_root.rglob("*")):
            if not p.is_file():
                continue
            suffix = p.suffix.lower()
            priority = 0 if suffix in {".ipynb", ".py", ".r", ".jl", ".json", ".log", ".md", ".txt", ".yaml", ".yml"} else 2
            add_candidate(priority, p)

    seen_dests: set[Path] = set()
    seen_hashes: dict[str, Path] = {}
    comp_root_resolved = comp_root.resolve()
    candidates.sort(key=lambda item: (item[0], item[1], str(item[2])))
    for _prio, size, src, dst in candidates:
        if dst in seen_dests:
            continue
        seen_dests.add(dst)
        sha = _sha256_file(src)
        is_dfthcsos_member = (
            src.parent.name.lower() == "dfthcsos"
            or (src.parent / "submission.npz").is_file()
        )
        src_resolved = src.resolve()
        is_competition_member = str(src_resolved).startswith(str(comp_root_resolved) + os.sep)
        existing_dst = seen_hashes.get(sha)
        if existing_dst is not None and not (is_dfthcsos_member or is_competition_member):
            skipped_files += 1
            if src in representations or top10_root in src.parents:
                representations[src] = f"deduplicated:{existing_dst.relative_to(b_dir).as_posix()}"
            continue
        if total_bytes + size > max_bytes:
            skipped_files += 1
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        if existing_dst is not None and existing_dst.exists():
            try:
                os.link(existing_dst, dst)
            except OSError:
                shutil.copy2(src, dst)
        else:
            shutil.copy2(src, dst)
            seen_hashes[sha] = dst
        total_bytes += size
        copied_files += 1
        if src in representations or top10_root in src.parents:
            representations[src] = f"file:{dst.relative_to(b_dir).as_posix()}"

    uncovered = sorted(
        p.relative_to(root).as_posix()
        for p in top10_files
        if p not in representations
    )
    stats = {
        "copied_files": copied_files,
        "skipped_files": skipped_files,
        "total_bytes": total_bytes,
        "top10_file_count": len(top10_files),
        "covered_top10_file_count": len(top10_files) - len(uncovered),
        "uncovered_top10_files": uncovered,
        "coverage_complete": not uncovered,
        "preserved_archives": preserved_archives,
    }
    (b_dir / "_bundle_report.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    return stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="VQCC Kaggle Top-10 downloader")
    parser.add_argument("--work-dir", default=".", help="Repository root directory")
    parser.add_argument("--output-dir", default="downloads", help="Download target directory")
    parser.add_argument("--manifest", default="analysis/top10_manifest.json", help="Output manifest JSON path")
    parser.add_argument("--limit", type=int, default=10, help="Number of top kernels to download")
    parser.add_argument("--page-size", type=int, default=40, help="Kaggle kernels_list page size")
    parser.add_argument(
        "--recently-updated",
        type=int,
        default=0,
        help=(
            "Reserve this many of the --limit slots for the newest competition kernels "
            "(sortBy=dateRun) so freshly re-run notebooks are not aged out by the "
            "score ranking. 0 preserves the pure score ranking."
        ),
    )
    parser.add_argument("--skip-competition", action="store_true", help="Skip competition file downloads")
    parser.add_argument("--skip-aux-sources", action="store_true", help="Skip dataset/kernel auxiliary sources")
    parser.add_argument("--prepare-bundle-dir", default=None, help="If set, build <450 MB top10-bundle directory")
    parser.add_argument("--bundle-max-mb", type=int, default=440, help="Max bundle size in MiB")
    parser.add_argument(
        "--max-output-mb",
        type=int,
        default=None,
        help="Optional per-file Content-Length cap in MiB (useful for fast local smoke tests)",
    )
    parser.add_argument("--max-aux-seconds", type=float, default=180.0, help="Wall-clock cap for auxiliary downloads")
    parser.add_argument("--max-aux-kernels", type=int, default=12, help="Max auxiliary kernels to process")
    parser.add_argument("--max-aux-datasets", type=int, default=12, help="Max auxiliary datasets to process")
    args = parser.parse_args(argv)

    if args.prepare_bundle_dir:
        stats = prepare_bundle_dir(
            work_dir=args.work_dir,
            manifest_path=args.manifest,
            bundle_dir=args.prepare_bundle_dir,
            max_bytes=args.bundle_max_mb * 1024 * 1024,
        )
        print(json.dumps(stats))
        return 0

    max_out_bytes = args.max_output_mb * 1024 * 1024 if args.max_output_mb is not None else None
    client = KaggleClient(work_dir=args.work_dir, max_output_file_bytes=max_out_bytes)
    manifest = client.run_download(
        output_dir=args.output_dir,
        manifest_path=args.manifest,
        limit=args.limit,
        download_competition=not args.skip_competition,
        download_aux_sources=not args.skip_aux_sources,
        aux_max_seconds=args.max_aux_seconds,
        aux_max_kernels=args.max_aux_kernels,
        aux_max_datasets=args.max_aux_datasets,
        recently_updated=args.recently_updated,
    )
    print(f"Downloaded {len(manifest['entries'])} top kernels into {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
