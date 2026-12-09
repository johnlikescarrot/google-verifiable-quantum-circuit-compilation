"""Contract tests for the stage-1 / stage-2 campaign workflows.

These read the YAML as text so they run without PyYAML (matching
``test_submit_workflow_contract.py``) and pin the three properties whose absence
cost this repository upload slots on 2026-12-09:

1. a Kaggle-dependent step must never be able to cancel the submission
   (run 48324872030 died in "Fetch essential verifier inputs");
2. the selection step must never fail the job on the "nothing to gain"
   decision (``finalize_submission`` exits 3 for it, run 48331280745 died there);
3. the upload must stage the highest-GM *byte-pinned* 4-salt Stage-B archive,
   even when ``finalize_submission`` declines to re-stage a known archive.
"""

from __future__ import annotations

from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"
STAGE1 = WORKFLOWS / "stage1_submit_verified.yml"
STAGE2 = WORKFLOWS / "stage2_top10_harvest.yml"
PROBE = WORKFLOWS / "stage1_probe_kaggle.yml"


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_the_three_stage_workflows_exist():
    for path in (STAGE1, STAGE2, PROBE):
        assert path.is_file(), path
        text = _text(path)
        assert "workflow_dispatch:" in text
        assert "KAGGLE_API_TOKEN" in text
        # branch-scoped concurrency: sibling Arena sessions must not cancel each other
        assert "github.ref_name" in text


def test_push_triggers_are_narrowed_to_dedicated_ci_refs():
    """An `arena/**` push trigger fans out one submit run per commit (2026-12-09:
    10+ queued stage-1 runs in minutes). Only a dedicated ref may auto-run."""
    for path in (STAGE1, STAGE2, PROBE):
        text = _text(path)
        push = text[text.index("push:") : text.index("permissions:")]
        assert "arena/**" not in push, path
        assert "ci/" in push, path


def test_essential_input_fetch_cannot_fail_the_job():
    text = _text(STAGE1)
    assert "best-effort, never fatal" in text
    block = text[text.index("Fetch essential verifier inputs") : text.index(
        "Select the best verified archive"
    )]
    # a raised download error must be reported, not propagated
    assert "except Exception as exc" in block
    assert "::warning::" in block
    assert "raise SystemExit(f\"essential verifier inputs unavailable" not in block


def test_selection_step_never_exits_nonzero():
    text = _text(STAGE1)
    block = text[text.index("Select the best verified archive") : text.index(
        "Download an explicitly requested Release archive"
    )]
    assert "set +e" in block
    assert "RC=$?" in block
    # the last executable line of the step is an unconditional success
    tail = [ln.strip() for ln in block.splitlines() if ln.strip() and not ln.strip().startswith("-")]
    assert tail[-1] == "exit 0"


def test_staging_requires_a_pinned_four_salt_stage_b_summary():
    text = _text(STAGE1)
    block = text[text.index("Stage the highest verified archive") : text.index(
        "Upload the highest verified archive to Kaggle"
    )]
    assert 'REQUIRED = {"", "private-1", "private-2", "private-3"}' in block
    assert 'summary.get("stage") != "B"' in block
    assert 'summary.get("all_salts_pass") is not True' in block
    assert "submission_zip_sha256" in block
    # the archive it downloads must be re-hashed against the pinned summary
    assert "summary sha matches zip" in text


def test_upload_step_is_always_submit_and_quota_aware():
    text = _text(STAGE1)
    block = text[text.index("Upload the highest verified archive to Kaggle") :]
    assert "--quota-skip-exit-code 0" in block
    assert "arena_submit" in block
    assert "exit 0" in block  # a spent quota is reported, never a build failure
    assert 'SUBMIT_REQUESTED' in block
    # the always-submit policy overrides the duplicate refusal, and a duplicate
    # refusal is retried once explicitly (the archive is already byte-verified).
    assert 'ALLOW_DUPLICATE:-true' in block
    assert "--allow-duplicate" in block


def test_stage2_guards_the_build_on_verifier_inputs():
    text = _text(STAGE2)
    assert "Guard the verifier inputs before the build" in text
    assert "VERIFIER_INPUTS_OK" in text
    block = text[text.index("Build + optimize + multi-salt verify") : text.index(
        "Select the highest fully verified archive"
    )]
    assert 'VERIFIER_INPUTS_OK:-0' in block


def test_probe_workflow_never_submits():
    text = _text(PROBE)
    assert "probe_kaggle" in text
    assert "arena_submit" not in text
    assert "submit_archive" not in text


def test_heartbeat_step_cannot_fail_the_job():
    """A `[ … ] && …` guard as the last command returns 1 when the guard is false,
    which is exactly how run 48336542975 skipped its upload step."""
    text = _text(STAGE1)
    block = text[text.index("Re-verification heartbeat") : text.index(
        "Stage the highest verified archive"
    )]
    assert "exit 0" in block
    tail = [ln.strip() for ln in block.splitlines() if ln.strip() and not ln.strip().startswith("-")]
    assert tail[-1] == "exit 0"
