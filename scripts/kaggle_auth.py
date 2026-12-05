#!/usr/bin/env python3
"""Kaggle credential & client helper for GitHub Actions.

1. Inspects ALL_SECRETS_JSON / ALL_VARS_JSON key names (NEVER values!) to detect
   any Kaggle secret regardless of naming convention.
2. Supports authenticated KaggleApi AND anonymous fallback (via KaggleClient,
   kagglehub, and XSRF web RPCs) when downloading public kernels, logs, outputs,
   leaderboards, and datasets.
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


def _write_access_token(kaggle_dir: Path, tok: str) -> None:
    os.environ["KAGGLE_API_TOKEN"] = tok
    tf = kaggle_dir / "access_token"
    tf.write_text(tok, encoding="utf-8")
    os.chmod(tf, 0o600)


def _write_legacy_key(kaggle_dir: Path, username: str, key: str) -> None:
    os.environ["KAGGLE_USERNAME"] = username
    os.environ["KAGGLE_KEY"] = key
    kj = kaggle_dir / "kaggle.json"
    kj.write_text(json.dumps({"username": username, "key": key}), encoding="utf-8")
    os.chmod(kj, 0o600)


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

    secrets_map: dict = {}
    vars_map: dict = {}
    raw_sec = os.environ.get("ALL_SECRETS_JSON", "").strip()
    if raw_sec:
        try:
            parsed_s = json.loads(raw_sec)
            if isinstance(parsed_s, dict):
                secrets_map = {k: str(v) for k, v in parsed_s.items() if v is not None and k != "github_token"}
        except Exception:
            pass
    raw_vars = os.environ.get("ALL_VARS_JSON", "").strip()
    if raw_vars:
        try:
            parsed_v = json.loads(raw_vars)
            if isinstance(parsed_v, dict):
                vars_map = {k: str(v) for k, v in parsed_v.items() if v is not None}
        except Exception:
            pass

    safe_sec_keys = sorted([k for k in secrets_map.keys() if k.upper() != "GITHUB_TOKEN"])
    safe_var_keys = sorted(list(vars_map.keys()))
    print(f"[kaggle_auth] Available non-GitHub secret keys: {safe_sec_keys}")
    print(f"[kaggle_auth] Available repo variable keys: {safe_var_keys}")

    combined = {}
    combined.update(vars_map)
    combined.update(secrets_map)

    # Check direct env vars too
    for env_k in (
        "KAGGLE_API_TOKEN",
        "KAGGLE_USERNAME",
        "KAGGLE_KEY",
        "KAGGLE_TOKEN",
        "KAGGLE_ACCESS_TOKEN",
        "KAGGLE_JSON",
    ):
        v = os.environ.get(env_k, "").strip()
        if v and env_k not in combined:
            combined[env_k] = v

    # 1. Check any JSON or KGAT_ value across all non-GitHub secrets/vars
    for k, val in combined.items():
        if k.upper() == "GITHUB_TOKEN" or not val.strip():
            continue
        s = val.strip()
        if s.startswith("KGAT_"):
            _write_access_token(kaggle_dir, s)
            return ("access_token", f"{k}:kgat")
        parsed = _try_parse_json(s) or _try_decode_base64_json(s)
        if parsed:
            if "token" in parsed and str(parsed["token"]).strip():
                _write_access_token(kaggle_dir, str(parsed["token"]).strip())
                return ("access_token", f"{k}:json.token")
            if "username" in parsed and "key" in parsed:
                u = str(parsed["username"]).strip()
                kv = str(parsed["key"]).strip()
                if kv.startswith("KGAT_"):
                    _write_access_token(kaggle_dir, kv)
                    return ("access_token", f"{k}:json.kgat")
                _write_legacy_key(kaggle_dir, u, kv)
                return ("legacy_apikey", f"{k}:json.username_key")

    # 2. Check standard username + key pairs (case-insensitive)
    upper_map = {k.upper(): (k, v.strip()) for k, v in combined.items() if v.strip()}
    u_entry = upper_map.get("KAGGLE_USERNAME") or upper_map.get("KAGGLE_USER")
    k_entry = upper_map.get("KAGGLE_KEY") or upper_map.get("KAGGLE_API_KEY")
    if u_entry and k_entry:
        _write_legacy_key(kaggle_dir, u_entry[1], k_entry[1])
        return ("legacy_apikey", f"{u_entry[0]}+{k_entry[0]}")

    for tok_name in ("KAGGLE_API_TOKEN", "KAGGLE_TOKEN", "KAGGLE_ACCESS_TOKEN"):
        if tok_name in upper_map:
            _write_access_token(kaggle_dir, upper_map[tok_name][1])
            return ("access_token", upper_map[tok_name][0])

    return ("anonymous", "public_anonymous_fallback")


def get_kaggle_api(require_auth: bool = False):
    """Return `(api, auth_mode)` where `api` works both authenticated and anonymously."""
    mode, source = setup_kaggle_credentials()
    print(f"[kaggle_auth] Credential mode={mode}, source={source}")
    if require_auth and mode == "anonymous":
        raise RuntimeError(
            "Authenticated Kaggle credentials are required for this operation, "
            "but no Kaggle secrets/variables were found in GitHub Actions."
        )
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api._load_config()
    if mode != "anonymous":
        api.authenticate()
    else:
        api._authenticated = True
    return api, mode
