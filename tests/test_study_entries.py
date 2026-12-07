"""Unit tests for vqcc.study_entries (evidence extraction + report rendering)."""

from __future__ import annotations

import json
from pathlib import Path

from vqcc import REF_COST
from vqcc.study_entries import (
    extract_metrics,
    gm_from_costs,
    render_study,
    study_entries,
    write_study,
)

LOG = """\
=== invsqrt ===
status: PASS
invsqrt cost: 60,127.786384860774
invsqrt num_qubits: 36
=== dqi ===
dqi cost: 305026837208.251
=== dfthcsos ===
dfthcsos cost: 244258787.43249878
error_1: 0.01999950000691169
error_2: 0.019999500001899463
Lambda: 282.4251188879868
E_gap: 3.914898000082758
lambda_eff: 46.86154756156029
GM score: 33.62520
"""


def test_extract_metrics_from_log() -> None:
    m = extract_metrics(LOG)
    assert abs(m["invsqrt_cost"] - 60127.786384860774) < 1e-6
    assert abs(m["dqi_cost"] - 305026837208.251) < 1.0
    assert abs(m["error_1"] - 0.0199995) < 1e-6
    assert abs(m["lambda_eff"] - 46.86154756) < 1e-6
    assert m["claimed_score"] == 33.62520
    assert abs(m["gm_from_costs"] - 33.625) < 0.01


def test_gm_from_costs_matches_ref_ratios() -> None:
    costs = {"invsqrt": REF_COST["invsqrt"], "dqi": REF_COST["dqi"], "dfthcsos": REF_COST["dfthcsos"]}
    assert abs((gm_from_costs(costs) or 0) - 1.0) < 1e-9
    assert gm_from_costs({"invsqrt": 0.0, "dqi": 1.0, "dfthcsos": 1.0}) is None


def _make_report(root: Path) -> Path:
    entry_dir = root / "downloads" / "harvest" / "01_kozykappa__sota"
    entry_dir.mkdir(parents=True, exist_ok=True)
    (entry_dir / "session.log").write_text(LOG, encoding="utf-8")
    (entry_dir / "tightness_audit.json").write_text(
        json.dumps({"tightness": {"dfthcsos": {"headroom": 0.0}, "notes": ["x"]}}), encoding="utf-8"
    )
    report = {
        "generated_at_utc": "2026-12-07T00:00:00+00:00",
        "entries": [
            {
                "rank": 1,
                "ref": "kozykappa/sota",
                "title": "SOTA",
                "votes": 42,
                "last_run_time": "2026-12-07T00:00:00Z",
                "files_listed": 20,
                "downloaded": [
                    {"name": "submission/invsqrt.kmb", "sha256": "19ac00a3612d1d20", "kind": "invsqrt"},
                    {"name": "submission/dqi.kmb", "sha256": "0af13d330e757dbf", "kind": "dqi"},
                    {"name": "submission/dfthcsos/submission.npz", "sha256": "39e69bfb6492264b", "kind": "dfthcsos_npz"},
                    {"name": "submission/dfthcsos/angle_k_0.kmb", "sha256": "aa", "kind": "dfthcsos_angle", "group": "g"},
                    {"name": "submission.zip", "sha256": "dbf08fb023b75a01", "kind": "submission_zip"},
                ],
            }
        ],
        "selection": {"ready": True, "blockers": []},
    }
    path = root / "harvest" / "harvest_report.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report), encoding="utf-8")
    return path


def test_study_entries_collects_logs_and_receipts(tmp_path: Path) -> None:
    _make_report(tmp_path)
    summary = study_entries(tmp_path)
    assert len(summary["entries"]) == 1
    entry = summary["entries"][0]
    assert entry["components"]["invsqrt"].startswith("19ac00a3")
    assert entry["components"]["archive"].startswith("dbf08fb0")
    assert "tightness_audit.json" in entry["receipts"]
    assert entry["metrics"]["error_1"] > 0


def test_render_study_mentions_binding_constraint(tmp_path: Path) -> None:
    _make_report(tmp_path)
    md = render_study(study_entries(tmp_path))
    assert "# Top-10 Kaggle Code Entries" in md
    assert "binding constraint" in md
    assert "×1.163" in md or "1.16" in md
    assert "`dfthcsos`" in md
    assert "KGAT_" not in md and "ghp_" not in md


def test_write_study_outputs_both_files(tmp_path: Path) -> None:
    _make_report(tmp_path)
    out = write_study(tmp_path)
    assert out.is_file()
    text = out.read_text(encoding="utf-8")
    assert len(text.splitlines()) > 30
    summary = json.loads((tmp_path / "harvest" / "study_summary.json").read_text())
    assert summary["entries"][0]["ref"] == "kozykappa/sota"
