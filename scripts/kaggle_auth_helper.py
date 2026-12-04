#!/usr/bin/env python3
"""Helper to configure Kaggle credentials from any GitHub Actions secret convention."""
import json
import os
import pathlib
from typing import Dict, Tuple


def setup_kaggle_credentials() -> Dict[str, bool]:
    """Configure ~/.kaggle/access_token and/or ~/.kaggle/kaggle.json before importing kaggle."""
    kaggle_dir = pathlib.Path.home() / ".kaggle"
    kaggle_dir.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(kaggle_dir, 0o700)
    except OSError:
        pass

    present = {}
    for var in [
        "KAGGLE_API_TOKEN_RAW",
        "KAGGLE_TOKEN_RAW",
        "KAGGLE_ACCESS_TOKEN_RAW",
        "KAGGLE_USERNAME_RAW",
        "KAGGLE_KEY_RAW",
        "KAGGLE_JSON_RAW",
        "KAGGLE_API_TOKEN",
        "KAGGLE_USERNAME",
        "KAGGLE_KEY",
    ]:
        val = (os.environ.get(var) or "").strip()
        present[var] = bool(val)

    print("[auth] Non-empty credential env vars:", {k: v for k, v in present.items() if v})

    # 1. Check JSON blob secrets
    for json_var in ["KAGGLE_JSON_RAW", "KAGGLE_API_TOKEN_RAW", "KAGGLE_TOKEN_RAW", "KAGGLE_KEY_RAW"]:
        raw = (os.environ.get(json_var) or "").strip()
        if raw.startswith("{") and raw.endswith("}"):
            try:
                parsed = json.loads(raw)
                if "username" in parsed and "key" in parsed:
                    kj = kaggle_dir / "kaggle.json"
                    kj.write_text(json.dumps({"username": parsed["username"], "key": parsed["key"]}))
                    os.chmod(kj, 0o600)
                    os.environ["KAGGLE_USERNAME"] = str(parsed["username"])
                    os.environ["KAGGLE_KEY"] = str(parsed["key"])
                    print(f"[auth] Configured kaggle.json from JSON in {json_var}")
                if "token" in parsed:
                    tok = str(parsed["token"]).strip()
                    os.environ["KAGGLE_API_TOKEN"] = tok
                    at = kaggle_dir / "access_token"
                    at.write_text(tok)
                    os.chmod(at, 0o600)
                    print(f"[auth] Configured access_token from JSON in {json_var}")
            except Exception as exc:
                print(f"[auth] Could not parse JSON from {json_var}: {type(exc).__name__}")

    # 2. Check bearer/access token secrets (e.g., KGAT_...)
    for tok_var in ["KAGGLE_API_TOKEN_RAW", "KAGGLE_TOKEN_RAW", "KAGGLE_ACCESS_TOKEN_RAW", "KAGGLE_API_TOKEN"]:
        tok = (os.environ.get(tok_var) or "").strip()
        if tok and not tok.startswith("{"):
            os.environ["KAGGLE_API_TOKEN"] = tok
            at = kaggle_dir / "access_token"
            at.write_text(tok)
            os.chmod(at, 0o600)
            print(f"[auth] Configured KAGGLE_API_TOKEN and ~/.kaggle/access_token from {tok_var}")
            break

    # 3. Check if KAGGLE_KEY_RAW is actually a KGAT_ bearer token
    key_raw = (os.environ.get("KAGGLE_KEY_RAW") or os.environ.get("KAGGLE_KEY") or "").strip()
    user_raw = (os.environ.get("KAGGLE_USERNAME_RAW") or os.environ.get("KAGGLE_USERNAME") or "").strip()
    if key_raw.startswith("KGAT_") and not os.environ.get("KAGGLE_API_TOKEN"):
        os.environ["KAGGLE_API_TOKEN"] = key_raw
        at = kaggle_dir / "access_token"
        at.write_text(key_raw)
        os.chmod(at, 0o600)
        print("[auth] Detected KGAT_ token in KAGGLE_KEY; configured access_token")

    # 4. Configure legacy username + key if available
    if user_raw and key_raw and not key_raw.startswith("{"):
        os.environ["KAGGLE_USERNAME"] = user_raw
        os.environ["KAGGLE_KEY"] = key_raw
        kj = kaggle_dir / "kaggle.json"
        kj.write_text(json.dumps({"username": user_raw, "key": key_raw}))
        os.chmod(kj, 0o600)
        print("[auth] Configured legacy KAGGLE_USERNAME + KAGGLE_KEY and ~/.kaggle/kaggle.json")

    return present


def get_authenticated_api():
    setup_kaggle_credentials()
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()
    print("[auth] Successfully authenticated with Kaggle API!")
    return api
