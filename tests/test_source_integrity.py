"""Detect accidentally committed merge-conflict markers in Python sources."""
from pathlib import Path


def test_no_merge_conflict_markers_in_python_sources():
    root = Path(__file__).resolve().parents[1]
    markers = ("<<<<<<< ", "=======", ">>>>>>> ")
    errors = []
    for folder in (root / "src", root / "tests"):
        for path in folder.rglob("*.py"):
            for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if any(line.startswith(marker) for marker in markers):
                    errors.append(f"{path.relative_to(root)}:{line_no}")
    assert not errors, "Unresolved conflict markers: " + ", ".join(errors)


def test_direct_submit_pipeline_defaults_to_full_salt_suite():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "arena_submit_pipeline.yml").read_text(
        encoding="utf-8"
    )
    full_suite = ',private-1,private-2,private-3'
    assert f'default: "{full_suite}"' in workflow
    assert f"inputs.salts || '{full_suite}'" in workflow


def test_best_archive_workflow_submits_by_default_and_uses_requested_target():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "submit_best_archive.yml").read_text(
        encoding="utf-8"
    )
    submit_input = workflow.split("      submit:\n", 1)[1].split(
        "      build_budget_minutes:", 1
    )[0]
    target_input = workflow.split("      target_gm:\n", 1)[1].split(
        "      poll_timeout_minutes:", 1
    )[0]
    assert 'default: "true"' in submit_input
    assert 'default: "35.60678"' in target_input
    assert 'SUBMIT_REQUESTED:-true' in workflow
    assert "inputs.target_gm || '35.60678'" in workflow


def test_apex_submit_uses_current_record_target_and_submits_by_default():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "apex_submit.yml").read_text(
        encoding="utf-8"
    )
    assert 'default: true' in workflow
    assert 'download_aux_sources' in workflow
    assert 'inputs.download_aux_sources' in workflow
    assert '--target 35.60678' in workflow
    assert 'record_target=35.60678' in workflow
    assert 'float(sys.argv[1])>35.60678' in workflow
