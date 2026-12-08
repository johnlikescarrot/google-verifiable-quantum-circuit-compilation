"""Unit tests for vqcc.analyze_entries."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from vqcc import REF_COST, TARGET_GM_SCORE
from vqcc.analyze_entries import analyze_manifest, generate_analysis_report


def test_analyze_manifest_and_generate_report(tmp_path: Path) -> None:
    entry_dir = tmp_path / "downloads" / "top10" / "01_ozertuu__sota-apex"
    out_dir = entry_dir / "output"
    dfth_dir = out_dir / "submission" / "dfthcsos"
    dfth_dir.mkdir(parents=True, exist_ok=True)

    nb_path = entry_dir / "sota-apex.ipynb"
    nb_path.write_text(
        json.dumps(
            {
                "cells": [
                    {
                        "cell_type": "markdown",
                        "source": ["# Google Quantum AI VQCC 33.62520\n", "Minimax LP tuning & wire reuse."],
                    },
                    {
                        "cell_type": "code",
                        "source": ["import numpy as np\n", "import scipy.optimize\n", "print('invsqrt cost: 60127.79')"],
                        "outputs": [{"output_type": "stream", "text": ["GM score: 33.62520\n"]}],
                    },
                ]
            }
        ),
        encoding="utf-8",
    )
    log_path = entry_dir / "sota-apex.log"
    log_path.write_text("dqi cost: 305021730621\ndfthcsos cost: 244258787.43\n", encoding="utf-8")

    receipt_path = out_dir / "receipt.json"
    receipt_path.write_text(json.dumps({"gm_score": 33.62520, "dqi": {"num_qubits": 900}}), encoding="utf-8")

    npz_path = dfth_dir / "submission.npz"
    np.savez(
        npz_path,
        U=np.eye(4),
        W=np.ones((2, 2)),
        H2_I=np.zeros((2, 2)),
        H1_I=np.zeros((2, 2)),
        Hsym_lower=np.zeros((2,)),
        tree_edges=np.array([[0, 1]]),
    )
    (dfth_dir / "angle_k_0.kmb").write_bytes(b"ANGLE0")

    manifest = {
        "competition": "google-verifiable-quantum-circuit-compilation",
        "competition_id": 161954,
        "query": {"sortBy": "scoreDescending", "excludeNonAccessedDatasources": True, "limit": 10},
        "fetched_at_utc": "2026-12-06T00:00:00+00:00",
        "entries": [
            {
                "rank": 1,
                "ref": "ozertuu/sota-apex",
                "title": "Google Quantum AI VQCC 33.62520",
                "author": "ozertuu",
                "last_run_time": "2026-12-05T00:00:00+00:00",
                "total_votes": 105,
                "claimed_score": 33.62520,
                "output_status": "ok",
                "notebook_path": "downloads/top10/01_ozertuu__sota-apex/sota-apex.ipynb",
                "metadata_path": "downloads/top10/01_ozertuu__sota-apex/kernel-metadata.json",
                "log_path": "downloads/top10/01_ozertuu__sota-apex/sota-apex.log",
                "output_files": [
                    {
                        "name": "receipt.json",
                        "size_bytes": receipt_path.stat().st_size,
                        "sha256": "abc123",
                        "local_path": "downloads/top10/01_ozertuu__sota-apex/output/receipt.json",
                    }
                ],
                "data_sources": {"competition": ["google-verifiable-quantum-circuit-compilation"], "datasets": [], "kernels": [], "models": []},
                "extracted_candidates": {
                    "invsqrt": [{"path": "downloads/top10/01_ozertuu__sota-apex/output/invsqrt.kmb", "sha256": "invsha1"}],
                    "dqi": [{"path": "downloads/top10/01_ozertuu__sota-apex/output/dqi.kmb", "sha256": "dqisha1"}],
                    "dfthcsos": [
                        {
                            "dir": "downloads/top10/01_ozertuu__sota-apex/output/submission/dfthcsos",
                            "npz_sha256": "npzsha1",
                            "angle_count": 1,
                            "angle_files": ["downloads/top10/01_ozertuu__sota-apex/output/submission/dfthcsos/angle_k_0.kmb"],
                        }
                    ],
                },
            },
            {
                "rank": 2,
                "ref": "empty/kernel",
                "title": "Empty Kernel",
                "author": "empty",
                "last_run_time": None,
                "total_votes": 1,
                "claimed_score": None,
                "output_status": "empty_output",
                "notebook_path": None,
                "metadata_path": None,
                "log_path": None,
                "output_files": [],
                "data_sources": {"competition": [], "datasets": [], "kernels": [], "models": []},
                "extracted_candidates": {"invsqrt": [], "dqi": [], "dfthcsos": []},
            },
        ],
    }
    manifest_path = tmp_path / "analysis" / "top10_manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    summary = analyze_manifest(work_dir=tmp_path, manifest_path=manifest_path)
    assert len(summary["entries"]) == 2
    e1 = summary["entries"][0]
    assert e1["notebook_stats"]["code_cells"] == 1
    assert e1["notebook_stats"]["markdown_cells"] == 1
    assert e1["extracted_metrics"]["invsqrt_cost"] == 60127.79
    assert e1["extracted_metrics"]["dqi_qubits"] == 900
    assert e1["dfthcsos_npz_details"][0]["arrays"]["U"]["shape"] == [4, 4]

    report_path = tmp_path / "analysis" / "ANALYSIS_REPORT.md"
    generate_analysis_report(work_dir=tmp_path, manifest_path=manifest_path, report_path=report_path)
    report_text = report_path.read_text(encoding="utf-8")
    assert f"{TARGET_GM_SCORE:.5f}" in report_text
    assert f"{REF_COST['invsqrt']:.4f}" in report_text
    assert "ozertuu/sota-apex" in report_text
    assert "Private-Salt" in report_text
    assert "Q^2 * T" in report_text


def test_task_cost_receipt_is_not_misreported_as_portfolio_gm(tmp_path: Path) -> None:
    output_dir = tmp_path / "downloads" / "top10" / "01_cost-receipt" / "output"
    output_dir.mkdir(parents=True)
    receipt_path = output_dir / "dfthcsos-result.json"
    receipt_path.write_text(
        json.dumps({"score": 244_258_684.73, "dfthcsos": {"cost": 244_258_684.73}}),
        encoding="utf-8",
    )
    manifest_path = tmp_path / "analysis" / "top10_manifest.json"
    manifest_path.parent.mkdir(parents=True)
    manifest_path.write_text(
        json.dumps(
            {
                "competition": "google-verifiable-quantum-circuit-compilation",
                "competition_id": 161954,
                "entries": [
                    {
                        "rank": 1,
                        "ref": "example/cost-receipt",
                        "title": "DFTHC cost receipt",
                        "claimed_score": 33.29,
                        "output_status": "ok",
                        "notebook_path": None,
                        "log_path": None,
                        "output_files": [
                            {
                                "name": "dfthcsos-result.json",
                                "local_path": str(receipt_path.relative_to(tmp_path)),
                            }
                        ],
                        "extracted_candidates": {},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    summary = analyze_manifest(work_dir=tmp_path, manifest_path=manifest_path)
    metrics = summary["entries"][0]["extracted_metrics"]
    assert metrics["gm_score"] == 33.29
    assert metrics["dfthcsos_cost"] == 244_258_684.73
    assert summary["best_public_claimed"] == 33.29
