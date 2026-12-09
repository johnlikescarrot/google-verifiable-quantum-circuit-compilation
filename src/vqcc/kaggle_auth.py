"""Make ``KAGGLE_API_TOKEN`` work for *both* Kaggle transports.

Two different things call Kaggle in this repository:

* ``vqcc.probe_kaggle`` speaks REST directly (``Authorization: Bearer <token>``);
* ``vqcc.kaggle_client`` / ``vqcc.arena_submit`` use the official ``kaggle``
  SDK, whose ``KaggleApi.authenticate()`` resolves credentials from
  ``KAGGLE_API_TOKEN``… **only when the SDK version understands it**.

That broke a run: `Arena Solve` 48322633098 (2026-12-09) had a valid
``KAGGLE_API_TOKEN`` in the environment (GitHub masks it as ``***``) and still
died in 1 s inside ``authenticate()`` with::

    Authentication required to call the Kaggle API.
    ...  Option A: export KAGGLE_API_TOKEN=...
    ...  Option B: Save the token to ~/.kaggle/access_token

i.e. the installed SDK recognised the variable as documentation but did not
consume it from the environment, and the essentials download aborted the whole
job before any archive could be built.

:func:`ensure_kaggle_credentials` makes the environment self-consistent before
any SDK call, without ever printing the token:

1. If ``KAGGLE_API_TOKEN`` is set and ``~/.kaggle/access_token`` is missing (or
   holds different bytes), write it there with ``0600``.
2. If legacy ``KAGGLE_USERNAME``/``KAGGLE_KEY`` are absent but a
   ``~/.kaggle/kaggle.json`` exists, leave it alone (the SDK prefers it).
3. Never write a token into the repository working tree — only ``$HOME``.

:func:`auth_diagnose` returns a redacted report so a workflow can log *which*
credential source the SDK will use, which is what was missing when the failure
had to be bridged through ``fetch_run_log.yml``.
"""

from __future__ import annotations

import json
import os
import stat
from pathlib import Path
from typing import Any


def access_token_path(home: Path | None = None) -> Path:
    """``~/.kaggle/access_token`` — the SDK's token file location."""
    root = Path(home) if home is not None else Path(os.path.expanduser("~"))
    return root / ".kaggle" / "access_token"


def kaggle_json_path(home: Path | None = None) -> Path:
    root = Path(home) if home is not None else Path(os.path.expanduser("~"))
    return root / ".kaggle" / "kaggle.json"


def ensure_kaggle_credentials(
    *,
    token: str | None = None,
    home: Path | None = None,
    write: bool = True,
) -> dict[str, Any]:
    """Materialise the env token where the SDK looks for it. Returns a report."""
    env_token = (token if token is not None else os.environ.get("KAGGLE_API_TOKEN", "")).strip()
    target = access_token_path(home)
    report: dict[str, Any] = {
        "env_token_present": bool(env_token),
        "env_token_len": len(env_token) if env_token else 0,
        "access_token_path": str(target),
        "access_token_present": target.is_file(),
        "access_token_written": False,
        "kaggle_json_present": kaggle_json_path(home).is_file(),
        "legacy_env_present": bool(
            os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY")
        ),
    }
    if not env_token:
        return report

    existing = None
    if target.is_file():
        try:
            existing = target.read_text(encoding="utf-8").strip()
        except OSError:
            existing = None
    if existing == env_token:
        report["access_token_present"] = True
        return report
    if not write:
        return report

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(env_token + "\n", encoding="utf-8")
    try:
        target.chmod(stat.S_IRUSR | stat.S_IWUSR)  # 0600
    except OSError:  # pragma: no cover - exotic filesystems
        pass
    report["access_token_present"] = True
    report["access_token_written"] = True
    return report


def auth_diagnose(*, home: Path | None = None) -> dict[str, Any]:
    """A redacted view of every credential source the SDK may consult."""
    out: dict[str, Any] = {
        "env_token_present": bool(os.environ.get("KAGGLE_API_TOKEN", "").strip()),
        "legacy_env_present": bool(
            os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY")
        ),
        "access_token_present": access_token_path(home).is_file(),
        "kaggle_json_present": kaggle_json_path(home).is_file(),
    }
    kj = kaggle_json_path(home)
    if out["kaggle_json_present"]:
        try:
            data = json.loads(kj.read_text(encoding="utf-8"))
            out["kaggle_json_keys"] = sorted(data) if isinstance(data, dict) else None
        except Exception:
            out["kaggle_json_keys"] = None
    try:
        import kaggle  # noqa: PLC0415

        out["kaggle_sdk_version"] = getattr(kaggle, "__version__", None)
    except Exception:
        out["kaggle_sdk_version"] = None
    return out


def authenticate(api: Any | None = None) -> Any:
    """Authenticate a ``KaggleApi`` after making the environment self-consistent."""
    ensure_kaggle_credentials()
    if api is None:
        from kaggle.api.kaggle_api_extended import KaggleApi  # noqa: PLC0415

        api = KaggleApi()
    api.authenticate()
    return api
