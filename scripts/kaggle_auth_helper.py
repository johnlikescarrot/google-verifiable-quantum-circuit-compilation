#!/usr/bin/env python3
"""Helper to configure Kaggle credentials from any GitHub Actions secret/variable or fall back to anonymous."""
import json
import os
import pathlib
from typing import Any, Dict, Tuple


def setup_kaggle_credentials() -> Dict[str, Any]:
    """Configure ~/.kaggle/access_token and/or ~/.kaggle/kaggle.json before importing kaggle."""
    kaggle_dir = pathlib.Path.home() / ".kaggle"
    kaggle_dir.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(kaggle_dir, 0o700)
    except OSError:
        pass

    merged_kv: Dict[str, str] = {}

    for blob_env, label in [("ALL_VARS_JSON", "vars"), ("ALL_SECRETS_JSON", "secrets")]:
        raw_blob = (os.environ.get(blob_env) or "").strip()
        if raw_blob.startswith("{"):
            try:
                d = json.loads(raw_blob)
                if isinstance(d, dict):
                    non_gh_keys = [k for k in d.keys() if k.lower() != "github_token" and d.get(k)]
                    print(f"[auth] Available non-empty {label} keys: {non_gh_keys}")
                    for k, v in d.items():
                        if k.lower() != "github_token" and isinstance(v, str) and v.strip():
                            merged_kv[k] = v.strip()
            except Exception as exc:
                print(f"[auth] Could not parse {blob_env}: {type(exc).__name__}")

    for k, v in os.environ.items():
        if "KAGGLE" in k.upper() and k not in ("ALL_SECRETS_JSON", "ALL_VARS_JSON") and v.strip():
            merged_kv[k] = v.strip()

    configured_mode = "none"

    # 1. Inspect any JSON value containing username/key or token
    for k, val in list(merged_kv.items()):
        if val.startswith("{") and val.endswith("}"):
            try:
                parsed = json.loads(val)
                if isinstance(parsed, dict):
                    if "username" in parsed and "key" in parsed:
                        kj = kaggle_dir / "kaggle.json"
                        kj.write_text(json.dumps({"username": parsed["username"], "key": parsed["key"]}))
                        os.chmod(kj, 0o600)
                        os.environ["KAGGLE_USERNAME"] = str(parsed["username"])
                        os.environ["KAGGLE_KEY"] = str(parsed["key"])
                        configured_mode = f"json_legacy({k})"
                        print(f"[auth] Configured kaggle.json from {k}")
                    if "token" in parsed:
                        tok = str(parsed["token"]).strip()
                        os.environ["KAGGLE_API_TOKEN"] = tok
                        at = kaggle_dir / "access_token"
                        at.write_text(tok)
                        os.chmod(at, 0o600)
                        configured_mode = f"json_token({k})"
                        print(f"[auth] Configured access_token from {k}")
            except Exception:
                pass

    # 2. Inspect any KGAT_ token or explicit TOKEN secret
    for k, val in merged_kv.items():
        ku = k.upper()
        if val.startswith("KGAT_") or ("TOKEN" in ku and "GITHUB" not in ku and not val.startswith("{")):
            os.environ["KAGGLE_API_TOKEN"] = val
            at = kaggle_dir / "access_token"
            at.write_text(val)
            os.chmod(at, 0o600)
            configured_mode = f"bearer_token({k})"
            print(f"[auth] Configured KAGGLE_API_TOKEN & access_token from {k}")
            break

    # 3. Inspect username + key pairs
    found_user = None
    found_key = None
    for k, val in merged_kv.items():
        ku = k.upper()
        if "USER" in ku and not val.startswith("{"):
            found_user = val
        elif ("KEY" in ku or "PASS" in ku or "SECRET" in ku) and not val.startswith("{") and not val.startswith("KGAT_"):
            found_key = val

    if found_user and found_key:
        os.environ["KAGGLE_USERNAME"] = found_user
        os.environ["KAGGLE_KEY"] = found_key
        kj = kaggle_dir / "kaggle.json"
        kj.write_text(json.dumps({"username": found_user, "key": found_key}))
        os.chmod(kj, 0o600)
        if configured_mode == "none":
            configured_mode = "legacy_user_key"
        print("[auth] Configured legacy KAGGLE_USERNAME + KAGGLE_KEY")

    return {"configured_mode": configured_mode, "detected_keys": [k for k in merged_kv.keys()]}


def get_kaggle_api_and_status() -> Tuple[Any, bool, Dict[str, Any]]:
    info = setup_kaggle_credentials()
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api._load_config()
    is_auth = False
    try:
        if api._authenticate_with_access_token() or api._authenticate_with_legacy_apikey() or api._authenticate_with_oauth_creds():
            api._authenticated = True
            is_auth = True
            print("[auth] KaggleApi authenticated=True!")
        else:
            print("[auth] No Kaggle credentials active; proceeding with anonymous KaggleClient + kagglehub + web RPC!")
    except SystemExit:
        print("[auth] SystemExit caught during auth; proceeding with anonymous KaggleClient + kagglehub + web RPC!")
    except Exception as exc:
        print(f"[auth] Auth check warning ({exc}); proceeding with anonymous KaggleClient + kagglehub + web RPC!")
    return api, is_auth, info
