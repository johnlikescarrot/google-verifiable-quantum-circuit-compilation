"""Best-submission guard, Kaggle submission client, and quota protector."""

from __future__ import annotations

import argparse
import base64
import contextlib
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import time
from typing import Any, Callable, Protocol, Sequence, TypeVar

try:
    import vqcc as _vqcc
except ImportError:  # pragma: no cover - fallback when package metadata is not yet installed
    _vqcc = None

COMPETITION_SLUG: str = getattr(
    _vqcc, "COMPETITION_SLUG", "google-verifiable-quantum-circuit-compilation"
)
TARGET_GM_SCORE: float = float(getattr(_vqcc, "TARGET_GM_SCORE", 35.60678))
MAX_DAILY_SUBMISSIONS: int = int(getattr(_vqcc, "MAX_DAILY_SUBMISSIONS", 5))
MIN_SUBMISSION_DELTA: float = float(getattr(_vqcc, "MIN_SUBMISSION_DELTA", 0.005))
DEFAULT_RESERVE_SLOTS: int = 2
DEFAULT_POLL_TIMEOUT_S: float = 2400.0
DEFAULT_POLL_INTERVAL_S: float = 5.0
DEFAULT_MAX_POLL_INTERVAL_S: float = 30.0
KAGGLE_API_BASE_URL = "https://www.kaggle.com/api/v1"


class SubmissionGuardError(RuntimeError):
    """Base error for submission guard and Kaggle submission failures."""


class MissingTokenError(SubmissionGuardError):
    """Raised when KAGGLE_API_TOKEN is missing."""


class SubmissionFailedError(SubmissionGuardError):
    """Raised when Kaggle marks a submission as ERROR."""


class SubmissionMissingFromHistoryError(SubmissionGuardError):
    """Raised when a submitted archive does not appear in Kaggle history."""


class SubmissionTimeoutError(SubmissionGuardError):
    """Raised when polling for submission completion exceeds timeout."""


_RETRYABLE_HTTP_STATUSES = frozenset({429, 500, 502, 503, 504})
_T = TypeVar("_T")


class _RetryableTransportError(SubmissionGuardError):
    """Internal marker for transient HTTP 429/5xx transport failures."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.retry_after = retry_after


def _extract_retry_after_from_headers(headers: Any) -> float | None:
    if not headers or not hasattr(headers, "get"):
        return None
    raw = headers.get("Retry-After") or headers.get("retry-after")
    if raw is None:
        return None
    try:
        val = float(str(raw).strip())
        return val if val > 0 else None
    except ValueError:
        return None


def _extract_exc_status_and_retry_after(
    exc: Exception,
) -> tuple[int | None, float | None]:
    if isinstance(exc, _RetryableTransportError):
        return exc.status_code, exc.retry_after
    resp = getattr(exc, "response", None)
    for obj in (resp, exc):
        if obj is None:
            continue
        code = getattr(obj, "status_code", None)
        if code is None:
            code = getattr(obj, "status", None)
        if isinstance(code, int):
            retry_after = _extract_retry_after_from_headers(
                getattr(obj, "headers", None)
            )
            return code, retry_after
    return None, None


def _is_retryable_submission_error(exc: Exception, secret: str | None) -> bool:
    if isinstance(exc, _RetryableTransportError):
        return True
    if exc.__class__.__name__ in {
        "ConnectionError",
        "Timeout",
        "ConnectTimeout",
        "ReadTimeout",
    } or isinstance(exc, TimeoutError):
        return True
    status_code, _ = _extract_exc_status_and_retry_after(exc)
    if status_code in _RETRYABLE_HTTP_STATUSES:
        return True
    msg = _redact_secret(str(exc), secret).lower()
    if "too many requests" in msg or "rate limit" in msg:
        return True
    if re.search(r"\b(?:429|500|502|503|504)\b", msg):
        return True
    return False


def _redact_secret(text: str, secret: str | None) -> str:
    if not secret:
        return text
    return text.replace(secret, "[REDACTED]")


def _utc_now(now_fn: Callable[[], datetime] | None = None) -> datetime:
    dt = now_fn() if now_fn is not None else datetime.now(timezone.utc)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _format_utc_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_utc_datetime(value: Any) -> datetime | None:
    """Parse Kaggle timestamp strings or datetimes into UTC datetime."""
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    if not isinstance(value, str):
        return None
    raw = value.strip()
    if not raw:
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    for candidate in (raw, raw.replace(" ", "T")):
        try:
            dt = datetime.fromisoformat(candidate)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except ValueError:
            continue
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def parse_optional_float(value: Any) -> float | None:
    """Parse finite numeric score strings safely (rejects NaN and Inf)."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        fval = float(value)
        return fval if math.isfinite(fval) else None
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped or stripped.lower() in {
            "none",
            "null",
            "nan",
            "inf",
            "-inf",
            "+inf",
            "infinity",
            "-infinity",
            "+infinity",
            "n/a",
            "-",
        }:
            return None
        try:
            fval = float(stripped)
            return fval if math.isfinite(fval) else None
        except ValueError:
            return None
    return None


def normalize_status(status: Any) -> str:
    """Normalize Kaggle SubmissionStatus enum or string to uppercase name."""
    if status is None:
        return "UNKNOWN"
    raw = getattr(status, "name", None) or str(status)
    raw = raw.strip()
    if "." in raw:
        raw = raw.split(".")[-1]
    return raw.upper() or "UNKNOWN"


def compute_file_sha256(path: Path) -> str:
    """Compute hex SHA-256 of a file in streaming chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class KaggleSubmissionRecord:
    """Normalized representation of a Kaggle competition submission."""

    ref: int | None
    status: str
    public_score: float | None
    private_score: float | None
    date_utc: datetime | None
    description: str
    error_description: str | None = None
    file_name: str | None = None

    @classmethod
    def from_raw(cls, item: Any) -> "KaggleSubmissionRecord":
        if isinstance(item, cls):
            return item
        if isinstance(item, dict):
            getter = item.get
        else:
            getter = lambda key, default=None: getattr(item, key, default)

        raw_ref = getter("ref")
        try:
            ref = int(raw_ref) if raw_ref is not None and str(raw_ref).strip() else None
        except (TypeError, ValueError):
            ref = None

        status = normalize_status(getter("status"))
        public_score = parse_optional_float(
            getter("publicScore", getter("public_score"))
        )
        private_score = parse_optional_float(
            getter("privateScore", getter("private_score"))
        )
        date_utc = parse_utc_datetime(getter("date", getter("submitted_at")))
        description = str(getter("description") or "")
        err_raw = getter("errorDescription", getter("error_description"))
        error_description = str(err_raw) if err_raw else None
        file_raw = getter("fileName", getter("file_name"))
        file_name = str(file_raw) if file_raw else None

        return cls(
            ref=ref,
            status=status,
            public_score=public_score,
            private_score=private_score,
            date_utc=date_utc,
            description=description,
            error_description=error_description,
            file_name=file_name,
        )


@dataclass(frozen=True)
class SubmitReceipt:
    """Receipt returned after initiating a Kaggle submission."""

    ref: int | None
    transport: str
    raw_message: str = ""


class SubmissionClient(Protocol):
    """Protocol for Kaggle submission operations (facilitates clean unit mocking)."""

    def list_submissions(self, competition: str) -> list[KaggleSubmissionRecord]: ...

    def submit_file(
        self, file_path: Path, message: str, competition: str
    ) -> SubmitReceipt: ...


class KaggleSubmissionClient:
    """Kaggle submission client authenticating solely via KAGGLE_API_TOKEN.

    Tries `kaggle.api.KaggleApi` first, then falls back to `kagglesdk.KaggleClient`
    and direct `Authorization: Bearer` resumable upload REST calls if `KaggleApi`
    fails when `KAGGLE_USERNAME` is not set.
    """

    def __init__(
        self,
        token: str | None = None,
        base_url: str = KAGGLE_API_BASE_URL,
        timeout_s: float = 120.0,
        sleep_fn: Callable[[float], None] = time.sleep,
        max_retries: int = 6,
        retry_base_delay_s: float = 5.0,
        retry_max_delay_s: float = 90.0,
    ) -> None:
        resolved = token if token is not None else os.environ.get("KAGGLE_API_TOKEN", "")
        resolved = resolved.strip()
        if not resolved:
            raise MissingTokenError(
                "KAGGLE_API_TOKEN environment variable is required and must be non-empty."
            )
        self._token = resolved
        self._base_url = base_url.rstrip("/")
        self._timeout_s = timeout_s
        self._sleep_fn = sleep_fn
        self._max_retries = max(1, int(max_retries))
        self._retry_base_delay_s = float(retry_base_delay_s)
        self._retry_max_delay_s = float(retry_max_delay_s)

    def _retry_transport(self, fn: Callable[[], _T]) -> _T:
        for attempt in range(1, self._max_retries + 1):
            try:
                return fn()
            except Exception as exc:
                if attempt >= self._max_retries or not _is_retryable_submission_error(
                    exc, self._token
                ):
                    if isinstance(exc, _RetryableTransportError):
                        raise SubmissionGuardError(
                            _redact_secret(str(exc), self._token)
                        ) from exc
                    raise
                delay = min(
                    self._retry_max_delay_s,
                    self._retry_base_delay_s * (2 ** (attempt - 1)),
                )
                _, retry_after = _extract_exc_status_and_retry_after(exc)
                if retry_after is not None:
                    delay = min(self._retry_max_delay_s, max(delay, retry_after))
                self._sleep_fn(delay)
        raise AssertionError("unreachable")  # pragma: no cover

    @staticmethod
    def _guard_system_exit(fn: Callable[[], _T], label: str) -> _T:
        """Run ``fn``, turning a library's ``SystemExit`` into a real exception.

        ``kaggle.api.KaggleApi.authenticate()`` prints a help page and calls
        ``exit(1)``. Inside a long-running CI job that is indistinguishable from
        the process being killed: no traceback, no ``except Exception``, no
        fallback. This wrapper makes such a call observable and recoverable.
        """
        try:
            return fn()
        except SystemExit as exc:  # noqa: PERF203 - rare, explicit
            raise SubmissionGuardError(
                f"{label} aborted via SystemExit({getattr(exc, 'code', None)}): "
                "the Kaggle credentials could not be resolved (token introspection "
                "failed or the anonymous CLI fallback is unavailable in this process)."
            ) from exc

    @property
    def _auth_headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._token}"}

    @property
    def _legacy_basic_headers(self) -> dict[str, str] | None:
        """``Authorization: Basic`` header for the username/API-key transports.

        Kaggle's REST API still accepts the legacy key pair, and *some* endpoints
        (the resumable-upload and create-submission routes in particular) have
        been observed to answer a Bearer-only caller with the generic 401 banner
        that points at ``kaggle auth login``.  Both credentials are optional and
        only used as a second attempt; nothing is derived from the token.
        """
        username = (os.environ.get("KAGGLE_USERNAME") or "").strip()
        key = (os.environ.get("KAGGLE_KEY") or "").strip()
        if not username or not key:
            return None
        raw = f"{username}:{key}".encode()
        return {"Authorization": "Basic " + base64.b64encode(raw).decode()}

    def _build_kaggle_api(self) -> Any:
        # Shared helper survives the SDK's introspection exit(1) by configuring
        # the bearer token directly (see vqcc.kaggle_client). It materialises
        # ~/.kaggle/access_token first via vqcc.kaggle_auth.
        from vqcc.kaggle_client import build_authenticated_kaggle_api

        return build_authenticated_kaggle_api(token=self._token)

    def _build_kagglesdk_client(self) -> Any:
        import kagglesdk  # type: ignore

        try:
            return kagglesdk.KaggleClient(api_token=self._token)
        except TypeError:
            return kagglesdk.KaggleClient()

    def _should_fallback(self, exc: Exception) -> bool:
        msg = _redact_secret(str(exc), self._token).lower()
        return any(
            needle in msg
            for needle in (
                "username",
                "kaggle_username",
                "unauthorized",
                "401",
                "403",
                "missing",
                "credential",
                "authenticate",
                "not implemented",
                "attributeerror",
                # 2026-12-09: on a runner with only `KAGGLE_API_TOKEN` set, the
                # `kaggle` CLI raises its *login banner* instead of a typed auth
                # error ("Authentication required to call the Kaggle API. ...
                # kaggle auth login / export KAGGLE_API_TOKEN=...").  None of the
                # needles above matched that banner, so `submit_file` reported a
                # hard failure and the bearer-token transports (kagglesdk
                # resumable, REST resumable) were never tried -- the "always
                # submit" path was dead on every runner.  Match the banner text.
                "authentication required",
                "kaggle auth login",
                "access_token",
                "api token",
                "log in",
                "login",
                "not logged",
                "no token",
                "token to manage",
            )
        ) or isinstance(exc, (ImportError, AttributeError, KeyError))

    def list_submissions(self, competition: str) -> list[KaggleSubmissionRecord]:
        try:
            # Same SystemExit trap as in submit_file: authenticate() calls exit(1).
            api = self._guard_system_exit(self._build_kaggle_api, "kaggle_api authenticate")
            raw_items = self._retry_transport(
                lambda: api.competition_submissions(competition)
            )
            return [KaggleSubmissionRecord.from_raw(item) for item in (raw_items or [])]
        except Exception as exc:
            # Do NOT consult _should_fallback here. Its purpose is to decide
            # whether a *validation* failure is worth retrying on a different
            # transport; a credentials failure (SystemExit from authenticate, HTTP
            # 401/403, introspect rate limit) looks identical on every transport,
            # so falling through is the only way to tell them apart -- and it is
            # what makes the error message actionable instead of a bare 429.
            _ = exc

        try:
            sdk_client = self._build_kagglesdk_client()
            # `kagglesdk.KaggleClient` only supports the context-manager protocol
            # when it was constructed with a token; the TypeError fallback above
            # can return an object without `__enter__`. Use whichever works.
            if not hasattr(sdk_client, "__enter__"):
                sdk_client = contextlib.nullcontext(sdk_client)
            with sdk_client as client:
                comp_api = client.competitions.competition_api_client
                from kagglesdk.competitions.types.competition_api_service import (  # type: ignore
                    ApiListSubmissionsRequest,
                )

                req = ApiListSubmissionsRequest()
                req.competition_name = competition
                resp = self._retry_transport(lambda: comp_api.list_submissions(req))
                items = getattr(resp, "submissions", resp) or []
                return [KaggleSubmissionRecord.from_raw(item) for item in items]
        except Exception:
            return self._rest_list_submissions(competition)

    def _rest_list_submissions(self, competition: str) -> list[KaggleSubmissionRecord]:
        import requests

        url = f"{self._base_url}/competitions/submissions/list/{competition}"

        def _do_get() -> Any:
            try:
                resp = requests.get(
                    url, headers=self._auth_headers, timeout=self._timeout_s
                )
                alternate = self._legacy_basic_headers
                if resp.status_code in (401, 403) and alternate is not None:
                    resp = requests.get(url, headers=alternate, timeout=self._timeout_s)
            except Exception as exc:
                if _is_retryable_submission_error(exc, self._token):
                    raise _RetryableTransportError(
                        f"Kaggle REST list_submissions transport error: {_redact_secret(str(exc), self._token)}"
                    ) from exc
                raise SubmissionGuardError(
                    f"Kaggle REST list_submissions failed: {_redact_secret(str(exc), self._token)}"
                ) from exc
            if resp.status_code in _RETRYABLE_HTTP_STATUSES:
                raise _RetryableTransportError(
                    f"Kaggle REST list_submissions failed with HTTP {resp.status_code}",
                    status_code=resp.status_code,
                    retry_after=_extract_retry_after_from_headers(
                        getattr(resp, "headers", None)
                    ),
                )
            if resp.status_code >= 400:
                raise SubmissionGuardError(
                    f"Kaggle REST list_submissions failed with HTTP {resp.status_code}"
                )
            return resp

        resp = self._retry_transport(_do_get)
        payload = resp.json()
        items = payload if isinstance(payload, list) else payload.get("submissions", [])
        return [KaggleSubmissionRecord.from_raw(item) for item in items]

    def submit_file(
        self, file_path: Path, message: str, competition: str
    ) -> SubmitReceipt:
        if not file_path.is_file():
            raise SubmissionGuardError(f"Submission archive not found: {file_path}")

        kaggle_api_failure: Exception | None = None
        try:
            # ``KaggleApi.authenticate()`` calls ``exit(1)`` when it cannot resolve
            # credentials, and kaggle>=2.2 *introspects* the access token over the
            # network -- so when that endpoint is rate-limited (or the process is
            # not the Kaggle CLI, which disables the anonymous fallback) the whole
            # uploader dies with ``SystemExit``. ``SystemExit`` is a
            # ``BaseException``: every ``except Exception`` in this module, and in
            # ``arena_submit``, silently skipped it, so runs 48324695279,
            # 48326170125, 48329539796 and 48335974594 failed with no error text,
            # no result file and no fallback transport attempted. Convert it into a
            # normal exception so the kagglesdk and raw-REST transports can run.
            api = self._guard_system_exit(self._build_kaggle_api, "kaggle_api authenticate")
            result = self._retry_transport(
                lambda: self._guard_system_exit(
                    lambda: api.competition_submit(
                        file_name=str(file_path),
                        message=message,
                        competition=competition,
                    ),
                    "kaggle_api competition_submit",
                )
            )
            ref = _extract_ref_from_response(result)
            raw_msg = _extract_message_from_response(result)
            if ref in (None, 0) or _message_indicates_failure(raw_msg):
                raise SubmissionGuardError(
                    "KaggleApi.competition_submit did not return a valid submission "
                    f"receipt (ref={ref}, message={_redact_secret(raw_msg, self._token)!r})."
                )
            return SubmitReceipt(ref=ref, transport="kaggle_api", raw_message=raw_msg)
        except Exception as exc:
            kaggle_api_failure = exc
            if not (
                self._should_fallback(exc)
                or isinstance(exc, SubmissionGuardError)
            ):
                raise SubmissionGuardError(
                    f"Kaggle competition_submit failed: {_redact_secret(str(exc), self._token)}"
                ) from exc

        try:
            return self._guard_system_exit(
                lambda: self._sdk_submit_file(file_path, message, competition),
                "kagglesdk resumable upload",
            )
        except Exception as sdk_exc:
            try:
                return self._guard_system_exit(
                    lambda: self._rest_resumable_submit_file(file_path, message, competition),
                    "REST resumable upload",
                )
            except Exception as rest_exc:
                raise SubmissionGuardError(
                    "All Kaggle submission transports failed "
                    f"(kaggle_api={_redact_secret(str(kaggle_api_failure), self._token)}; "
                    f"sdk={_redact_secret(str(sdk_exc), self._token)}; "
                    f"rest={_redact_secret(str(rest_exc), self._token)})"
                ) from rest_exc

    def _sdk_submit_file(
        self, file_path: Path, message: str, competition: str
    ) -> SubmitReceipt:
        import requests
        from kagglesdk.competitions.types.competition_api_service import (  # type: ignore
            ApiCreateSubmissionRequest,
            ApiStartSubmissionUploadRequest,
        )

        file_size = file_path.stat().st_size
        last_mod = int(file_path.stat().st_mtime)
        sdk_client = self._build_kagglesdk_client()
        if not hasattr(sdk_client, "__enter__"):
            sdk_client = contextlib.nullcontext(sdk_client)
        with sdk_client as client:
            comp_api = client.competitions.competition_api_client
            start_req = ApiStartSubmissionUploadRequest()
            start_req.competition_name = competition
            start_req.content_length = file_size
            start_req.last_modified_epoch_seconds = last_mod
            start_req.file_name = file_path.name
            start_resp = self._retry_transport(
                lambda: comp_api.start_submission_upload(start_req)
            )

            upload_url = getattr(start_resp, "create_url", None) or getattr(
                start_resp, "createUrl", None
            )
            token = getattr(start_resp, "token", None)
            if not upload_url or not token:
                raise SubmissionGuardError(
                    "kagglesdk start_submission_upload returned incomplete upload metadata."
                )

            def _do_put() -> Any:
                with file_path.open("rb") as handle:
                    put_resp = requests.put(
                        upload_url,
                        data=handle,
                        headers={"Content-Type": "application/octet-stream"},
                        timeout=max(self._timeout_s, 600.0),
                    )
                if put_resp.status_code in _RETRYABLE_HTTP_STATUSES:
                    raise _RetryableTransportError(
                        f"Resumable upload PUT failed with HTTP {put_resp.status_code}",
                        status_code=put_resp.status_code,
                        retry_after=_extract_retry_after_from_headers(
                            getattr(put_resp, "headers", None)
                        ),
                    )
                if put_resp.status_code >= 400:
                    raise SubmissionGuardError(
                        f"Resumable upload PUT failed with HTTP {put_resp.status_code}"
                    )
                return put_resp

            self._retry_transport(_do_put)

            submit_req = ApiCreateSubmissionRequest()
            submit_req.competition_name = competition
            submit_req.blob_file_tokens = token
            submit_req.submission_description = message
            submit_resp = self._retry_transport(
                lambda: comp_api.create_submission(submit_req)
            )
            ref = _extract_ref_from_response(submit_resp)
            return SubmitReceipt(ref=ref, transport="kagglesdk_resumable")

    def _rest_resumable_submit_file(
        self, file_path: Path, message: str, competition: str
    ) -> SubmitReceipt:
        import requests

        file_size = file_path.stat().st_size
        last_mod = int(file_path.stat().st_mtime)
        start_url = (
            f"{self._base_url}/competitions/submissions/url/{file_size}/{last_mod}"
        )

        def _do_start() -> Any:
            try:
                resp = requests.post(
                    start_url,
                    headers=self._auth_headers,
                    json={"fileName": file_path.name},
                    timeout=self._timeout_s,
                )
                alternate = self._legacy_basic_headers
                if resp.status_code in (401, 403) and alternate is not None:
                    resp = requests.post(
                        start_url,
                        headers=alternate,
                        json={"fileName": file_path.name},
                        timeout=self._timeout_s,
                    )
            except Exception as exc:
                if _is_retryable_submission_error(exc, self._token):
                    raise _RetryableTransportError(
                        f"Kaggle REST start submission upload error: {_redact_secret(str(exc), self._token)}"
                    ) from exc
                raise SubmissionGuardError(
                    f"Kaggle REST start submission upload failed: {_redact_secret(str(exc), self._token)}"
                ) from exc
            if resp.status_code in _RETRYABLE_HTTP_STATUSES:
                raise _RetryableTransportError(
                    f"Kaggle REST start submission upload failed with HTTP {resp.status_code}",
                    status_code=resp.status_code,
                    retry_after=_extract_retry_after_from_headers(
                        getattr(resp, "headers", None)
                    ),
                )
            if resp.status_code >= 400:
                raise SubmissionGuardError(
                    f"Kaggle REST start submission upload failed with HTTP {resp.status_code}"
                )
            return resp

        start_resp = self._retry_transport(_do_start)
        start_data = start_resp.json()
        upload_url = start_data.get("createUrl") or start_data.get("create_url")
        blob_token = start_data.get("token")
        if not upload_url or not blob_token:
            raise SubmissionGuardError(
                "Kaggle REST submission upload URL response missing createUrl or token."
            )

        def _do_put() -> Any:
            try:
                with file_path.open("rb") as handle:
                    resp = requests.put(
                        upload_url,
                        data=handle,
                        headers={"Content-Type": "application/octet-stream"},
                        timeout=max(self._timeout_s, 600.0),
                    )
            except Exception as exc:
                if _is_retryable_submission_error(exc, self._token):
                    raise _RetryableTransportError(
                        f"Kaggle REST upload PUT error: {_redact_secret(str(exc), self._token)}"
                    ) from exc
                raise SubmissionGuardError(
                    f"Kaggle REST upload PUT failed: {_redact_secret(str(exc), self._token)}"
                ) from exc
            if resp.status_code in _RETRYABLE_HTTP_STATUSES:
                raise _RetryableTransportError(
                    f"Kaggle REST upload PUT failed with HTTP {resp.status_code}",
                    status_code=resp.status_code,
                    retry_after=_extract_retry_after_from_headers(
                        getattr(resp, "headers", None)
                    ),
                )
            if resp.status_code >= 400:
                raise SubmissionGuardError(
                    f"Kaggle REST upload PUT failed with HTTP {resp.status_code}"
                )
            return resp

        self._retry_transport(_do_put)

        submit_url = f"{self._base_url}/competitions/submissions/submit/{competition}"

        def _do_submit() -> Any:
            payload = {
                "blobFileTokens": blob_token,
                "submissionDescription": message,
            }
            try:
                resp = requests.post(
                    submit_url,
                    headers=self._auth_headers,
                    json=payload,
                    timeout=self._timeout_s,
                )
                alternate = self._legacy_basic_headers
                if resp.status_code in (401, 403) and alternate is not None:
                    resp = requests.post(
                        submit_url,
                        headers=alternate,
                        json=payload,
                        timeout=self._timeout_s,
                    )
            except Exception as exc:
                if _is_retryable_submission_error(exc, self._token):
                    raise _RetryableTransportError(
                        f"Kaggle REST create submission error: {_redact_secret(str(exc), self._token)}"
                    ) from exc
                raise SubmissionGuardError(
                    f"Kaggle REST create submission failed: {_redact_secret(str(exc), self._token)}"
                ) from exc
            if resp.status_code in _RETRYABLE_HTTP_STATUSES:
                raise _RetryableTransportError(
                    f"Kaggle REST create submission failed with HTTP {resp.status_code}",
                    status_code=resp.status_code,
                    retry_after=_extract_retry_after_from_headers(
                        getattr(resp, "headers", None)
                    ),
                )
            if resp.status_code >= 400:
                raise SubmissionGuardError(
                    f"Kaggle REST create submission failed with HTTP {resp.status_code}"
                )
            return resp

        submit_resp = self._retry_transport(_do_submit)
        payload = submit_resp.json() if submit_resp.content else {}
        return SubmitReceipt(
            ref=_extract_ref_from_response(payload),
            transport="rest_bearer_resumable",
            raw_message=str(payload.get("message", "")) if isinstance(payload, dict) else "",
        )


def _extract_ref_from_response(resp: Any) -> int | None:
    if resp is None:
        return None
    if isinstance(resp, dict):
        raw = resp.get("ref") or resp.get("id")
    else:
        raw = getattr(resp, "ref", None) or getattr(resp, "id", None)
    try:
        return int(raw) if raw is not None else None
    except (TypeError, ValueError):
        return None


def _extract_message_from_response(resp: Any) -> str:
    if resp is None:
        return ""
    if isinstance(resp, str):
        return resp
    if isinstance(resp, dict):
        return str(resp.get("message") or "")
    msg = getattr(resp, "message", None)
    return str(msg) if msg is not None else ""


def _message_indicates_failure(message: str) -> bool:
    lowered = message.strip().lower()
    if not lowered:
        return False
    return any(
        token in lowered
        for token in (
            "could not submit",
            "failed",
            "error",
            "unauthorized",
            "forbidden",
            "invalid",
            "rejected",
        )
    )


@dataclass(frozen=True)
class VerificationSummary:
    """Validated metrics parsed from artifacts/verification_summary.json."""

    all_salts_pass: bool
    worst_salt_gm_score: float
    default_salt_gm_score: float
    submission_zip_sha256: str
    submission_zip_bytes: int | None = None

    @classmethod
    def from_file(
        cls, summary_path: Path, submission_zip_path: Path | None = None
    ) -> "VerificationSummary":
        if not summary_path.is_file():
            raise SubmissionGuardError(
                f"Verification summary file not found: {summary_path}"
            )
        data = json.loads(summary_path.read_text(encoding="utf-8"))

        all_salts_pass = bool(data.get("all_salts_pass", False))
        per_salt = data.get("per_salt")
        if isinstance(per_salt, dict):
            for salt_info in per_salt.values():
                if isinstance(salt_info, dict) and salt_info.get("all_pass") is False:
                    all_salts_pass = False

        worst_salt = parse_optional_float(data.get("worst_salt_gm_score"))
        if worst_salt is None:
            raise SubmissionGuardError(
                "verification_summary.json missing finite numeric 'worst_salt_gm_score'."
            )

        default_salt = data.get("default_salt") or {}
        if "gm_score" in default_salt and default_salt.get("gm_score") is not None:
            default_gm = parse_optional_float(default_salt.get("gm_score"))
            if default_gm is None:
                raise SubmissionGuardError(
                    "verification_summary.json has non-finite or invalid 'default_salt.gm_score'."
                )
        else:
            default_gm = worst_salt

        sha256 = str(data.get("submission_zip_sha256") or "").strip().lower()
        if not sha256:
            if submission_zip_path is not None and submission_zip_path.is_file():
                sha256 = compute_file_sha256(submission_zip_path)
            else:
                raise SubmissionGuardError(
                    "verification_summary.json missing 'submission_zip_sha256'."
                )

        raw_bytes = data.get("submission_zip_bytes")
        zip_bytes: int | None = None
        if raw_bytes is not None:
            if isinstance(raw_bytes, bool) or not isinstance(raw_bytes, (int, str)):
                raise SubmissionGuardError(
                    "verification_summary.json has invalid 'submission_zip_bytes'."
                )
            try:
                zip_bytes = int(raw_bytes)
            except ValueError as exc:
                raise SubmissionGuardError(
                    "verification_summary.json has invalid 'submission_zip_bytes'."
                ) from exc
            if zip_bytes < 0:
                raise SubmissionGuardError(
                    "verification_summary.json 'submission_zip_bytes' must be non-negative."
                )

        if submission_zip_path is not None and submission_zip_path.is_file():
            actual_sha256 = compute_file_sha256(submission_zip_path)
            if actual_sha256 != sha256:
                raise SubmissionGuardError(
                    "submission.zip SHA-256 does not match verification_summary.json "
                    f"(expected {sha256}, got {actual_sha256})."
                )
            if zip_bytes is not None:
                actual_bytes = submission_zip_path.stat().st_size
                if actual_bytes != zip_bytes:
                    raise SubmissionGuardError(
                        "submission.zip byte size does not match verification_summary.json "
                        f"(expected {zip_bytes}, got {actual_bytes})."
                    )

        return cls(
            all_salts_pass=all_salts_pass,
            worst_salt_gm_score=worst_salt,
            default_salt_gm_score=default_gm,
            submission_zip_sha256=sha256,
            submission_zip_bytes=zip_bytes,
        )


@dataclass(frozen=True)
class GuardDecision:
    """Outcome of evaluating monotonic and quota guards."""

    approved: bool
    reason: str
    worst_salt_gm_score: float
    best_known_worst_salt_gm_score: float
    delta: float
    todays_submissions: int
    remaining_slots: int
    max_daily_submissions: int
    reserve_slots: int
    live_best_kaggle_score: float | None
    live_best_kaggle_ref: int | None
    submission_zip_sha256: str


def default_state(competition: str = COMPETITION_SLUG) -> dict[str, Any]:
    return {
        "competition": competition,
        "best_kaggle_score": 28.09535,
        "best_kaggle_ref": 58437783,
        "best_local_worst_salt_gm_score": 28.09535,
        "best_local_default_salt_gm_score": 28.09535,
        "best_submission_sha256": None,
        "best_release_tag": None,
        "last_checked_utc": _format_utc_iso(_utc_now()),
        "history": [],
    }


def load_state(state_path: Path) -> dict[str, Any]:
    if not state_path.is_file():
        return default_state()
    data = json.loads(state_path.read_text(encoding="utf-8"))
    if not isinstance(data.get("history"), list):
        data["history"] = []
    return data


def save_state_atomic(state_path: Path, state: dict[str, Any]) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = state_path.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp_path, state_path)


def summarize_live_submissions(
    records: Sequence[KaggleSubmissionRecord],
    now_utc: datetime,
) -> tuple[float | None, int | None, int]:
    """Return (best_complete_score, best_complete_ref, todays_utc_count)."""
    today = now_utc.astimezone(timezone.utc).date()
    todays_count = 0
    best_score: float | None = None
    best_ref: int | None = None

    for rec in records:
        if rec.date_utc is not None and rec.date_utc.astimezone(timezone.utc).date() == today:
            todays_count += 1
        if rec.status == "COMPLETE" and rec.public_score is not None:
            if best_score is None or rec.public_score > best_score:
                best_score = rec.public_score
                best_ref = rec.ref

    return best_score, best_ref, todays_count


def sync_state_from_live(
    state: dict[str, Any],
    records: Sequence[KaggleSubmissionRecord],
    now_utc: datetime,
) -> tuple[float | None, int | None, int]:
    """Update state with live Kaggle best score and timestamp."""
    live_best_score, live_best_ref, todays_count = summarize_live_submissions(
        records, now_utc
    )
    current_best = parse_optional_float(state.get("best_kaggle_score")) or 0.0
    if live_best_score is not None and live_best_score > current_best:
        state["best_kaggle_score"] = live_best_score
        if live_best_ref is not None:
            state["best_kaggle_ref"] = live_best_ref
    state["last_checked_utc"] = _format_utc_iso(now_utc)
    return live_best_score, live_best_ref, todays_count


def evaluate_submission_guard(
    summary: VerificationSummary,
    state: dict[str, Any],
    records: Sequence[KaggleSubmissionRecord],
    now_utc: datetime,
    *,
    force_reserve: bool = False,
    max_daily_submissions: int = MAX_DAILY_SUBMISSIONS,
    reserve_slots: int = DEFAULT_RESERVE_SLOTS,
    target_gm_score: float = TARGET_GM_SCORE,
    min_submission_delta: float = MIN_SUBMISSION_DELTA,
) -> GuardDecision:
    """Evaluate whether a verified submission passes monotonic and quota guards."""
    live_best_score, live_best_ref, todays_count = summarize_live_submissions(
        records, now_utc
    )
    remaining_slots = max(0, max_daily_submissions - todays_count)

    best_local_worst = float(state.get("best_local_worst_salt_gm_score") or 0.0)
    best_kaggle_recorded = float(state.get("best_kaggle_score") or 0.0)
    if state.get("best_submission_sha256") is None:
        best_known_worst = max(
            best_local_worst,
            best_kaggle_recorded,
            live_best_score or 0.0,
        )
    else:
        best_known_worst = best_local_worst

    delta = summary.worst_salt_gm_score - best_known_worst

    def _decision(approved: bool, reason: str) -> GuardDecision:
        return GuardDecision(
            approved=approved,
            reason=reason,
            worst_salt_gm_score=summary.worst_salt_gm_score,
            best_known_worst_salt_gm_score=best_known_worst,
            delta=delta,
            todays_submissions=todays_count,
            remaining_slots=remaining_slots,
            max_daily_submissions=max_daily_submissions,
            reserve_slots=reserve_slots,
            live_best_kaggle_score=live_best_score,
            live_best_kaggle_ref=live_best_ref,
            submission_zip_sha256=summary.submission_zip_sha256,
        )

    if not summary.all_salts_pass:
        return _decision(False, "verification_failed")

    prev_sha = state.get("best_submission_sha256")
    if prev_sha and summary.submission_zip_sha256 == str(prev_sha).lower():
        return _decision(False, "duplicate_sha256")

    if summary.worst_salt_gm_score <= best_known_worst:
        return _decision(False, "not_monotonic_improvement")

    if remaining_slots <= 0:
        return _decision(False, "daily_quota_exhausted")

    if remaining_slots <= reserve_slots:
        qualifies_for_reserve = (
            force_reserve
            or summary.worst_salt_gm_score > target_gm_score
            or delta >= min_submission_delta
        )
        if not qualifies_for_reserve:
            return _decision(False, "quota_reserved")

    return _decision(True, "approved")


def _find_matching_live_record(
    records: Sequence[KaggleSubmissionRecord], sha12: str
) -> KaggleSubmissionRecord | None:
    """Find live non-failed Kaggle submission matching sha256=<sha12>."""
    clean_sha12 = sha12.strip().lower()
    if not clean_sha12:
        return None
    needle = f"sha256={clean_sha12}"
    ignored_statuses = {"ERROR", "CANCELLED", "FAILED"}
    matches = [
        rec
        for rec in records
        if rec.status not in ignored_statuses
        and needle in (rec.description or "").lower()
    ]
    if not matches:
        return None
    return max(
        matches,
        key=lambda rec: (1 if rec.status == "COMPLETE" else 0, rec.ref or 0),
    )


def _match_new_submission(
    records: Sequence[KaggleSubmissionRecord],
    existing_refs: set[int],
    max_prev_ref: int,
    expected_ref: int | None,
    expected_message: str,
) -> KaggleSubmissionRecord | None:
    if expected_ref is not None:
        for rec in records:
            if rec.ref == expected_ref:
                return rec

    new_candidates = [
        rec for rec in records if rec.ref is not None and rec.ref not in existing_refs
    ]
    if not new_candidates:
        return None

    for rec in new_candidates:
        if expected_message and expected_message in rec.description:
            return rec

    higher_ref = [rec for rec in new_candidates if (rec.ref or 0) > max_prev_ref]
    pool = higher_ref or new_candidates
    return max(pool, key=lambda r: (r.ref or 0))


def poll_submission_until_terminal(
    client: SubmissionClient,
    competition: str,
    existing_refs: set[int],
    max_prev_ref: int,
    expected_ref: int | None,
    expected_message: str,
    *,
    timeout_s: float = DEFAULT_POLL_TIMEOUT_S,
    initial_interval_s: float = DEFAULT_POLL_INTERVAL_S,
    max_interval_s: float = DEFAULT_MAX_POLL_INTERVAL_S,
    sleep_fn: Callable[[float], None] = time.sleep,
    monotonic_fn: Callable[[], float] = time.monotonic,
) -> KaggleSubmissionRecord:
    """Poll Kaggle submissions with bounded backoff until COMPLETE or ERROR."""
    deadline = monotonic_fn() + timeout_s
    interval = max(0.01, initial_interval_s)
    seen_record: KaggleSubmissionRecord | None = None

    while True:
        records = client.list_submissions(competition)
        matched = _match_new_submission(
            records=records,
            existing_refs=existing_refs,
            max_prev_ref=max_prev_ref,
            expected_ref=expected_ref,
            expected_message=expected_message,
        )
        if matched is not None:
            seen_record = matched
            if matched.status == "COMPLETE":
                return matched
            if matched.status == "ERROR":
                err_detail = matched.error_description or "No error description returned."
                raise SubmissionFailedError(
                    f"Kaggle submission ref={matched.ref} failed with ERROR: {err_detail}"
                )

        remaining = deadline - monotonic_fn()
        if remaining <= 0:
            break
        sleep_fn(min(interval, remaining))
        interval = min(max_interval_s, interval * 1.5)

    if seen_record is None:
        raise SubmissionMissingFromHistoryError(
            "Submitted archive did not appear in Kaggle submission history before timeout."
        )
    raise SubmissionTimeoutError(
        f"Timed out waiting for Kaggle submission ref={seen_record.ref} "
        f"(last status: {seen_record.status})."
    )


def run_submission_guard(
    *,
    summary_path: Path,
    submission_zip_path: Path,
    state_path: Path,
    client: SubmissionClient,
    competition: str = COMPETITION_SLUG,
    force_reserve: bool = False,
    dry_run: bool = False,
    decision_out_path: Path | None = None,
    poll_timeout_s: float = DEFAULT_POLL_TIMEOUT_S,
    poll_interval_s: float = DEFAULT_POLL_INTERVAL_S,
    max_poll_interval_s: float = DEFAULT_MAX_POLL_INTERVAL_S,
    now_fn: Callable[[], datetime] | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
    monotonic_fn: Callable[[], float] = time.monotonic,
) -> tuple[GuardDecision, KaggleSubmissionRecord | None]:
    """Execute full guard check, optional submit + poll, and state persistence."""
    now_utc = _utc_now(now_fn)
    summary = VerificationSummary.from_file(summary_path, submission_zip_path)
    state = load_state(state_path)

    live_records = client.list_submissions(competition)
    sync_state_from_live(state, live_records, now_utc)

    decision = evaluate_submission_guard(
        summary=summary,
        state=state,
        records=live_records,
        now_utc=now_utc,
        force_reserve=force_reserve,
    )

    if (
        not dry_run
        and summary.all_salts_pass
        and str(state.get("best_submission_sha256") or "").lower()
        != summary.submission_zip_sha256.lower()
    ):
        live_match = _find_matching_live_record(
            live_records, summary.submission_zip_sha256[:12]
        )
        if live_match is not None:
            if live_match.status == "COMPLETE":
                monotonic_safe = (
                    summary.worst_salt_gm_score
                    > float(state.get("best_local_worst_salt_gm_score") or 0.0)
                    and (
                        live_match.public_score is None
                        or decision.live_best_kaggle_score is None
                        or live_match.public_score
                        >= decision.live_best_kaggle_score - 1e-9
                    )
                )
            else:
                monotonic_safe = (
                    summary.worst_salt_gm_score
                    > decision.best_known_worst_salt_gm_score
                )

            if monotonic_safe:
                if live_match.status == "COMPLETE":
                    completed = live_match
                else:
                    completed = poll_submission_until_terminal(
                        client,
                        competition,
                        existing_refs={
                            r.ref
                            for r in live_records
                            if r.ref is not None and r.ref != live_match.ref
                        },
                        max_prev_ref=0,
                        expected_ref=live_match.ref,
                        expected_message=summary.submission_zip_sha256[:12],
                        timeout_s=poll_timeout_s,
                        initial_interval_s=poll_interval_s,
                        max_interval_s=max_poll_interval_s,
                        sleep_fn=sleep_fn,
                        monotonic_fn=monotonic_fn,
                    )

                done_utc = _utc_now(now_fn)
                if (
                    completed.public_score is None
                    or decision.live_best_kaggle_score is None
                    or completed.public_score
                    >= decision.live_best_kaggle_score - 1e-9
                ):
                    state["best_local_worst_salt_gm_score"] = (
                        summary.worst_salt_gm_score
                    )
                    state["best_local_default_salt_gm_score"] = (
                        summary.default_salt_gm_score
                    )
                    state["best_submission_sha256"] = summary.submission_zip_sha256
                    state["last_checked_utc"] = _format_utc_iso(done_utc)

                    prev_best_kaggle = (
                        parse_optional_float(state.get("best_kaggle_score")) or 0.0
                    )
                    if completed.public_score is not None and (
                        completed.public_score > prev_best_kaggle
                        or state.get("best_kaggle_ref") is None
                    ):
                        state["best_kaggle_score"] = completed.public_score
                        if completed.ref is not None:
                            state["best_kaggle_ref"] = completed.ref
                    elif (
                        state.get("best_kaggle_ref") is None
                        and completed.ref is not None
                        and (
                            completed.public_score is None
                            or completed.public_score >= prev_best_kaggle - 1e-9
                        )
                    ):
                        state["best_kaggle_ref"] = completed.ref

                    history = list(state.get("history") or [])
                    already_recorded = any(
                        isinstance(entry, dict)
                        and (
                            (
                                completed.ref is not None
                                and entry.get("ref") == completed.ref
                            )
                            or str(
                                entry.get("submission_zip_sha256") or ""
                            ).lower()
                            == summary.submission_zip_sha256.lower()
                        )
                        for entry in history
                    )
                    if not already_recorded:
                        history.append(
                            {
                                "submitted_at_utc": _format_utc_iso(
                                    completed.date_utc or done_utc
                                ),
                                "ref": completed.ref,
                                "status": completed.status,
                                "kaggle_public_score": completed.public_score,
                                "worst_salt_gm_score": summary.worst_salt_gm_score,
                                "default_salt_gm_score": summary.default_salt_gm_score,
                                "submission_zip_sha256": summary.submission_zip_sha256,
                                "transport": "reconciled_live",
                                "message": completed.description
                                or f"sha256={summary.submission_zip_sha256[:12]}",
                            }
                        )
                    state["history"] = history
                    save_state_atomic(state_path, state)

                    reconciled_decision = replace(
                        decision,
                        approved=False,
                        reason="reconciled_existing_submission",
                    )
                    if decision_out_path is not None:
                        _write_decision_file(
                            decision_out_path,
                            decision=reconciled_decision,
                            submitted=False,
                            dry_run=False,
                            record=completed,
                        )
                    return reconciled_decision, completed

                state["last_checked_utc"] = _format_utc_iso(done_utc)
                save_state_atomic(state_path, state)
                not_promoted_decision = replace(
                    decision,
                    approved=False,
                    reason="not_monotonic_improvement",
                )
                if decision_out_path is not None:
                    _write_decision_file(
                        decision_out_path,
                        decision=not_promoted_decision,
                        submitted=False,
                        dry_run=False,
                        record=completed,
                    )
                return not_promoted_decision, completed

    if not decision.approved or dry_run:
        save_state_atomic(state_path, state)
        if decision_out_path is not None:
            _write_decision_file(
                decision_out_path,
                decision=decision,
                submitted=False,
                dry_run=dry_run,
                record=None,
            )
        return decision, None

    if not submission_zip_path.is_file():
        raise SubmissionGuardError(
            f"Approved for submission but archive not found: {submission_zip_path}"
        )

    existing_refs = {rec.ref for rec in live_records if rec.ref is not None}
    max_prev_ref = max(existing_refs, default=0)
    message = (
        f"vqcc worst_salt={summary.worst_salt_gm_score:.5f} "
        f"default={summary.default_salt_gm_score:.5f} "
        f"sha256={summary.submission_zip_sha256[:12]}"
    )

    receipt = client.submit_file(submission_zip_path, message, competition)
    completed = poll_submission_until_terminal(
        client=client,
        competition=competition,
        existing_refs=existing_refs,
        max_prev_ref=max_prev_ref,
        expected_ref=receipt.ref,
        expected_message=summary.submission_zip_sha256[:12],
        timeout_s=poll_timeout_s,
        initial_interval_s=poll_interval_s,
        max_interval_s=max_poll_interval_s,
        sleep_fn=sleep_fn,
        monotonic_fn=monotonic_fn,
    )

    done_utc = _utc_now(now_fn)
    state["best_local_worst_salt_gm_score"] = summary.worst_salt_gm_score
    state["best_local_default_salt_gm_score"] = summary.default_salt_gm_score
    state["best_submission_sha256"] = summary.submission_zip_sha256
    state["last_checked_utc"] = _format_utc_iso(done_utc)

    prev_best_kaggle = float(state.get("best_kaggle_score") or 0.0)
    if completed.public_score is not None and completed.public_score > prev_best_kaggle:
        state["best_kaggle_score"] = completed.public_score
        if completed.ref is not None:
            state["best_kaggle_ref"] = completed.ref

    history = list(state.get("history") or [])
    history.append(
        {
            "submitted_at_utc": _format_utc_iso(done_utc),
            "ref": completed.ref,
            "status": completed.status,
            "kaggle_public_score": completed.public_score,
            "worst_salt_gm_score": summary.worst_salt_gm_score,
            "default_salt_gm_score": summary.default_salt_gm_score,
            "submission_zip_sha256": summary.submission_zip_sha256,
            "transport": receipt.transport,
            "message": message,
        }
    )
    state["history"] = history
    save_state_atomic(state_path, state)

    if decision_out_path is not None:
        _write_decision_file(
            decision_out_path,
            decision=decision,
            submitted=True,
            dry_run=False,
            record=completed,
        )

    return decision, completed


def _write_decision_file(
    path: Path,
    *,
    decision: GuardDecision,
    submitted: bool,
    dry_run: bool,
    record: KaggleSubmissionRecord | None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "decision": asdict(decision),
        "submitted": submitted,
        "dry_run": dry_run,
        "submission_ref": record.ref if record else None,
        "submission_status": record.status if record else None,
        "kaggle_public_score": record.public_score if record else None,
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Monotonic multi-salt guard and Kaggle submitter."
    )
    parser.add_argument(
        "--summary",
        type=Path,
        default=Path("artifacts/verification_summary.json"),
        help="Path to artifacts/verification_summary.json",
    )
    parser.add_argument(
        "--submission-zip",
        type=Path,
        default=Path("artifacts/submission.zip"),
        help="Path to submission.zip archive",
    )
    parser.add_argument(
        "--state",
        type=Path,
        default=Path("state/best_submission.json"),
        help="Path to state/best_submission.json",
    )
    parser.add_argument(
        "--decision-out",
        type=Path,
        default=Path("artifacts/submission_decision.json"),
        help="Path to write JSON decision output",
    )
    parser.add_argument(
        "--competition",
        default=COMPETITION_SLUG,
        help="Kaggle competition slug",
    )
    parser.add_argument(
        "--force-reserve",
        action="store_true",
        help="Override 2-slot daily quota reservation for small improvements",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Evaluate guard and sync live Kaggle history without submitting",
    )
    parser.add_argument(
        "--poll-timeout",
        type=float,
        default=DEFAULT_POLL_TIMEOUT_S,
        help="Maximum seconds to poll Kaggle submission status",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    client = KaggleSubmissionClient()
    decision, completed = run_submission_guard(
        summary_path=args.summary,
        submission_zip_path=args.submission_zip,
        state_path=args.state,
        client=client,
        competition=args.competition,
        force_reserve=args.force_reserve,
        dry_run=args.dry_run,
        decision_out_path=args.decision_out,
        poll_timeout_s=args.poll_timeout,
    )
    output = {
        "approved": decision.approved,
        "reason": decision.reason,
        "worst_salt_gm_score": decision.worst_salt_gm_score,
        "best_known_worst_salt_gm_score": decision.best_known_worst_salt_gm_score,
        "todays_submissions": decision.todays_submissions,
        "remaining_slots": decision.remaining_slots,
        "submitted": completed is not None,
        "submission_ref": completed.ref if completed else None,
        "kaggle_public_score": completed.public_score if completed else None,
    }
    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
