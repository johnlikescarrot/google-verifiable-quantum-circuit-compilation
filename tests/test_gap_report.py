"""Tests for ``vqcc.gap_report``."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vqcc import TARGET_GM_SCORE
from vqcc.gap_report import analyse, main, render_markdown
from vqcc.score_model import BASELINE_MEASURED, baseline_costs

SUMMARY = {
    "all_salts_pass": True,
    "submission_zip_sha256": "38c9c78a3a5d" + "0" * 52,
    "worst_salt_gm_score": 33.62502,
    "default_salt": {
        "gm_score": 33.62502,
        "invsqrt": {
            "status": "PASS",
            "cost": 60127.786384860774,
            "ratio": 34.539,
            "num_qubits": 36,
            "toffoli_count": 1433.2505200833618,
            "t_count": 4.499895876616269,
            "rotation_count": 33.0,
            "rotation_eps": 3.0347144704407255e-13,
        },
        "dqi": {
            "status": "PASS",
            "cost": 305026837208.251,
            "ratio": 80.12,
            "num_qubits": 900,
            "toffoli_count": 316115.873359375,
            "effective_error_rate": 0.0008660587301657926,
        },
        "dfthcsos": {
            "status": "PASS",
            "cost": 244258991.93,
            "ratio": 13.74,
            "num_qubits": 405,
            "lambda_eff": 46.861527858019585,
            "error_1": 0.01999999996,
            "error_2": 0.01999999996,
        },
    },
    "per_salt": {
        "": {
            "gm_score": 33.62502,
            "all_pass": True,
            "invsqrt_cost": 60127.786384860774,
            "dqi_cost": 305026837208.251,
            "dfthcsos_cost": 244258991.93,
        },
        "private-1": {
            "gm_score": 33.62502,
            "all_pass": True,
            "invsqrt_cost": 60127.786384860774,
            "dqi_cost": 305026837208.251,
            "dfthcsos_cost": 244258991.93,
        },
    },
}


def test_analyse_reproduces_current_gm_and_gap() -> None:
    report = analyse(SUMMARY, target_gm=35.49916)
    assert report["current_gm"] == pytest.approx(33.62501, abs=1e-5)
    assert report["gap"] == pytest.approx(1.87414, abs=1e-4)
    assert report["per_task_cost_reduction_pct"] == pytest.approx(5.279, abs=1e-3)
    assert {t["task"] for t in report["tasks"]} == {"invsqrt", "dqi", "dfthcsos"}


def test_dqi_primary_lever_is_qubits_and_marks_R_exhausted() -> None:
    report = analyse(SUMMARY, target_gm=35.49916)
    dqi = next(t for t in report["tasks"] if t["task"] == "dqi")
    assert dqi["primary_lever"] == "qubits"
    assert dqi["primary_lever_units"] < 0
    assert any("impossible" in alt for alt in dqi["alternatives"])
    # 900 * (0.9472 ** 0.5) ~= 876 qubits
    assert dqi["primary_lever_units"] == pytest.approx(900 * (0.94720618**0.5 - 1), abs=0.01)


def test_invsqrt_reports_teq_and_qubit_alternatives() -> None:
    report = analyse(SUMMARY, target_gm=35.49916)
    inv = next(t for t in report["tasks"] if t["task"] == "invsqrt")
    assert inv["primary_lever"] == "toffoli_equivalents"
    assert inv["primary_lever_units"] == pytest.approx(
        abs(inv["required_cost_delta"]) / 36.0, rel=1e-12
    )
    joined = " ".join(inv["alternatives"])
    assert "qubits" in joined and "rotations" in joined


def test_summary_without_default_salt_falls_back_to_per_salt() -> None:
    summary = {k: v for k, v in SUMMARY.items() if k != "default_salt"}
    report = analyse(summary, target_gm=35.36103)
    assert report["current_gm"] == pytest.approx(33.62501, abs=1e-5)
    assert report["tasks"]


def test_markdown_and_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    md = render_markdown(analyse(SUMMARY, target_gm=35.49916))
    assert "Gap analysis" in md and "Must remove" in md
    path = tmp_path / "s.json"
    path.write_text(json.dumps(SUMMARY), encoding="utf-8")
    rc = main(["--summary", str(path), "--target", "35.49916", "--json"])
    assert rc == 1  # below target
    payload = json.loads(capsys.readouterr().out)
    assert payload["target_gm"] == 35.49916
    rc_ok = main(["--summary", str(path), "--target", "33.0"])
    assert rc_ok == 0


def test_cli_default_tracks_latest_record_target(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "summary.json"
    path.write_text(json.dumps(SUMMARY), encoding="utf-8")
    out_path = tmp_path / "gap.json"

    rc = main(["--summary", str(path), "--json", "--out", str(out_path)])
    assert rc == 1  # the fixture score remains below the current record target
    payload = json.loads(out_path.read_text(encoding="utf-8"))
    assert payload["target_gm"] == TARGET_GM_SCORE == pytest.approx(35.60678)
    capsys.readouterr()


def test_missing_costs_raise(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        analyse({"default_salt": {}, "per_salt": {}}, target_gm=35.0)


def test_dqi_workspace_peak_surfaces_from_optimizer_diagnostics() -> None:
    """Peak live-ancilla metrics from the DQI stream optimizer must reach the report.

    The stream optimizer records the exact live-ancilla floor for the current
    gate order; the gap report is what lands in the run log, so it has to carry
    the numbers (peak, line, generations, span) or nobody can read them.
    """
    summary = dict(SUMMARY)
    summary["optimizer_diagnostics"] = {
        "dqi": {
            "status": "ok",
            "improved": False,
            "metrics": {
                "peak_live_ancillas": 60,
                "peak_live_at_line": 118_442_109,
                "peak_live_ancilla_ids": list(range(60)),
                "ancilla_interval_span_max": 4_196_301,
                "ancilla_generations": 60,
                "protected_syndrome_qubits": 840,
                "qubits_before": 900,
                "qubits_after": 900,
            },
        }
    }
    report = analyse(summary, target_gm=35.49916)
    ws = report["dqi_workspace_peak"]
    assert ws is not None
    assert ws["peak_live_ancillas"] == 60
    assert ws["protected_syndrome_qubits"] == 840
    dqi = next(t for t in report["tasks"] if t["task"] == "dqi")
    joined = " ".join(dqi["alternatives"])
    assert "workspace peak = 60 live ancillas" in joined
    assert "Q cannot fall below 900" in joined  # 840 protected + 60 peak

    md = render_markdown(report)
    assert "DQI workspace: peak live ancillas **`60`**" in md
    assert "`840`" in md

    # Without diagnostics the report stays clean (older summaries).
    plain = analyse(SUMMARY, target_gm=35.49916)
    assert plain["dqi_workspace_peak"] is None
    plain_dqi = next(t for t in plain["tasks"] if t["task"] == "dqi")
    assert "workspace peak" not in " ".join(plain_dqi["alternatives"])
