#!/usr/bin/env python3
"""Safe Kaggle authentication helper for GitHub Actions & local scripts.

Never prints or logs secret values—only boolean availability and byte lengths.
Supports:
  - KAGGLE_API_TOKEN / ~/.kaggle/access_token (modern KGAT_... token)
  - KAGGLE_USERNAME + KAGGLE_KEY / ~/.kaggle/kaggle.json (legacy API key)
  - KAGGLE_JSON (raw kaggle.json content in a single secret)
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional, Tuple


SECRET_ENV_KEYS = [
    "SEC_KAGGLE_API_TOKEN",
    "SEC_KAGGLE_ACCESS_TOKEN",
    "SEC_KAGGLE_TOKEN",
    "SEC_KAGGLE_USERNAME",
    "SEC_KAGGLE_KEY",
    "SEC_KAGGLE_JSON",
    "KAGGLE_API_TOKEN",
    "KAGGLE_USERNAME",
    "KAGGLE_KEY",
]


def setup_kaggle_credentials() -> Dict[str, Any]:
    """Normalize environment secrets into standard Kaggle locations and env vars."""
    presence = {}
    for k in SECRET_ENV_KEYS:
        val = (os.environ.get(k) or "").strip()
        presence[k] = {"present": bool(val), "length": len(val)}

    kaggle_dir = Path.home() / ".kaggle"
    kaggle_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(kaggle_dir, 0o700)

    api_token = (
        os.environ.get("SEC_KAGGLE_API_TOKEN")
        or os.environ.get("SEC_KAGGLE_ACCESS_TOKEN")
        or os.environ.get("SEC_KAGGLE_TOKEN")
        or os.environ.get("KAGGLE_API_TOKEN")
        or ""
    ).strip()

    username = (
        os.environ.get("SEC_KAGGLE_USERNAME")
        or os.environ.get("KAGGLE_USERNAME")
        or ""
    ).strip()

    key = (
        os.environ.get("SEC_KAGGLE_KEY")
        or os.environ.get("KAGGLE_KEY")
        or ""
    ).strip()

    raw_json = (os.environ.get("SEC_KAGGLE_JSON") or "").strip()
    if raw_json:
        try:
            parsed = json.loads(raw_json)
            if isinstance(parsed, dict):
                if not username and parsed.get("username"):
                    username = str(parsed["username"]).strip()
                if not key and parsed.get("key"):
                    key = str(parsed["key"]).strip()
                if not api_token and parsed.get("token"):
                    api_token = str(parsed["token"]).strip()
        except Exception:
            # Might be a raw token string placed in KAGGLE_JSON
            if not api_token:
                api_token = raw_json

    # Handle case where a modern KGAT_ token was stored in KAGGLE_KEY
    if key.startswith("KGAT_") and not api_token:
        api_token = key

    mode_configured = "none"
    if api_token:
        os.environ["KAGGLE_API_TOKEN"] = api_token
        token_file = kaggle_dir / "access_token"
        token_file.write_text(api_token, encoding="utf-8")
        os.chmod(token_file, 0o600)
        mode_configured = "access_token"

    if username and key and not key.startswith("KGAT_"):
        os.environ["KAGGLE_USERNAME"] = username
        os.environ["KAGGLE_KEY"] = key
        json_file = kaggle_dir / "kaggle.json"
        json_file.write_text(
            json.dumps({"username": username, "key": key}),
            encoding="utf-8",
        )
        os.chmod(json_file, 0o600)
        mode_configured = "both" if mode_configured == "access_token" else "legacy_key"

    return {
        "secret_presence": presence,
        "mode_configured": mode_configured,
    }


def get_kaggle_api() -> Tuple[Optional[Any], Dict[str, Any]]:
    """Initialize and authenticate KaggleApi safely without SystemExit."""
    info = setup_kaggle_credentials()
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    authenticated = False
    auth_error = None
    try:
        api.authenticate()
        authenticated = True
    except SystemExit as exc:
        auth_error = f"SystemExit({exc.code})"
    except Exception as exc:
        auth_error = f"{type(exc).__name__}: {exc}"

    info["authenticated"] = authenticated
    info["auth_error"] = auth_error
    return (api if authenticated else None), info


if __name__ == "__main__":
    _, status = get_kaggle_api()
    print(json.dumps(status, indent=2))
