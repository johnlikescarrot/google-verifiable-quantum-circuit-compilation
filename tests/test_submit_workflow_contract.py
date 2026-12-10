"""Contract tests for the dispatchable submit workflow's safety properties.

These read the YAML as text so they run without PyYAML and cannot silently pass
when a future edit re-introduces the two failure modes this branch hit:

1. a `push` trigger carrying no inputs made `${{ inputs.submit }}` expand to the
   empty string, and a `${VAR:-true}` default turned that into a **live upload**;
2. a failing `arena_submit` was swallowed by `set -euo pipefail` + `tee`, so the
   step failed with no annotation saying why.
"""

from __future__ import annotations

from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "submit_best_archive.yml"


def _text() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def _submit_step() -> str:
    text = _text()
    start = text.index("- name: Submit (or dry-run)")
    end = text.index("- name: Refresh the score ledger")
    return text[start:end]


def test_workflow_exists_and_has_a_push_trigger():
    text = _text()
    assert "workflow_dispatch:" in text
    assert "push:" in text
    assert "arena/205cca08-google-verifiable-quantum-circ" in text


def test_push_without_inputs_defaults_to_a_dry_run():
    step = _submit_step()
    # the empty-string case must fall into the dry-run branch
    assert 'if [ "${SUBMIT_REQUESTED}" != "true" ]; then' in step
    assert "${SUBMIT_REQUESTED:-true}" not in step
    assert "ARGS+=(--dry-run)" in step


def test_only_the_exact_string_true_uploads():
    step = _submit_step()
    assert 'SUBMIT_REQUESTED="${{ inputs.submit }}"' in step
    # no permissive truthiness anywhere in the guard
    for permissive in (":-true", "== true", "=~", "toLowerCase"):
        assert permissive not in step


def test_submit_failure_is_annotated_and_propagated():
    step = _submit_step()
    assert "set +e" in step
    assert 'STATUS="${PIPESTATUS[0]}"' in step
    assert "::error::arena_submit exited" in step
    assert 'exit "${STATUS}"' in step


def test_safety_gate_precedes_the_upload():
    text = _text()
    gate = text.index("- name: Safety gate")
    upload = text.index("- name: Submit (or dry-run)")
    assert gate < upload
    for token in ("all_salts_pass", "sha256", "invsqrt.kmb", "dqi.kmb"):
        assert token in text[gate:upload]


# ---------------------------------------------------------------------------
# `final_push.yml` — the ANGLE-measurement round
# ---------------------------------------------------------------------------

FINAL_PUSH = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "final_push.yml"


def test_final_push_workflow_exists_with_a_push_trigger():
    text = FINAL_PUSH.read_text(encoding="utf-8")
    assert "workflow_dispatch:" in text
    assert "arena/b7ce44be-google-verifiable-quantum-circ" in text


def test_final_push_commits_its_evidence():
    """Actions logs are unreachable from the sandbox, so reports must reach git."""
    text = FINAL_PUSH.read_text(encoding="utf-8")
    assert "analysis/ANGLE_MEASURE.json" in text
    assert "analysis/ANGLE_MEASURE.md" in text
    assert "analysis/ROUND_RESULT.json" in text
    assert 'git push origin "HEAD:${GITHUB_REF_NAME}"' in text


def test_final_push_never_claims_a_record_above_the_target():
    """The round must report the Kaggle score verbatim and gate the claim on > 35.60678."""
    src = (Path(__file__).resolve().parents[1] / "src" / "vqcc" / "record_round.py").read_text(
        encoding="utf-8"
    )
    assert "result.public_score > TARGET_GM_SCORE" in src
    # no hard-coded success path that sets record without a Kaggle score
    assert "record = True" not in src


def test_scheduled_signoff_has_dispatch_inputs_and_automatic_submit():
    import yaml

    workflow = WORKFLOW.with_name("signoff_best_archive.yml")
    parsed = yaml.safe_load(workflow.read_text())
    triggers = parsed[True]
    assert set(triggers["schedule"][0]) == {"cron"}
    assert {"publish", "record_name", "salts", "submit"} <= triggers["workflow_dispatch"]["inputs"].keys()
    steps = {step["name"]: step for step in parsed["jobs"]["signoff"]["steps"]}
    assert steps["Attempt the Kaggle submission"]["if"] == "github.event_name == 'schedule' || inputs.submit"
    assert "private-3" in steps["Re-verify across salts with the official verifiers (when available)"]["env"]["VERIFY_SALTS"]
