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
