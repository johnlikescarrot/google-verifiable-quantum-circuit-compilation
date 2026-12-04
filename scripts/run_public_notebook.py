#!/usr/bin/env python3
"""Execute the public Apache-2.0 Priyanshu Anubis VQCC notebook in a Kaggle-like tree.

This runs the notebook's own reconstruction, optimization, and official-verifier
cells. It does not invent a score: the receipt is whatever the notebook's
unmodified verifier cells produce. The notebook is fetched from a pinned GitHub
mirror commit; the competition verifiers are fetched from a pinned Apache-2.0
mirror. Public Kaggle datasets are downloaded separately by the workflow.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
import traceback
from pathlib import Path

import nbformat

NOTEBOOK_REPO = "priyanshuanubis/Google-Quantum-AI---Verifiable-Quantum-Circuit-Compilation"
NOTEBOOK_SHA = "589c9a54d485ff2f22e7b92a81e574d41ac3b86a"
NOTEBOOK_FILE = "qcc-cayley-gauge-refit-and-peephole.ipynb"
MIRROR_REPO = "maxoubvd/google-quantum-ai"
MIRROR_SHA = "8b8630ceebbac8320b0df98533b4af6aa700782d"


def jdump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--notebook", type=Path, required=True)
    ap.add_argument("--reports", type=Path, default=Path("reports"))
    ap.add_argument("--candidate", type=Path, default=Path("work/candidate"))
    ap.add_argument("--skip-optimization", action="store_true")
    args = ap.parse_args()
    reports = args.reports
    candidate = args.candidate
    reports.mkdir(parents=True, exist_ok=True)
    candidate.mkdir(parents=True, exist_ok=True)

    nb = nbformat.read(args.notebook, as_version=4)
    code_cells = [(i, c) for i, c in enumerate(nb.cells) if c.cell_type == "code"]
    # The notebook's reconstruction cell is index 8, optimization 10, verification 11.
    selected = {8: "reconstruct", 10: "optimize", 11: "verify_and_package"}
    ns: dict = {"__name__": "__main__"}
    results = []
    for i, cell in code_cells:
        if i not in selected:
            continue
        label = selected[i]
        if label == "optimize" and args.skip_optimization:
            results.append({"cell": i, "label": label, "status": "skipped"})
            continue
        print(f"\n=== Executing notebook cell {i} ({label}) ===", flush=True)
        t0 = time.time()
        log_path = reports / f"public_notebook_cell_{i}_{label}.log"
        try:
            code = compile(cell.source, f"<notebook-cell-{i}-{label}>", "exec")
            # Capture stdout/stderr to a log while still echoing to the Actions log.
            import contextlib, io
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                exec(code, ns)
            out = buf.getvalue()
            log_path.write_text(out, encoding="utf-8")
            print(out[-8000:], flush=True)
            results.append({"cell": i, "label": label, "status": "ok", "seconds": round(time.time() - t0, 3)})
        except Exception as e:
            out = buf.getvalue() if "buf" in locals() else ""
            tb = traceback.format_exc()
            log_path.write_text(out + "\n" + tb, encoding="utf-8")
            print(out[-8000:], flush=True)
            print(tb, file=sys.stderr, flush=True)
            results.append({"cell": i, "label": label, "status": "failed", "error": repr(e), "seconds": round(time.time() - t0, 3)})
            if label in {"reconstruct", "verify_and_package"}:
                jdump(reports / "public_build_status.json", {"status": "failed", "results": results})
                return 1
            # Optimization failure is non-fatal: the verification cell will gate whatever bytes exist.
            print("Optimization cell failed; continuing to official verification gate.", flush=True)

    # Copy Kaggle-like outputs into the candidate/artifact directory.
    working = Path("/kaggle/working")
    zip_src = working / "submission.zip"
    receipt_src = working / "receipt.json"
    status = {"status": "ok", "results": results, "notebook_sha": NOTEBOOK_SHA, "mirror_sha": MIRROR_SHA}
    if zip_src.exists():
        shutil.copy2(zip_src, candidate / "submission.zip")
        status["submission_zip"] = str(candidate / "submission.zip")
        status["submission_bytes"] = zip_src.stat().st_size
    else:
        status["status"] = "failed"
        status["reason"] = "notebook did not produce /kaggle/working/submission.zip"
    if receipt_src.exists():
        shutil.copy2(receipt_src, candidate / "receipt.json")
        try:
            receipt = json.loads(receipt_src.read_text())
            status["gm"] = receipt.get("gm")
            status["members"] = receipt.get("members")
            status["verify"] = receipt.get("verify")
        except Exception as e:
            status["receipt_error"] = repr(e)
    jdump(reports / "public_build_status.json", status)
    jdump(candidate / "manifest.json", status)
    print(json.dumps({k: status[k] for k in ("status", "gm", "submission_bytes") if k in status}, indent=2), flush=True)
    return 0 if status["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
