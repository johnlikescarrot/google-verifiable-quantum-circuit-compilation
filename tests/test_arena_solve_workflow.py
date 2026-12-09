"""Contract tests for the requested top-10, four-salt, always-submit solve."""

from pathlib import Path


WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "arena_solve.yml"


def _text() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def _submit_step() -> str:
    text = _text()
    start = text.index("- name: Submit best archive (always-submit policy)")
    end = text.index("- name: Upload artifacts", start)
    return text[start:end]


def test_default_corpus_and_verification_cover_the_full_request():
    text = _text()
    dispatch = text.split("workflow_dispatch:", 1)[1].split("permissions:", 1)[0]
    assert 'default: "10"' in dispatch
    assert 'default: ",private-1,private-2,private-3"' in dispatch
    assert "--limit \"${{ inputs.kernels || '10' }}\"" in text
    assert "--salts \"${{ inputs.salts || ',private-1,private-2,private-3' }}\"" in text
    assert "      submit:\n" not in dispatch


def test_submission_is_not_skipped_for_lack_of_improvement():
    step = _submit_step()
    assert "skipped_no_improvement" not in step
    assert "does not beat" not in step
    assert "live_best_public_score" not in step
    assert "--allow-duplicate" in step
    assert "set -euo pipefail" in step


def test_submission_failure_is_reported_and_fails_the_job():
    step = _submit_step()
    assert "set +e" in step
    assert 'STATUS=$?' in step
    assert "::error::arena_submit exited" in step
    assert 'exit "${STATUS}"' in step
    assert 'exit 0' not in step


def test_lambda_gauge_defaults_to_the_fully_verified_four_salt_archive():
    text = (WORKFLOW.parent / "lambda_gauge.yml").read_text(encoding="utf-8")
    assert 'default: "record-dec6310efcbc"' in text
    assert 'default: "solve-f0585759e2f1"' not in text


def test_lambda_gauge_fails_closed_when_exact_measurement_is_missing():
    text = (WORKFLOW.parent / "lambda_gauge.yml").read_text(encoding="utf-8")
    assert "- name: Require exact verifier-backed measurement" in text
    assert "model-only fallback is not a measurement" in text
    assert 'Path("analysis/razor_refit.json")' in text
    assert 'Path("analysis/lambda_gauge_scan.json")' in text
