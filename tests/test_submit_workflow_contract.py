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


def test_fresh_build_is_compared_with_release_incumbent():
    text = _text()
    step = text.split('- name: Select the archive to submit', 1)[1].split('- name: Safety gate', 1)[0]
    assert 'Using the archive built in this run.' not in step
    assert 'vqcc.select_submission --artifacts artifacts' in step
    gate = text.split('- name: Safety gate', 1)[1].split('- name: Submit (or dry-run)', 1)[0]
    assert 'verified_summary(summary_path, zip_path)' in gate
    assert 'dfthcsos/submission.npz' in gate


def test_signoff_dispatch_inputs_are_not_nested_under_schedule():
    import yaml
    path = WORKFLOW.with_name('signoff_best_archive.yml')
    workflow = yaml.safe_load(path.read_text())
    triggers = workflow.get('on', workflow.get(True))
    assert {'publish', 'record_name', 'salts', 'submit'} <= triggers['workflow_dispatch']['inputs'].keys()
    assert all(set(item) == {'cron'} for item in triggers['schedule'])


def test_complete_archive_writes_failure_checkpoint_without_claiming_raw_resume():
    import yaml
    workflow = yaml.safe_load(WORKFLOW.with_name('archive_top10_complete.yml').read_text())
    steps = workflow['jobs']['archive']['steps']
    checkpoint = next(s for s in steps if s['name'] == 'Persist stage checkpoint on the dispatched branch')
    assert checkpoint['if'] == 'always()'
    assert 'complete_raw_archive_uploaded' in checkpoint['run']
    assert 'does not preserve partial multi-gigabyte downloads' in checkpoint['run']
    assert 'HEAD:${GITHUB_REF_NAME}' in checkpoint['run']


def test_build_verify_submit_compares_releases_and_does_not_swallow_upload_failure():
    import yaml
    workflow = yaml.safe_load(WORKFLOW.with_name('build_verify_submit.yml').read_text())
    steps = workflow['jobs']['build-verify-submit']['steps']
    compare = next(i for i, s in enumerate(steps) if s['name'] == 'Compare the build with every eligible published archive')
    upload = next(i for i, s in enumerate(steps) if s['name'] == 'Submit highest fully verified archive to Kaggle')
    assert compare < upload
    assert 'vqcc.select_submission' in steps[compare]['run']
    assert "inputs.submit == true" in steps[upload]['if']
    assert 'vqcc.arena_submit' in steps[upload]['run']
    assert '|| echo' not in steps[upload]['run']


def test_signoff_accepts_packed_angle_family_not_75_files(tmp_path, monkeypatch):
    import hashlib
    import json
    import zipfile
    import yaml
    workflow = yaml.safe_load(WORKFLOW.with_name('signoff_best_archive.yml').read_text())
    steps = workflow['jobs']['signoff']['steps']
    step = next(s for s in steps if s['name'] == 'Validate the archive layout')
    script = step['run'].split("python - <<'PY'\n", 1)[1].rsplit('\nPY', 1)[0]
    monkeypatch.chdir(tmp_path)
    out = tmp_path / 'artifacts/best'
    out.mkdir(parents=True)
    archive = out / 'submission.zip'
    with zipfile.ZipFile(archive, 'w') as zf:
        for name in ['invsqrt.kmb', 'dqi.kmb', 'dfthcsos/submission.npz']:
            zf.writestr(name, b'fixture')
        for i in range(15):
            zf.writestr(f'dfthcsos/angle_k_{i}.kmb', b'fixture')
    (out / 'verification_summary.json').write_text(json.dumps({
        'stage': 'B', 'all_salts_pass': True,
        'salts_tested': ['', 'private-1', 'private-2', 'private-3'],
        'worst_salt_gm_score': 33.6,
        'submission_zip_sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
    }))
    exec(compile(script, 'signoff_layout', 'exec'), {})
    assert json.loads((out / 'layout.json').read_text())['layout_ok'] is True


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


def test_credentials_are_never_plain_workflow_dispatch_inputs():
    """A credential-named dispatch input is allowed only as the masked stopgap.

    Layered policy (repository secret first, masked input as the documented
    fallback while the secret is rejected by Kaggle):

    * the only permitted credential input name is ``kaggle_token``,
    * the workflow must mask it immediately (``::add-mask::``),
    * it may only be consumed through the env wiring
      ``KAGGLE_API_TOKEN: ${{ inputs.kaggle_token || secrets.KAGGLE_API_TOKEN }}``
      (or the mask step's ``TOKEN_INPUT`` holder), never on a run: line,
    * no literal token value may appear in any workflow file.
    """
    import re
    import yaml
    allowed_lines = (
        "kaggle_token:",
        "description:",
        "required:",
        "default:",
        "type:",
        "if: ${{ inputs.kaggle_token != '' }}",
        "TOKEN_INPUT: ${{ inputs.kaggle_token }}",
        "KAGGLE_API_TOKEN: ${{ inputs.kaggle_token || secrets.KAGGLE_API_TOKEN }}",
    )
    for path in WORKFLOW.parent.glob('*.yml'):
        text = path.read_text()
        data = yaml.safe_load(text)
        triggers = data.get('on', data.get(True, {}))
        dispatch = triggers.get('workflow_dispatch') or {}
        names = (dispatch.get('inputs') or {}).keys()
        for name in names:
            if 'token' not in name.lower() and 'password' not in name.lower():
                continue
            assert name == 'kaggle_token', f"{path.name}: unexpected credential input {name}"
        assert 'inputs.kaggle_api_token' not in text, path.name
        assert re.search(r"KGAT_[0-9a-f]{32}", text) is None, path.name
        if 'inputs.kaggle_token' in text:
            assert '::add-mask::' in text, path.name
            for line in text.splitlines():
                if 'inputs.kaggle_token' not in line:
                    continue
                stripped = line.strip()
                assert any(stripped.startswith(a) or stripped == a for a in allowed_lines), (
                    f"{path.name}: unsafe kaggle_token use: {stripped}"
                )
