"""Tests for the fresh-vs-incumbent archive decision."""

from __future__ import annotations

import json
from pathlib import Path

from vqcc.archive_choice import choose_archive, decide_from_files, main


def test_fresh_build_that_does_not_improve_keeps_the_incumbent():
    # the 2026-12-10 regression, exactly: 33.6251325 vs a recorded 33.6251437
    d = choose_archive(33.6251325343872, 33.62514367311312, delta=0.005)
    assert d["choice"] == "incumbent"
    assert d["margin"] < 0


def test_fresh_build_that_improves_by_the_margin_wins():
    d = choose_archive(33.7000, 33.62514367311312, delta=0.005)
    assert d["choice"] == "fresh"
    assert d["margin"] > 0.005


def test_small_improvement_below_the_margin_still_keeps_the_incumbent():
    d = choose_archive(33.6270, 33.62514367311312, delta=0.005)
    assert d["choice"] == "incumbent"
    assert 0 < d["margin"] < 0.005


def test_no_fresh_archive_keeps_the_incumbent():
    d = choose_archive(None, 33.625, fresh_present=False)
    assert d["choice"] == "incumbent"


def test_missing_recorded_best_accepts_the_fresh_build():
    d = choose_archive(33.0, None)
    assert d["choice"] == "fresh"


def test_decide_from_files_reads_both_summaries():
    fresh = {"worst_salt_gm_score": 33.6251325343872, "all_salts_pass": True}
    state = {"best_local_worst_salt_gm_score": 33.62514367311312}
    assert decide_from_files(fresh, state)["choice"] == "incumbent"
    assert decide_from_files({"worst_salt_gm_score": 34.0}, state)["choice"] == "fresh"
    assert decide_from_files(None, state)["choice"] == "incumbent"


def test_cli_writes_the_decision(tmp_path: Path, capsys):
    summary = tmp_path / "verification_summary.json"
    summary.write_text(json.dumps({"worst_salt_gm_score": 33.6251325343872}))
    state = tmp_path / "state.json"
    state.write_text(
        json.dumps(
            {
                "best_local_worst_salt_gm_score": 33.62514367311312,
                "best_release_tag": "arena-38c9c78a3a5d",
            }
        )
    )
    out = tmp_path / "choice.json"
    rc = main(
        [
            "--fresh-summary",
            str(summary),
            "--state",
            str(state),
            "--json-out",
            str(out),
        ]
    )
    assert rc == 0
    assert capsys.readouterr().out.strip() == "incumbent"
    data = json.loads(out.read_text())
    assert data["choice"] == "incumbent"
    assert data["best_release_tag"] == "arena-38c9c78a3a5d"


def test_cli_with_missing_files_degrades_to_incumbent(tmp_path: Path, capsys):
    rc = main(
        [
            "--fresh-summary",
            str(tmp_path / "absent.json"),
            "--state",
            str(tmp_path / "absent_state.json"),
        ]
    )
    assert rc == 0
    assert capsys.readouterr().out.strip() == "incumbent"
