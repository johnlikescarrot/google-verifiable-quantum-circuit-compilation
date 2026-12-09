"""Diagnose Kaggle authentication: SDK introspection vs direct Bearer REST.

The pipeline has two independent Kaggle transports:

* ``kaggle_client.KaggleClient.authenticate()`` -> the official ``kaggle``
  package (>= 2.2.5), whose ``authenticate()`` performs a *live token
  introspection* round-trip against ``api.kaggle.com``;
* ``probe_kaggle`` / ``submission_guard`` -> plain ``requests`` calls against
  ``https://www.kaggle.com/api/v1/...`` with an ``Authorization: Bearer``
  header.

When the introspection endpoint rate-limits or the SDK changes its auth flow,
the first transport reports "Authentication required to call the Kaggle API"
even though the token is perfectly valid for the second.  That failure mode is
indistinguishable from an expired token in the Actions log, so this module
prints both transports side by side and never emits the token itself.

Usage (in Actions, where ``KAGGLE_API_TOKEN`` is set)::

    python -m vqcc.auth_diag --out analysis/KAGGLE_AUTH_DIAG.json

Exit code is 0 whenever the diagnosis completed, regardless of the verdict:
the point is the report, not the gate.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time
import traceback
from typing import Any

import requests

from vqcc import COMPETITION_SLUG

API = "https://www.kaggle.com/api/v1"
_STAGES: tuple[str, ...] = ("import", "construct", "authenticate", "probe_call")


def _token() -> str:
    return os.environ.get("KAGGLE_API_TOKEN", "").strip()


def _redact(text: str, token: str) -> str:
    """Never let the token (or a long prefix of it) reach a log or artifact."""
    if not text:
        return text
    if token and len(token) >= 8:
        text = text.replace(token, "<redacted:token>")
        for cut in (12, 10, 8):
            if len(token) >= cut:
                text = text.replace(token[:cut], "<redacted:token-prefix>")
    return text


def sdk_diagnosis(token: str) -> dict[str, Any]:
    """Walk the official SDK auth path stage by stage and record where it dies."""
    out: dict[str, Any] = {"stages": {}, "ok": False, "error": None}
    try:
        import kaggle  # noqa: F401

        out["sdk_version"] = getattr(kaggle, "__version__", "unknown")
        out["stages"]["import"] = "ok"
    except BaseException as exc:  # noqa: BLE001 - the SDK exits() on auth failure
        out["stages"]["import"] = f"{type(exc).__name__}: {_redact(str(exc), token)}"
        out["error"] = out["stages"]["import"]
        return out

    api = None
    try:
        from kaggle.api.kaggle_api_extended import KaggleApi

        api = KaggleApi()
        out["stages"]["construct"] = "ok"
    except BaseException as exc:  # noqa: BLE001 - the SDK exits() on auth failure
        out["stages"]["construct"] = f"{type(exc).__name__}: {_redact(str(exc), token)}"
        out["error"] = out["stages"]["construct"]
        return out

    started = time.monotonic()
    try:
        api.authenticate()
        out["stages"]["authenticate"] = "ok"
        out["authenticate_seconds"] = round(time.monotonic() - started, 3)
        out["ok"] = True
    except BaseException as exc:  # noqa: BLE001 - the SDK exits() on auth failure
        out["stages"]["authenticate"] = f"{type(exc).__name__}: {_redact(str(exc), token)}"
        out["error"] = out["stages"]["authenticate"]
        out["traceback_tail"] = _redact(
            "\n".join(traceback.format_exc().strip().splitlines()[-6:]), token
        )
        out["authenticate_seconds"] = round(time.monotonic() - started, 3)
        return out

    # A successful introspect still has to survive a real data call.
    try:
        resp = api.competition_list_files(COMPETITION_SLUG, page_size=5)
        files = getattr(resp, "files", None) or []
        out["stages"]["probe_call"] = f"ok files={len(files)}"
    except BaseException as exc:  # noqa: BLE001
        out["stages"]["probe_call"] = f"{type(exc).__name__}: {_redact(str(exc), token)}"
        out["ok"] = False
        out["error"] = out["stages"]["probe_call"]
    return out


def rest_diagnosis(token: str, *, timeout: float = 60.0) -> dict[str, Any]:
    """Exercise the direct Bearer transport the probe/submitter already relies on."""
    out: dict[str, Any] = {"ok": False, "calls": {}}
    if not token:
        out["error"] = "KAGGLE_API_TOKEN missing"
        return out

    session = requests.Session()
    session.headers.update(
        {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "User-Agent": "vqcc-auth-diag/1.0",
        }
    )

    def call(name: str, url: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        started = time.monotonic()
        try:
            resp = session.get(url, params=params, timeout=timeout)
            body = (resp.text or "")[:400]
            record = {
                "status": resp.status_code,
                "seconds": round(time.monotonic() - started, 3),
                "body_prefix": _redact(body, token),
            }
        except BaseException as exc:  # noqa: BLE001
            record = {
                "status": None,
                "seconds": round(time.monotonic() - started, 3),
                "error": f"{type(exc).__name__}: {_redact(str(exc), token)}",
            }
        out["calls"][name] = record
        return record

    listing = call(
        "competition_data_list",
        f"{API}/competitions/data/list/{COMPETITION_SLUG}",
        {"pageSize": 5},
    )
    if listing.get("status") == 200:
        out["ok"] = True

    call(
        "kernels_list",
        f"{API}/kernels/list",
        {"competition": COMPETITION_SLUG, "sortBy": "scoreDescending", "pageSize": 5},
    )
    call(
        "competition_metadata",
        f"{API}/competitions/list",
        {"search": COMPETITION_SLUG, "pageSize": 1},
    )
    return out


def build_report() -> dict[str, Any]:
    token = _token()
    report: dict[str, Any] = {
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "token_present": bool(token),
        "token_length": len(token),
        "token_prefix_class": token[:4] if len(token) >= 4 else "",
        "rest": rest_diagnosis(token),
    }
    report["sdk"] = sdk_diagnosis(token)
    rest_ok = bool(report["rest"].get("ok"))
    sdk_ok = bool(report["sdk"].get("ok"))
    if rest_ok and not sdk_ok:
        verdict = "sdk_auth_broken_rest_ok_direct_rest_fallback_required"
    elif rest_ok and sdk_ok:
        verdict = "both_transports_ok"
    elif not rest_ok and sdk_ok:
        verdict = "rest_listing_broken_sdk_ok"
    else:
        verdict = "both_transports_failed_token_or_network_problem"
    report["verdict"] = verdict
    return report


def render_markdown(report: dict[str, Any]) -> str:
    rest = report.get("rest") or {}
    sdk = report.get("sdk") or {}
    lines = [
        "# Kaggle authentication diagnosis",
        "",
        f"- Generated (UTC): `{report.get('generated_at_utc')}`",
        f"- Token present: `{report.get('token_present')}` (length `{report.get('token_length')}`, "
        f"prefix class `{report.get('token_prefix_class')}`)",
        f"- **Verdict: `{report.get('verdict')}`**",
        "",
        "## Direct Bearer REST",
        "",
        "| call | status | seconds |",
        "| :--- | ---: | ---: |",
    ]
    for name, record in (rest.get("calls") or {}).items():
        lines.append(
            f"| `{name}` | `{record.get('status')}` | `{record.get('seconds')}` |"
        )
    lines += [
        "",
        "## Official `kaggle` SDK",
        "",
        f"- SDK version: `{sdk.get('sdk_version', 'n/a')}`",
        "",
        "| stage | result |",
        "| :--- | :--- |",
    ]
    for stage in _STAGES:
        if stage in (sdk.get("stages") or {}):
            lines.append(f"| `{stage}` | `{sdk['stages'][stage]}` |")
    if sdk.get("traceback_tail"):
        lines += ["", "```text", str(sdk["traceback_tail"]), "```"]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="analysis/KAGGLE_AUTH_DIAG.json")
    parser.add_argument("--markdown-out", default="analysis/KAGGLE_AUTH_DIAG.md")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    report = build_report()
    from pathlib import Path

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    md = Path(args.markdown_out)
    md.parent.mkdir(parents=True, exist_ok=True)
    md.write_text(render_markdown(report), encoding="utf-8")
    if not args.quiet:
        print(render_markdown(report))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
