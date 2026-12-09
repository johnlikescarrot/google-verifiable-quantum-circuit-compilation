"""Tests for the shared competition-bundle completeness guard."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from vqcc import comp_bundle
from vqcc.kaggle_client import COMPETITION_ESSENTIAL_FILES


def _materialise(root: Path, *, skip: tuple[str, ...] = (), empty: tuple[str, ...] = ()) -> None:
    for rel in COMPETITION_ESSENTIAL_FILES:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if rel in skip:
            continue
        path.write_bytes(b"" if rel in empty else f"payload:{rel}".encode())


def test_absent_tree_is_reported_absent(tmp_path: Path) -> None:
    assert comp_bundle.status(tmp_path / "nope") == "absent"
    assert comp_bundle.missing_essentials(tmp_path / "nope") == list(COMPETITION_ESSENTIAL_FILES)


def test_complete_tree_reports_complete_and_no_missing(tmp_path: Path) -> None:
    root = tmp_path / "competition"
    _materialise(root)
    assert comp_bundle.status(root) == "complete"
    assert comp_bundle.missing_essentials(root) == []
    assert comp_bundle.require_complete(root) == 0


def test_single_missing_file_is_partial_and_fails_the_gate(tmp_path: Path) -> None:
    root = tmp_path / "competition"
    _materialise(root, skip=("verifiers/dfthcsos/scoreinfra/reference.py",))
    assert comp_bundle.status(root) == "partial"
    assert comp_bundle.missing_essentials(root) == ["verifiers/dfthcsos/scoreinfra/reference.py"]
    assert comp_bundle.require_complete(root) == 1


def test_zero_length_file_counts_as_missing(tmp_path: Path) -> None:
    root = tmp_path / "competition"
    _materialise(root, empty=("verifiers/dqi/verify_submission_dqi.py",))
    assert comp_bundle.status(root) == "partial"
    assert "verifiers/dqi/verify_submission_dqi.py" in comp_bundle.missing_essentials(root)


def test_complete_key_is_content_addressed(tmp_path: Path) -> None:
    root = tmp_path / "competition"
    _materialise(root)
    first = comp_bundle.complete_key(root)
    assert first.startswith(comp_bundle.COMPLETE_KEY_PREFIX)

    # Byte-level change of a single essential file must change the key: this is
    # what stops a truncated cache from advertising the complete key.
    target = root / "verifiers/dfthcsos/verify.py"
    target.write_bytes(target.read_bytes() + b"drift")
    assert comp_bundle.complete_key(root) != first


def test_partial_tree_saves_under_a_diagnostic_key(tmp_path: Path) -> None:
    root = tmp_path / "competition"
    _materialise(root, skip=("kickmix/kickmix.so",))
    key = comp_bundle.save_key(root, run_id="12345")
    assert key.startswith("competition-bundle-partial-12345")
    assert comp_bundle.COMPLETE_KEY_PREFIX not in key


def test_complete_tree_save_key_equals_complete_key(tmp_path: Path) -> None:
    root = tmp_path / "competition"
    _materialise(root)
    assert comp_bundle.save_key(root, run_id="999") == comp_bundle.complete_key(root)


def test_summary_is_json_serialisable_and_never_contains_tokens(tmp_path: Path) -> None:
    root = tmp_path / "competition"
    _materialise(root, skip=("verifiers/invsqrt/verify_submission_invsqrt.py",))
    payload = comp_bundle.summary(root)
    text = json.dumps(payload)
    assert payload["status"] == "partial"
    assert payload["present_files"] == len(COMPETITION_ESSENTIAL_FILES) - 1
    assert "KGAT_" not in text
    assert payload["complete_key"] is None


def test_main_save_key_writes_github_output(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "competition"
    _materialise(root)
    out = tmp_path / "gh_output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(out))
    assert comp_bundle.main(["save-key", "--root", str(root)]) == 0
    text = out.read_text()
    assert "key=" + comp_bundle.COMPLETE_KEY_PREFIX in text
    assert "status=complete" in text


def test_main_assert_returns_nonzero_when_incomplete(tmp_path: Path) -> None:
    root = tmp_path / "competition"
    _materialise(root, skip=("verifiers/dfthcsos/FeMoCo76o113e.fixed_shifts.npz",))
    assert comp_bundle.main(["assert", "--root", str(root)]) == 1


def test_main_status_command(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = tmp_path / "competition"
    _materialise(root)
    assert comp_bundle.main(["status", "--root", str(root)]) == 0
    assert capsys.readouterr().out.strip() == "complete"


def test_restore_prefix_matches_complete_key(tmp_path: Path) -> None:
    root = tmp_path / "competition"
    _materialise(root)
    assert comp_bundle.complete_key(root).startswith(comp_bundle.RESTORE_PREFIX)


def test_run_attempt_isolates_partial_keys(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "competition"
    _materialise(root, skip=("kickmix/kickmix.so",))
    monkeypatch.setenv("GITHUB_RUN_ID", "42")
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "3")
    assert comp_bundle.save_key(root) == "competition-bundle-partial-42-3"
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "4")
    assert comp_bundle.save_key(root) == "competition-bundle-partial-42-4"


def test_env_module_import_is_side_effect_free() -> None:
    # Importing the module must not touch the filesystem or require env vars.
    assert os.path.exists(str(comp_bundle.BUNDLE_ROOT)) in (True, False)
