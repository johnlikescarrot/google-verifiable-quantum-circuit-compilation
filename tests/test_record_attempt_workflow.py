"""The record attempt must not bypass verified, score-ranked selection."""
from pathlib import Path


def test_record_attempt_fails_closed_on_selection_error():
    text = Path('.github/workflows/record_attempt.yml').read_text(encoding='utf-8')
    selection = text.split('- name: Select the highest verified archive', 1)[1].split(
        '- name: Gap report', 1
    )[0]
    assert 'python -m vqcc.select_submission --artifacts artifacts\n' in selection
    assert 'falling back to the newest Release archive' not in selection
    assert 'gh release download' not in selection


def test_record_attempt_requests_auxiliary_sources():
    text = Path('.github/workflows/record_attempt.yml').read_text(encoding='utf-8')
    download = text.split('- name: Download competition inputs and the top-10', 1)[1].split(
        '- name: Save competition-binaries cache', 1
    )[0]
    assert '--skip-aux-sources' not in download
