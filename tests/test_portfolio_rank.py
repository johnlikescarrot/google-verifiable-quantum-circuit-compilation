"""Unit tests for vqcc.portfolio_rank (certificate ranking / best-archive choice)."""

from __future__ import annotations

import json
from pathlib import Path

from vqcc import REF_COST
from vqcc.portfolio_rank import (
    build_scoreboard_row,
    default_rank,
    discover_certificates,
    load_certificate,
    rank_certificates,
    summary_metrics,
    write_rank_report,
)


def _summary(
    tmp_path: Path,
    name: str,
    *,
    inv_cost: float,
    dqi_cost: float,
    dft_cost: float,
    all_pass: bool = True,
    salts: list[str] | None = None,
    sha: str = "a" * 64,
) -> Path:
    """Write a realistic verification_summary.json + matching submission.zip."""
    d = tmp_path / name
    d.mkdir(parents=True, exist_ok=True)
    zip_path = d / "submission.zip"
    zip_path.write_bytes(b"PK\x03\x04fake")
    ratios = {
        "invsqrt": REF_COST["invsqrt"] / inv_cost,
        "dqi": REF_COST["dqi"] / dqi_cost,
        "dfthcsos": REF_COST["dfthcsos"] / dft_cost,
    }
    gm = (ratios["invsqrt"] * ratios["dqi"] * ratios["dfthcsos"]) ** (1 / 3)
    payload = {
        "generated_at_utc": "2026-12-07T00:00:00+00:00",
        "stage": "B",
        "submission_zip_path": str(zip_path),
        "submission_zip_sha256": sha,
        "submission_zip_bytes": zip_path.stat().st_size,
        "salts_tested": salts or ["", "private-1"],
        "all_salts_pass": all_pass,
        "default_salt": {
            "gm_score": gm if all_pass else 0.0,
            "invsqrt": {"status": "PASS", "cost": inv_cost, "ratio": ratios["invsqrt"], "num_qubits": 36},
            "dqi": {"status": "PASS", "cost": dqi_cost, "ratio": ratios["dqi"], "num_qubits": 900},
            "dfthcsos": {"status": "PASS", "cost": dft_cost, "ratio": ratios["dfthcsos"], "num_qubits": 405},
        },
        "per_salt": {"": {"gm_score": gm if all_pass else 0.0, "all_pass": all_pass}},
        "worst_salt_gm_score": gm if all_pass else 0.0,
    }
    path = d / "verification_summary.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_summary_metrics_matches_geometric_mean(tmp_path: Path) -> None:
    p = _summary(tmp_path, "a", inv_cost=60127.79, dqi_cost=3.05e11, dft_cost=2.4426e8)
    m = summary_metrics(json.loads(p.read_text()))
    assert m["all_salts_pass"] is True
    assert abs(m["worst_salt_gm"] - 33.625) < 0.01
    assert m["tasks"]["dqi"]["num_qubits"] == 900
    assert m["rank_score"] == m["worst_salt_gm"]


def test_failed_summary_ranks_zero(tmp_path: Path) -> None:
    p = _summary(tmp_path, "bad", inv_cost=1e6, dqi_cost=1e14, dft_cost=1e10, all_pass=False)
    m = summary_metrics(json.loads(p.read_text()))
    assert m["all_salts_pass"] is False
    assert m["rank_score"] == 0.0


def test_rank_prefers_passing_and_higher_gm(tmp_path: Path) -> None:
    low = load_certificate(_summary(tmp_path, "low", inv_cost=61000, dqi_cost=3.1e11, dft_cost=2.5e8))
    high = load_certificate(_summary(tmp_path, "high", inv_cost=59000, dqi_cost=2.9e11, dft_cost=2.3e8))
    failed = load_certificate(
        _summary(tmp_path, "failed", inv_cost=1, dqi_cost=1, dft_cost=1, all_pass=False)
    )
    ranked = rank_certificates([low, failed, high])
    assert [c.label for c in ranked] == ["high", "low", "failed"]
    assert default_rank([low, failed]) is low
    assert default_rank([failed]) is None


def test_default_rank_requires_zip_on_disk(tmp_path: Path) -> None:
    ok = load_certificate(_summary(tmp_path, "ok", inv_cost=60127.79, dqi_cost=3.05e11, dft_cost=2.44e8))
    ok.zip_path.unlink()
    broken = load_certificate(_summary(tmp_path, "broken", inv_cost=60127.79, dqi_cost=3.05e11, dft_cost=2.44e8))
    broken.zip_path.unlink()
    assert default_rank([ok, broken]) is None


def test_discover_and_write_rank_report(tmp_path: Path) -> None:
    _summary(tmp_path, "one", inv_cost=60127.79, dqi_cost=3.05e11, dft_cost=2.44e8)
    _summary(tmp_path, "two", inv_cost=60000, dqi_cost=3.0e11, dft_cost=2.4e8)
    certs = discover_certificates(tmp_path)
    assert {c.label for c in certs} == {"one", "two"}
    payload = write_rank_report(certs, tmp_path / "rank_report.json")
    assert payload["count"] == 2
    assert payload["ranked"][0]["label"] == "two"
    assert payload["ranked"][0]["gm_product_ratio"] is None or payload["ranked"][0]["gm_product_ratio"] > 0
    assert json.loads((tmp_path / "rank_report.json").read_text())["count"] == 2


def test_scoreboard_row_shape(tmp_path: Path) -> None:
    p = _summary(tmp_path, "x", inv_cost=60127.79, dqi_cost=3.05e11, dft_cost=2.44e8)
    row = build_scoreboard_row("x", json.loads(p.read_text()))
    assert row["invsqrt_qubits"] == 36
    assert row["label"] == "x"
    assert row["sha256_12"] == "a" * 12


def test_certificate_resolves_verifier_workspace_relative_zip(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    zip_path = Path('artifacts/pipeline/submission.zip')
    zip_path.parent.mkdir(parents=True)
    zip_path.write_bytes(b'archive')
    summary = Path('artifacts/certificates/pipeline/verification_summary.json')
    summary.parent.mkdir(parents=True)
    summary.write_text(json.dumps({'submission_zip_path': str(zip_path)}))
    assert load_certificate(summary).zip_path == zip_path


def test_certificate_still_accepts_summary_relative_zip(tmp_path):
    summary = tmp_path / 'verification_summary.json'
    (tmp_path / 'portable.zip').write_bytes(b'archive')
    summary.write_text(json.dumps({'submission_zip_path': 'portable.zip'}))
    assert load_certificate(summary).zip_path == tmp_path / 'portable.zip'
