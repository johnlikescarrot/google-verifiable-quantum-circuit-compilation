#!/usr/bin/env python3
"""Kaggle credential setup helper for GitHub Actions.

Supports both Kaggle Access Tokens (KGAT_... / KAGGLE_API_TOKEN) and legacy
API keys (KAGGLE_USERNAME + KAGGLE_KEY / kaggle.json), without ever printing
secret values.
"""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
from typing import Tuple


def _try_parse_json(raw: str) -> dict | None:
    s = raw.strip()
    if not s:
        return None
    if s.startswith("{") and s.endswith("}"):
        try:
            obj = json.loads(s)
            if isinstance(obj, dict):
                return obj
        except Exception:
            return None
    return None


def _try_decode_base64_json(raw: str) -> dict | None:
    s = raw.strip()
    if not s or s.startswith("{") or s.startswith("KGAT_"):
        return None
    try:
        decoded = base64.b64decode(s, validate=True).decode("utf-8")
        return _try_parse_json(decoded)
    except Exception:
        return None


def setup_kaggle_credentials() -> Tuple[str, str]:
    """Configure environment and ~/.kaggle files before importing kaggle.

    Returns:
        (auth_mode, source_label) without exposing any secret values.
    """
    kaggle_dir = Path.home() / ".kaggle"
    kaggle_dir.mkdir(mode=0o700, exist_ok=True)
    try:
        os.chmod(kaggle_dir, 0o700)
    except OSError:
        pass

    env_candidates = [
        ("KAGGLE_API_TOKEN_SECRET", os.environ.get("KAGGLE_API_TOKEN_SECRET", "").strip()),
        ("KAGGLE_TOKEN_SECRET", os.environ.get("KAGGLE_TOKEN_SECRET", "").strip()),
        ("KAGGLE_ACCESS_TOKEN_SECRET", os.environ.get("KAGGLE_ACCESS_TOKEN_SECRET", "").strip()),
        ("KAGGLE_JSON_SECRET", os.environ.get("KAGGLE_JSON_SECRET", "").strip()),
        ("KAGGLE_CONFIG_BASE64_SECRET", os.environ.get("KAGGLE_CONFIG_BASE64_SECRET", "").strip()),
        ("KAGGLE_API_TOKEN", os.environ.get("KAGGLE_API_TOKEN", "").strip()),
    ]

    username = (
        os.environ.get("KAGGLE_USERNAME_SECRET", "").strip()
        or os.environ.get("KAGGLE_USERNAME", "").strip()
    )
    key = (
        os.environ.get("KAGGLE_KEY_SECRET", "").strip()
        or os.environ.get("KAGGLE_KEY", "").strip()
    )

    # 1. Check if any candidate contains JSON (raw or base64)
    for label, val in env_candidates + [("KAGGLE_KEY_SECRET", key)]:
        if not val:
            continue
        parsed = _try_parse_json(val) or _try_decode_base64_json(val)
        if parsed:
            if "token" in parsed and str(parsed["token"]).strip():
                tok = str(parsed["token"]).strip()
                os.environ["KAGGLE_API_TOKEN"] = tok
                token_file = kaggle_dir / "access_token"
                token_file.write_text(tok, encoding="utf-8")
                os.chmod(token_file, 0o600)
                return ("access_token", f"{label}:json.token")
            if "username" in parsed and "key" in parsed:
                u = str(parsed["username"]).strip()
                k = str(parsed["key"]).strip()
                if k.startswith("KGAT_"):
                    os.environ["KAGGLE_API_TOKEN"] = k
                    token_file = kaggle_dir / "access_token"
                    token_file.write_text(k, encoding="utf-8")
                    os.chmod(token_file, 0o600)
                    return ("access_token", f"{label}:json.kgat")
                os.environ["KAGGLE_USERNAME"] = u
                os.environ["KAGGLE_KEY"] = k
                kj = kaggle_dir / "kaggle.json"
                kj.write_text(json.dumps({"username": u, "key": k}), encoding="utf-8")
                os.chmod(kj, 0o600)
                return ("legacy_apikey", f"{label}:json.username_key")

    # 2. Check explicit access token (KGAT_... or KAGGLE_API_TOKEN_SECRET)
    for label, val in env_candidates:
        if val:
            os.environ["KAGGLE_API_TOKEN"] = val
            token_file = kaggle_dir / "access_token"
            token_file.write_text(val, encoding="utf-8")
            os.chmod(token_file, 0o600)
            return ("access_token", label)

    # 3. Check if KAGGLE_KEY itself is actually a KGAT_ access token
    if key.startswith("KGAT_"):
        os.environ["KAGGLE_API_TOKEN"] = key
        token_file = kaggle_dir / "access_token"
        token_file.write_text(key, encoding="utf-8")
        os.chmod(token_file, 0o600)
        return ("access_token", "KAGGLE_KEY_SECRET:kgat")

    # 4. Legacy username + key
    if username and key:
        os.environ["KAGGLE_USERNAME"] = username
        os.environ["KAGGLE_KEY"] = key
        kj = kaggle_dir / "kaggle.json"
        kj.write_text(json.dumps({"username": username, "key": key}), encoding="utf-8")
        os.chmod(kj, 0o600)
        return ("legacy_apikey", "KAGGLE_USERNAME+KAGGLE_KEY")

    return ("none", "no_credentials_found")


def get_authenticated_api():
    mode, source = setup_kaggle_credentials()
    print(f"[kaggle_auth] Credential mode={mode}, source={source}")
    if mode == "none":
        raise RuntimeError(
            "No Kaggle credentials found in GitHub Secrets "
            "(checked KAGGLE_API_TOKEN, KAGGLE_USERNAME/KAGGLE_KEY, KAGGLE_TOKEN, KAGGLE_JSON)."
        )
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()
    return api
