"""Size-safe, secret-safe GitHub repository synchronization and Release manager."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from typing import Callable, Sequence

try:
    import vqcc as _vqcc
except ImportError:  # pragma: no cover - fallback when package metadata is not yet installed
    _vqcc = None

MAX_GIT_FILE_BYTES: int = int(getattr(_vqcc, "MAX_GIT_FILE_BYTES", 95 * 1024 * 1024))
TARGET_GM_SCORE: float = float(getattr(_vqcc, "TARGET_GM_SCORE", 35.49916))
DEFAULT_SYNC_PATHS: tuple[str, ...] = ("analysis", "state", "README.md")
SYNC_STATUS_START = "<!-- SYNC_STATUS_START -->"
SYNC_STATUS_END = "<!-- SYNC_STATUS_END -->"

# Match real credential values without false-positiving on docs mentioning `KGAT_*`
# or GitHub Actions expressions like `${{ secrets.KAGGLE_API_TOKEN }}`.
SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("kaggle_api_token", re.compile(r"KGAT_[A-Za-z0-9_-]{8,}")),
    (
        "kaggle_key_assignment",
        re.compile(
            r"(?i)(?:KAGGLE_KEY|KAGGLE_API_TOKEN)\s*[:=]\s*['\"]?(?!\$\{\{)(?!\$)(?!<)[A-Za-z0-9_-]{12,}"
        ),
    ),
    ("github_pat", re.compile(r"(?:ghp|gho|ghu|ghs)_[A-Za-z0-9]{20,}")),
    ("github_fine_grained_pat", re.compile(r"github_pat_[A-Za-z0-9_]{20,}")),
    (
        "private_key_block",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    ),
)


class RepoSyncError(RuntimeError):
    """Base error for repository synchronization."""


class FileSizeLimitError(RepoSyncError):
    """Raised when a staged file exceeds MAX_GIT_FILE_BYTES."""


class SecretLeakError(RepoSyncError):
    """Raised when a potential secret or token is detected in staged files/diffs."""


class CommandExecutionError(RepoSyncError):
    """Raised when a git or gh CLI command fails."""


@dataclass(frozen=True)
class CommandResult:
    returncode: int
    stdout: str
    stderr: str


RunnerFn = Callable[[Sequence[str], Path], CommandResult]


def default_runner(cmd: Sequence[str], cwd: Path) -> CommandResult:
    proc = subprocess.run(
        list(cmd),
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=False,
    )
    return CommandResult(
        returncode=proc.returncode,
        stdout=proc.stdout,
        stderr=proc.stderr,
    )


def _run_checked(
    runner: RunnerFn, cmd: Sequence[str], cwd: Path, error_prefix: str
) -> CommandResult:
    res = runner(cmd, cwd)
    if res.returncode != 0:
        detail = res.stderr.strip() or res.stdout.strip() or f"exit code {res.returncode}"
        raise CommandExecutionError(f"{error_prefix}: {detail}")
    return res


def scan_text_for_secrets(text: str) -> list[str]:
    """Return list of matched secret rule names without returning secret values."""
    findings: list[str] = []
    for name, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            findings.append(name)
    return findings


def _compute_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def get_staged_paths(repo_root: Path, runner: RunnerFn = default_runner) -> list[str]:
    """Return repo-relative paths of staged additions/modifications/renames."""
    res = _run_checked(
        runner,
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
        repo_root,
        "Failed to list staged files",
    )
    return [line.strip() for line in res.stdout.splitlines() if line.strip()]


def verify_staged_safe(
    repo_root: Path,
    *,
    max_file_bytes: int = MAX_GIT_FILE_BYTES,
    runner: RunnerFn = default_runner,
) -> list[str]:
    """Verify no staged file exceeds max_file_bytes and no secrets appear in staged diff/files."""
    staged = get_staged_paths(repo_root, runner=runner)
    if not staged:
        return []

    oversized: list[tuple[str, int]] = []
    for rel_path in staged:
        abs_path = repo_root / rel_path
        if abs_path.is_file():
            size = abs_path.stat().st_size
            if size > max_file_bytes:
                oversized.append((rel_path, size))

    if oversized:
        runner(["git", "reset", "HEAD", "--", *staged], repo_root)
        details = ", ".join(f"{p} ({sz} bytes)" for p, sz in oversized)
        raise FileSizeLimitError(
            f"Staged file(s) exceed MAX_GIT_FILE_BYTES ({max_file_bytes} bytes): {details}"
        )

    diff_res = _run_checked(
        runner,
        ["git", "diff", "--cached", "--unified=0"],
        repo_root,
        "Failed to inspect staged git diff",
    )
    diff_hits = scan_text_for_secrets(diff_res.stdout)
    if diff_hits:
        runner(["git", "reset", "HEAD", "--", *staged], repo_root)
        raise SecretLeakError(
            f"Potential secret detected in staged git diff (rules: {', '.join(diff_hits)})."
        )

    for rel_path in staged:
        abs_path = repo_root / rel_path
        if not abs_path.is_file():
            continue
        raw = abs_path.read_bytes()
        text = raw.decode("utf-8", errors="replace")
        file_hits = scan_text_for_secrets(text)
        if not file_hits and b"\x00" in raw:
            file_hits = scan_text_for_secrets(
                raw.replace(b"\x00", b"").decode("utf-8", errors="replace")
            )
        if file_hits:
            runner(["git", "reset", "HEAD", "--", *staged], repo_root)
            raise SecretLeakError(
                f"Potential secret detected in staged file '{rel_path}' "
                f"(rules: {', '.join(file_hits)})."
            )

    return staged


def render_sync_status_block(state: dict) -> str:
    """Render deterministic Markdown summary block for README.md."""
    best_kaggle = state.get("best_kaggle_score")
    best_ref = state.get("best_kaggle_ref")
    worst_local = state.get("best_local_worst_salt_gm_score")
    default_local = state.get("best_local_default_salt_gm_score")
    sha256 = state.get("best_submission_sha256") or "none"
    release_tag = state.get("best_release_tag") or "none"
    last_checked = state.get("last_checked_utc") or "unknown"
    history = state.get("history") or []
    target_met = (
        isinstance(best_kaggle, (int, float)) and float(best_kaggle) > TARGET_GM_SCORE
    )

    lines = [
        SYNC_STATUS_START,
        "## Live Submission & Sync Status",
        "",
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| Competition | `{state.get('competition', 'google-verifiable-quantum-circuit-compilation')}` |",
        f"| Target GM Score | `> {TARGET_GM_SCORE:.5f}` |",
        f"| Best Verified Kaggle Score | `{best_kaggle}` (ref `{best_ref}`) |",
        f"| Best Local Worst-Salt GM | `{worst_local}` |",
        f"| Best Local Default-Salt GM | `{default_local}` |",
        f"| Best Archive SHA-256 | `{sha256}` |",
        f"| GitHub Release Tag | `{release_tag}` |",
        f"| Target Achieved | `{'YES' if target_met else 'NO'}` |",
        f"| Recorded Submissions | `{len(history)}` |",
        f"| Last Checked (UTC) | `{last_checked}` |",
        SYNC_STATUS_END,
    ]
    return "\n".join(lines)


def update_readme_status(readme_path: Path, state_path: Path) -> bool:
    """Update README.md live status section from state/best_submission.json."""
    if not state_path.is_file():
        return False
    state = json.loads(state_path.read_text(encoding="utf-8"))
    block = render_sync_status_block(state)

    if readme_path.is_file():
        content = readme_path.read_text(encoding="utf-8")
    else:
        content = "# google-verifiable-quantum-circuit-compilation\n\n"

    pattern = re.compile(
        re.escape(SYNC_STATUS_START) + r".*?" + re.escape(SYNC_STATUS_END),
        re.DOTALL,
    )
    if pattern.search(content):
        updated = pattern.sub(block, content)
    else:
        suffix = "" if content.endswith("\n") else "\n"
        updated = f"{content}{suffix}\n{block}\n"

    if updated == content:
        return False
    readme_path.write_text(updated, encoding="utf-8")
    return True


def release_tag_for_sha256(sha256: str) -> str:
    clean = sha256.strip().lower()
    if len(clean) < 12:
        raise RepoSyncError(f"Invalid SHA-256 for release tag: {sha256!r}")
    return f"submission-{clean[:12]}"


def upload_submission_release(
    repo_root: Path,
    *,
    submission_zip_path: Path,
    state_path: Path,
    summary_path: Path | None = None,
    force_upload: bool = False,
    runner: RunnerFn = default_runner,
) -> str | None:
    """Create or update GitHub Release `submission-<sha12>` when beating previous best."""
    if not submission_zip_path.is_file():
        return None
    if not state_path.is_file():
        raise RepoSyncError(f"State file not found for release upload: {state_path}")

    state = json.loads(state_path.read_text(encoding="utf-8"))
    best_sha = state.get("best_submission_sha256")
    actual_sha = _compute_sha256(submission_zip_path)

    if not force_upload:
        if not best_sha or str(best_sha).lower() != actual_sha:
            return None

    tag = release_tag_for_sha256(actual_sha)
    if not force_upload and state.get("best_release_tag") == tag:
        return tag

    assets: list[str] = [str(submission_zip_path)]
    if summary_path is not None and summary_path.is_file():
        assets.append(str(summary_path))

    notes = (
        f"Verified submission archive `{actual_sha}`\n"
        f"- Best local worst-salt GM: `{state.get('best_local_worst_salt_gm_score')}`\n"
        f"- Best Kaggle score: `{state.get('best_kaggle_score')}` "
        f"(ref `{state.get('best_kaggle_ref')}`)\n"
    )

    view_res = runner(["gh", "release", "view", tag], repo_root)
    if view_res.returncode == 0:
        _run_checked(
            runner,
            ["gh", "release", "upload", tag, *assets, "--clobber"],
            repo_root,
            f"Failed to upload assets to release {tag}",
        )
    else:
        _run_checked(
            runner,
            [
                "gh",
                "release",
                "create",
                tag,
                *assets,
                "--title",
                f"Submission {actual_sha[:12]}",
                "--notes",
                notes,
            ],
            repo_root,
            f"Failed to create release {tag}",
        )

    state["best_release_tag"] = tag
    tmp_path = state_path.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp_path, state_path)
    return tag


@dataclass(frozen=True)
class SyncResult:
    staged_files: list[str]
    committed: bool
    pushed: bool
    release_tag: str | None
    commit_message: str | None


def _ensure_skip_ci(message: str) -> str:
    stripped = message.strip()
    if "[skip ci]" in stripped.lower():
        return stripped
    return f"{stripped} [skip ci]"


def sync_repo_to_remote(
    repo_root: Path,
    *,
    paths: Sequence[str] = DEFAULT_SYNC_PATHS,
    commit_message: str = "chore(sync): update analysis, submission state, and README",
    branch: str = "main",
    max_file_bytes: int = MAX_GIT_FILE_BYTES,
    max_push_retries: int = 3,
    submission_zip_path: Path | None = None,
    summary_path: Path | None = None,
    state_path: Path | None = None,
    readme_path: Path | None = None,
    force_release: bool = False,
    runner: RunnerFn = default_runner,
) -> SyncResult:
    """Upload release if needed, update README, verify size/secrets, commit & push."""
    full_message = _ensure_skip_ci(commit_message)
    msg_hits = scan_text_for_secrets(full_message)
    if msg_hits:
        raise SecretLeakError(
            f"Potential secret detected in commit message (rules: {', '.join(msg_hits)})."
        )

    resolved_state = state_path or (repo_root / "state" / "best_submission.json")
    resolved_readme = readme_path or (repo_root / "README.md")

    release_tag: str | None = None
    if submission_zip_path is not None:
        release_tag = upload_submission_release(
            repo_root,
            submission_zip_path=submission_zip_path,
            state_path=resolved_state,
            summary_path=summary_path,
            force_upload=force_release,
            runner=runner,
        )

    update_readme_status(resolved_readme, resolved_state)

    existing_paths: list[str] = []
    for p in paths:
        target = repo_root / p
        if target.exists():
            if target.is_file() and target.stat().st_size > max_file_bytes:
                raise FileSizeLimitError(
                    f"File '{p}' ({target.stat().st_size} bytes) exceeds "
                    f"MAX_GIT_FILE_BYTES ({max_file_bytes} bytes)."
                )
            existing_paths.append(p)

    if not existing_paths:
        return SyncResult(
            staged_files=[],
            committed=False,
            pushed=False,
            release_tag=release_tag,
            commit_message=None,
        )

    _run_checked(
        runner,
        ["git", "add", "--", *existing_paths],
        repo_root,
        "Failed to stage sync paths",
    )

    staged = verify_staged_safe(
        repo_root, max_file_bytes=max_file_bytes, runner=runner
    )
    if not staged:
        return SyncResult(
            staged_files=[],
            committed=False,
            pushed=False,
            release_tag=release_tag,
            commit_message=None,
        )

    _run_checked(
        runner,
        ["git", "commit", "-m", full_message],
        repo_root,
        "Failed to commit synced files",
    )

    last_err = ""
    for attempt in range(1, max_push_retries + 1):
        push_res = runner(["git", "push", "origin", branch], repo_root)
        if push_res.returncode == 0:
            return SyncResult(
                staged_files=staged,
                committed=True,
                pushed=True,
                release_tag=release_tag,
                commit_message=full_message,
            )
        last_err = push_res.stderr.strip() or push_res.stdout.strip()
        if attempt < max_push_retries:
            _run_checked(
                runner,
                ["git", "pull", "--rebase", "origin", branch],
                repo_root,
                f"Failed to rebase onto origin/{branch} before push retry",
            )

    raise CommandExecutionError(
        f"Failed to push to origin/{branch} after {max_push_retries} attempts: {last_err}"
    )


@dataclass(frozen=True)
class PullLocalResult:
    branch: str
    pulled: bool
    release_tag: str | None
    release_metadata: dict | None
    downloaded_assets: list[str]


def pull_local_sync(
    repo_root: Path,
    *,
    branch: str = "main",
    state_path: Path | None = None,
    download_release: bool = False,
    artifacts_dir: Path | None = None,
    runner: RunnerFn = default_runner,
) -> PullLocalResult:
    """Synchronize local workspace with origin/main via ff-only pull & release metadata."""
    _run_checked(
        runner,
        ["git", "fetch", "origin", branch],
        repo_root,
        f"Failed to fetch origin/{branch}",
    )
    _run_checked(
        runner,
        ["git", "pull", "--ff-only", "origin", branch],
        repo_root,
        f"Failed fast-forward pull from origin/{branch}",
    )

    resolved_state = state_path or (repo_root / "state" / "best_submission.json")
    release_tag: str | None = None
    release_metadata: dict | None = None
    downloaded_assets: list[str] = []

    if resolved_state.is_file():
        state = json.loads(resolved_state.read_text(encoding="utf-8"))
        release_tag = state.get("best_release_tag")

    if release_tag:
        view_res = runner(
            ["gh", "release", "view", release_tag, "--json", "tagName,url,assets"],
            repo_root,
        )
        if view_res.returncode == 0 and view_res.stdout.strip():
            try:
                release_metadata = json.loads(view_res.stdout)
            except json.JSONDecodeError:
                release_metadata = {"raw": view_res.stdout.strip()}

        if download_release:
            dest = artifacts_dir or (repo_root / "artifacts")
            dest.mkdir(parents=True, exist_ok=True)
            _run_checked(
                runner,
                [
                    "gh",
                    "release",
                    "download",
                    release_tag,
                    "-D",
                    str(dest),
                    "--clobber",
                ],
                repo_root,
                f"Failed to download release assets for {release_tag}",
            )
            downloaded_assets = sorted(p.name for p in dest.iterdir() if p.is_file())

    return PullLocalResult(
        branch=branch,
        pulled=True,
        release_tag=release_tag,
        release_metadata=release_metadata,
        downloaded_assets=downloaded_assets,
    )


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Size-safe & secret-safe repository synchronization helper."
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path("."),
        help="Repository root path",
    )
    parser.add_argument(
        "--pull-local",
        action="store_true",
        help="Run two-way sync back to local workspace (git pull --ff-only + release metadata)",
    )
    parser.add_argument(
        "--download-release",
        action="store_true",
        help="When --pull-local is set, also download best release assets into artifacts/",
    )
    parser.add_argument(
        "--submission-zip",
        type=Path,
        default=None,
        help="Path to submission.zip for GitHub Release upload if beating previous best",
    )
    parser.add_argument(
        "--summary",
        type=Path,
        default=Path("artifacts/verification_summary.json"),
        help="Path to verification_summary.json",
    )
    parser.add_argument(
        "--state",
        type=Path,
        default=Path("state/best_submission.json"),
        help="Path to state/best_submission.json",
    )
    parser.add_argument(
        "--readme",
        type=Path,
        default=Path("README.md"),
        help="Path to README.md",
    )
    parser.add_argument(
        "--paths",
        nargs="+",
        default=list(DEFAULT_SYNC_PATHS),
        help="Allowlisted repo-relative paths to stage and commit",
    )
    parser.add_argument(
        "--message",
        default="chore(sync): update analysis, submission state, and README",
        help="Git commit message ([skip ci] will be appended automatically)",
    )
    parser.add_argument(
        "--branch",
        default="main",
        help="Target git branch",
    )
    parser.add_argument(
        "--force-release",
        action="store_true",
        help="Force uploading release asset even if SHA-256 already tagged",
    )
    parser.add_argument(
        "--verify-staged-only",
        action="store_true",
        help="Only verify currently staged files for size/secret safety",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    repo_root = args.repo_root.resolve()

    if args.verify_staged_only:
        staged = verify_staged_safe(repo_root)
        print(json.dumps({"verified_staged": staged}, indent=2))
        return 0

    if args.pull_local:
        res = pull_local_sync(
            repo_root,
            branch=args.branch,
            state_path=repo_root / args.state
            if not args.state.is_absolute()
            else args.state,
            download_release=args.download_release,
        )
        print(
            json.dumps(
                {
                    "branch": res.branch,
                    "pulled": res.pulled,
                    "release_tag": res.release_tag,
                    "release_metadata": res.release_metadata,
                    "downloaded_assets": res.downloaded_assets,
                },
                indent=2,
            )
        )
        return 0

    state_path = args.state if args.state.is_absolute() else (repo_root / args.state)
    readme_path = args.readme if args.readme.is_absolute() else (repo_root / args.readme)
    summary_path = (
        args.summary if args.summary.is_absolute() else (repo_root / args.summary)
    )
    zip_path: Path | None = None
    if args.submission_zip is not None:
        zip_path = (
            args.submission_zip
            if args.submission_zip.is_absolute()
            else (repo_root / args.submission_zip)
        )

    res = sync_repo_to_remote(
        repo_root,
        paths=args.paths,
        commit_message=args.message,
        branch=args.branch,
        submission_zip_path=zip_path,
        summary_path=summary_path,
        state_path=state_path,
        readme_path=readme_path,
        force_release=args.force_release,
    )
    print(
        json.dumps(
            {
                "staged_files": res.staged_files,
                "committed": res.committed,
                "pushed": res.pushed,
                "release_tag": res.release_tag,
                "commit_message": res.commit_message,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
