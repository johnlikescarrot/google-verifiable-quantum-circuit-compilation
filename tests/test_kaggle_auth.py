"""Tests for the Kaggle credential plumbing (pure: no network, no real token)."""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

from vqcc import kaggle_auth as ka


def test_writes_access_token_when_only_the_env_var_is_set(tmp_path: Path) -> None:
    report = ka.ensure_kaggle_credentials(token="KGAT_example_token_123", home=tmp_path)
    target = tmp_path / ".kaggle" / "access_token"
    assert target.is_file()
    assert target.read_text(encoding="utf-8").strip() == "KGAT_example_token_123"
    assert report["access_token_written"] is True
    assert report["env_token_len"] == len("KGAT_example_token_123")
    # never store the token in a world-readable file
    if os.name == "posix":
        mode = stat.S_IMODE(target.stat().st_mode)
        assert mode == 0o600


def test_is_idempotent_and_leaves_a_matching_file_alone(tmp_path: Path) -> None:
    ka.ensure_kaggle_credentials(token="tok", home=tmp_path)
    first = (tmp_path / ".kaggle" / "access_token").stat().st_mtime_ns
    report = ka.ensure_kaggle_credentials(token="tok", home=tmp_path)
    assert report["access_token_written"] is False
    assert (tmp_path / ".kaggle" / "access_token").stat().st_mtime_ns == first


def test_rewrites_a_stale_file(tmp_path: Path) -> None:
    target = tmp_path / ".kaggle" / "access_token"
    target.parent.mkdir(parents=True)
    target.write_text("old-token\n", encoding="utf-8")
    report = ka.ensure_kaggle_credentials(token="new-token", home=tmp_path)
    assert report["access_token_written"] is True
    assert target.read_text(encoding="utf-8").strip() == "new-token"


def test_does_nothing_without_a_token(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("KAGGLE_API_TOKEN", raising=False)
    report = ka.ensure_kaggle_credentials(home=tmp_path)
    assert report["env_token_present"] is False
    assert not (tmp_path / ".kaggle" / "access_token").exists()


def test_dry_run_never_writes(tmp_path: Path) -> None:
    report = ka.ensure_kaggle_credentials(token="tok", home=tmp_path, write=False)
    assert report["access_token_written"] is False
    assert not (tmp_path / ".kaggle" / "access_token").exists()


def test_diagnose_never_returns_the_token(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    secret = "KGAT_super_secret_value"
    monkeypatch.setenv("KAGGLE_API_TOKEN", secret)
    monkeypatch.setenv("KAGGLE_USERNAME", "someone")
    monkeypatch.setenv("KAGGLE_KEY", "legacy-key")
    ka.ensure_kaggle_credentials(token=secret, home=tmp_path)
    diag = ka.auth_diagnose(home=tmp_path)
    blob = repr(diag)
    assert secret not in blob
    assert "legacy-key" not in blob
    assert diag["env_token_present"] is True
    assert diag["access_token_present"] is True
    assert diag["legacy_env_present"] is True


def test_kaggle_json_is_reported_not_modified(tmp_path: Path) -> None:
    kj = tmp_path / ".kaggle" / "kaggle.json"
    kj.parent.mkdir(parents=True)
    kj.write_text('{"username": "u", "key": "k"}', encoding="utf-8")
    diag = ka.auth_diagnose(home=tmp_path)
    assert diag["kaggle_json_present"] is True
    assert diag["kaggle_json_keys"] == ["key", "username"]
    assert kj.read_text(encoding="utf-8") == '{"username": "u", "key": "k"}'


def test_kaggle_client_authenticate_calls_the_helper(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """`KaggleClient.authenticate()` must materialise the token before the SDK."""
    from vqcc import kaggle_client

    calls: dict[str, object] = {}

    def fake_ensure(*, token: str | None = None, home: Path | None = None, write: bool = True) -> dict:
        calls["token"] = token
        return {"env_token_present": True}

    monkeypatch.setattr(ka, "ensure_kaggle_credentials", fake_ensure)
    monkeypatch.setenv("KAGGLE_API_TOKEN", "env-token")

    class FakeApi:
        authenticated = False

        def authenticate(self) -> None:
            FakeApi.authenticated = True

    import sys
    import types

    fake_mod = types.ModuleType("kaggle.api.kaggle_api_extended")
    fake_mod.KaggleApi = FakeApi  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "kaggle.api.kaggle_api_extended", fake_mod)

    client = kaggle_client.KaggleClient(work_dir=tmp_path)
    api = client.authenticate()
    assert api is not None and FakeApi.authenticated is True
    assert calls["token"] == "env-token"
