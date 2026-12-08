"""Unit tests for vqcc.repo_sync."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
from typing import Sequence

import pytest

from vqcc.repo_sync import (
    CommandResult,
    FileSizeLimitError,
    MAX_GIT_FILE_BYTES,
    SYNC_STATUS_END,
    SYNC_STATUS_START,
    TARGET_GM_SCORE,
    SecretLeakError,
    render_sync_status_block,
    default_runner,
    pull_local_sync,
    scan_text_for_secrets,
    sync_repo_to_remote,
    update_readme_status,
    upload_submission_release,
    verify_staged_safe,
)


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout


def _init_repo_with_remote(tmp_path: Path) -> tuple[Path, Path]:
    remote = tmp_path / "remote.git"
    subprocess.run(
        ["git", "init", "--bare", "--initial-branch=main", str(remote)],
        check=True,
        capture_output=True,
    )
    local = tmp_path / "local"
    local.mkdir()
    _git(local, "init", "--initial-branch=main")
    _git(local, "config", "user.name", "Test Bot")
    _git(local, "config", "user.email", "test@example.com")
    (local / "README.md").write_text("# Test Repo\n", encoding="utf-8")
    _git(local, "add", "README.md")
    _git(local, "commit", "-m", "initial commit")
    _git(local, "remote", "add", "origin", str(remote))
    _git(local, "push", "-u", "origin", "main")
    return local, remote


def test_secret_scanner_detects_tokens_without_false_positives() -> None:
    assert scan_text_for_secrets("Use ${{ secrets.KAGGLE_API_TOKEN }} and KGAT_*") == []
    assert scan_text_for_secrets("token=KGAT_abcdef1234567890") == ["kaggle_api_token"]
    assert "github_pat" in scan_text_for_secrets("ghp_" + "a" * 30)
    assert "private_key_block" in scan_text_for_secrets(
        "-----BEGIN OPENSSH PRIVATE KEY-----\nabc"
    )


def test_verify_staged_safe_rejects_secrets_and_oversized_files(tmp_path: Path) -> None:
    local, _ = _init_repo_with_remote(tmp_path)
    assert MAX_GIT_FILE_BYTES == 95 * 1024 * 1024

    # 1. Secret leak detection
    leak_file = local / "analysis" / "bad.md"
    leak_file.parent.mkdir(parents=True, exist_ok=True)
    leak_file.write_text("oops KGAT_secretvalue1234567890\n", encoding="utf-8")
    _git(local, "add", "analysis/bad.md")

    with pytest.raises(SecretLeakError, match="Potential secret detected"):
        verify_staged_safe(local)
    # File must have been unstaged
    assert _git(local, "diff", "--cached", "--name-only").strip() == ""
    leak_file.unlink()

    # 2. Oversized file detection
    big_file = local / "analysis" / "huge.bin"
    big_file.write_bytes(b"x" * 2048)
    _git(local, "add", "analysis/huge.bin")

    with pytest.raises(FileSizeLimitError, match="exceed MAX_GIT_FILE_BYTES"):
        verify_staged_safe(local, max_file_bytes=1024)
    assert _git(local, "diff", "--cached", "--name-only").strip() == ""


def test_update_readme_status_is_idempotent(tmp_path: Path) -> None:
    readme = tmp_path / "README.md"
    readme.write_text("# Header\n\nBody text.\n", encoding="utf-8")
    state_path = tmp_path / "best_submission.json"
    state_path.write_text(
        json.dumps(
            {
                "competition": "google-verifiable-quantum-circuit-compilation",
                "best_kaggle_score": 35.52,
                "best_kaggle_ref": 59000001,
                "best_local_worst_salt_gm_score": 35.52,
                "best_local_default_salt_gm_score": 35.56,
                "best_submission_sha256": "deadbeef" * 8,
                "best_release_tag": "submission-deadbeefdead",
                "last_checked_utc": "2026-12-06T17:00:00Z",
                "history": [{"ref": 59000001}],
            }
        ),
        encoding="utf-8",
    )

    changed_1 = update_readme_status(readme, state_path)
    assert changed_1 is True
    text = readme.read_text(encoding="utf-8")
    assert SYNC_STATUS_START in text
    assert SYNC_STATUS_END in text
    assert "35.52" in text
    assert "submission-deadbeefdead" in text
    assert "| Target GM Score | `> 35.60678` |" in text
    assert "| Target Achieved | `NO` |" in text

    # Second call with unchanged state is a no-op
    assert update_readme_status(readme, state_path) is False


def test_readme_target_achievement_requires_strictly_beating_live_record() -> None:
    base_state = {
        "best_kaggle_score": TARGET_GM_SCORE,
        "best_kaggle_ref": 123,
        "history": [],
    }
    at_target = render_sync_status_block(base_state)
    assert "| Target Achieved | `NO` |" in at_target
    above_target = render_sync_status_block(
        {**base_state, "best_kaggle_score": TARGET_GM_SCORE + 0.00001}
    )
    assert "| Target Achieved | `YES` |" in above_target


def test_upload_submission_release_creates_and_clobbers(tmp_path: Path) -> None:
    zip_path = tmp_path / "artifacts" / "submission.zip"
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    payload = b"best-archive-content"
    zip_path.write_bytes(payload)
    sha = hashlib.sha256(payload).hexdigest()
    expected_tag = f"submission-{sha[:12]}"

    summary_path = tmp_path / "artifacts" / "verification_summary.json"
    summary_path.write_text("{}", encoding="utf-8")

    state_path = tmp_path / "state" / "best_submission.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(
        json.dumps(
            {
                "best_submission_sha256": sha,
                "best_release_tag": None,
                "best_local_worst_salt_gm_score": 35.45,
                "best_kaggle_score": 35.46,
                "best_kaggle_ref": 59000002,
            }
        ),
        encoding="utf-8",
    )

    gh_calls: list[list[str]] = []

    def runner_create(cmd: Sequence[str], cwd: Path) -> CommandResult:
        gh_calls.append(list(cmd))
        if cmd[:3] == ["gh", "release", "view"]:
            return CommandResult(1, "", "release not found")
        return CommandResult(0, "", "")

    tag = upload_submission_release(
        tmp_path,
        submission_zip_path=zip_path,
        state_path=state_path,
        summary_path=summary_path,
        runner=runner_create,
    )
    assert tag == expected_tag
    assert gh_calls[1][:4] == ["gh", "release", "create", expected_tag]
    saved = json.loads(state_path.read_text(encoding="utf-8"))
    assert saved["best_release_tag"] == expected_tag

    # Force upload when release already exists uses --clobber
    gh_calls.clear()

    def runner_existing(cmd: Sequence[str], cwd: Path) -> CommandResult:
        gh_calls.append(list(cmd))
        return CommandResult(0, "{}", "")

    tag2 = upload_submission_release(
        tmp_path,
        submission_zip_path=zip_path,
        state_path=state_path,
        summary_path=summary_path,
        force_upload=True,
        runner=runner_existing,
    )
    assert tag2 == expected_tag
    assert gh_calls[1][:4] == ["gh", "release", "upload", expected_tag]
    assert "--clobber" in gh_calls[1]


def test_sync_repo_to_remote_commits_skip_ci_and_retries_rebase(
    tmp_path: Path,
) -> None:
    local, remote = _init_repo_with_remote(tmp_path)

    # Create a concurrent commit on origin/main from a second clone so first push fails
    other = tmp_path / "other"
    subprocess.run(
        ["git", "clone", str(remote), str(other)], check=True, capture_output=True
    )
    _git(other, "config", "user.name", "Other")
    _git(other, "config", "user.email", "other@example.com")
    (other / "analysis").mkdir(exist_ok=True)
    (other / "analysis" / "ANALYSIS_REPORT.md").write_text("# Report\n", encoding="utf-8")
    _git(other, "add", "analysis/ANALYSIS_REPORT.md")
    _git(other, "commit", "-m", "remote update [skip ci]")
    _git(other, "push", "origin", "main")

    # Local creates state + zip and syncs
    zip_path = local / "artifacts" / "submission.zip"
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    zip_bytes = b"release-zip-bytes"
    zip_path.write_bytes(zip_bytes)
    sha = hashlib.sha256(zip_bytes).hexdigest()

    state_path = local / "state" / "best_submission.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(
        json.dumps(
            {
                "competition": "google-verifiable-quantum-circuit-compilation",
                "best_kaggle_score": 35.50,
                "best_kaggle_ref": 59000100,
                "best_local_worst_salt_gm_score": 35.48,
                "best_local_default_salt_gm_score": 35.51,
                "best_submission_sha256": sha,
                "best_release_tag": None,
                "last_checked_utc": "2026-12-06T18:00:00Z",
                "history": [{"ref": 59000100}],
            }
        ),
        encoding="utf-8",
    )

    gh_calls: list[list[str]] = []

    def mixed_runner(cmd: Sequence[str], cwd: Path) -> CommandResult:
        if cmd[0] == "gh":
            gh_calls.append(list(cmd))
            if cmd[:3] == ["gh", "release", "view"]:
                return CommandResult(1, "", "not found")
            return CommandResult(0, "", "")
        return default_runner(cmd, cwd)

    res = sync_repo_to_remote(
        local,
        submission_zip_path=zip_path,
        state_path=state_path,
        readme_path=local / "README.md",
        runner=mixed_runner,
    )

    assert res.committed is True
    assert res.pushed is True
    assert res.release_tag == f"submission-{sha[:12]}"
    assert "[skip ci]" in (res.commit_message or "")
    assert "state/best_submission.json" in res.staged_files
    assert "README.md" in res.staged_files
    # Verify remote actually received our commit after rebase retry
    remote_log = _git(local, "log", "origin/main", "-n", "2", "--oneline")
    assert "[skip ci]" in remote_log


def test_pull_local_sync_pulls_ff_only_and_syncs_release(tmp_path: Path) -> None:
    local, remote = _init_repo_with_remote(tmp_path)

    # Push state/best_submission.json from another clone
    other = tmp_path / "other"
    subprocess.run(
        ["git", "clone", str(remote), str(other)], check=True, capture_output=True
    )
    _git(other, "config", "user.name", "CI")
    _git(other, "config", "user.email", "ci@example.com")
    (other / "state").mkdir(exist_ok=True)
    (other / "state" / "best_submission.json").write_text(
        json.dumps({"best_release_tag": "submission-1234567890ab"}),
        encoding="utf-8",
    )
    _git(other, "add", "state/best_submission.json")
    _git(other, "commit", "-m", "ci sync [skip ci]")
    _git(other, "push", "origin", "main")

    def mixed_runner(cmd: Sequence[str], cwd: Path) -> CommandResult:
        if cmd[:3] == ["gh", "release", "view"]:
            return CommandResult(
                0,
                json.dumps(
                    {
                        "tagName": "submission-1234567890ab",
                        "url": "https://github.com/example/releases/tag/submission-1234567890ab",
                        "assets": [{"name": "submission.zip"}],
                    }
                ),
                "",
            )
        if cmd[:3] == ["gh", "release", "download"]:
            dest_idx = list(cmd).index("-D") + 1
            dest = Path(cmd[dest_idx])
            (dest / "submission.zip").write_bytes(b"downloaded")
            return CommandResult(0, "", "")
        return default_runner(cmd, cwd)

    res = pull_local_sync(
        local,
        download_release=True,
        runner=mixed_runner,
    )
    assert res.pulled is True
    assert res.release_tag == "submission-1234567890ab"
    assert res.release_metadata is not None
    assert res.release_metadata["tagName"] == "submission-1234567890ab"
    assert res.downloaded_assets == ["submission.zip"]
    assert (local / "artifacts" / "submission.zip").read_bytes() == b"downloaded"


def test_verify_staged_safe_catches_secret_in_nul_binary_file(tmp_path: Path) -> None:
    local, _ = _init_repo_with_remote(tmp_path)
    bin_file = local / "analysis" / "blob_with_nul.bin"
    bin_file.parent.mkdir(parents=True, exist_ok=True)
    bin_file.write_bytes(b"\x00\x01\x02KGAT_hidden_binary_secret_987654\x00\xff")
    _git(local, "add", "analysis/blob_with_nul.bin")

    with pytest.raises(SecretLeakError, match="Potential secret detected"):
        verify_staged_safe(local)
    assert _git(local, "diff", "--cached", "--name-only").strip() == ""


def test_sync_repo_to_remote_rejects_secret_in_commit_message(tmp_path: Path) -> None:
    local, _ = _init_repo_with_remote(tmp_path)
    (local / "analysis").mkdir(exist_ok=True)
    (local / "analysis" / "note.md").write_text("clean content\n", encoding="utf-8")

    with pytest.raises(SecretLeakError, match="commit message"):
        sync_repo_to_remote(
            local,
            paths=["analysis"],
            commit_message="chore: sync with token KGAT_secret_in_commit_msg_1234",
        )
    # Must not have staged or committed anything
    assert _git(local, "diff", "--cached", "--name-only").strip() == ""
