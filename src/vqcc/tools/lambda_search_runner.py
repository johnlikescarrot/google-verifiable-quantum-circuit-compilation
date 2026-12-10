"""Runner for the Lambda-frontier workflow: fetch bundle, pick archive, run both paths.

Kept as a repo script (not an inline heredoc) so the workflow's behaviour is
reviewable and unit-testable. Every step prints its own state and never raises
past :func:`main`'s exit code, because the workflow records the traceback in
``analysis/lambda_runs/``.
"""
from __future__ import annotations

import json
import math
import sys
import time
import traceback
import zipfile
from pathlib import Path

import numpy as np

from vqcc import TARGET_GM_SCORE


def fetch_bundle(output_dir: str = "downloads") -> dict:
    """Download the verifier/auth essentials through the proven client path."""
    from vqcc.kaggle_client import KaggleClient

    client = KaggleClient(work_dir=".")
    need = not Path("downloads/competition/verifiers/dfthcsos/verify.py").is_file()
    need = need or not Path("downloads/competition/kickmix/kickmix.so").is_file()
    need = need or not Path("downloads/competition/verifiers/dfthcsos/FeMoCo76o113e.fcidump").is_file()
    if not need:
        return {"status": "present"}
    last = None
    for attempt in (1, 2, 3):
        try:
            files = client.download_competition_essentials(output_dir=output_dir)
            return {"status": "downloaded", "files": len(files)}
        except Exception as exc:  # noqa: BLE001 - recorded, not raised
            last = f"{type(exc).__name__}: {exc}"
            print(f"attempt {attempt} failed: {last}", flush=True)
            time.sleep(20 * attempt)
    return {"status": "failed", "error": last}


def unpack_archive(zip_path: Path, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(out_dir)
    npz = sorted(out_dir.rglob("submission.npz"))
    if not npz:
        raise FileNotFoundError("no submission.npz inside the archive")
    d = npz[0].parent
    return {
        "dfthcsos_dir": str(d),
        "angles": len(list(d.glob("angle_k_*"))),
        "members": len(list(out_dir.rglob("*"))),
    }


def bundle_dirs() -> tuple[Path, Path]:
    """Locate ``(verifiers_dir, kickmix_dir)`` from the proven discovery helper."""
    from vqcc.verifier_runner import VerifierPaths

    paths = VerifierPaths.discover(".")
    return paths.verifiers_dir, paths.kickmix_dir


def describe_bundle() -> dict:
    """Record exactly what the runner can see — the diagnosis that failed twice."""
    vdir, kdir = bundle_dirs()
    fcidump = vdir / "dfthcsos" / "FeMoCo76o113e.fcidump"
    verify_py = vdir / "dfthcsos" / "verify.py"
    so = kdir / "kickmix.so"
    return {
        "verifiers_dir": str(vdir),
        "kickmix_dir": str(kdir),
        "verify_py": verify_py.is_file(),
        "fcidump": fcidump.is_file(),
        "fcidump_bytes": fcidump.stat().st_size if fcidump.is_file() else 0,
        "kickmix_so": so.is_file(),
        "launch_dir": str(Path.cwd()),
    }


def run_search(dfth_dir: str, brot: int, record: float, top_k: int) -> dict:
    from vqcc.frontier_search import main as search_main

    vdir, _ = bundle_dirs()
    argv = [
        "--submission", dfth_dir,
        "--verifiers", str(vdir),
        "--brot", str(brot),
        "--record", str(record),
        "--top-k", str(top_k),
        "--out", "artifacts/lambda_search.json",
    ]
    return {"exit": search_main(argv), "verifiers_dir": str(vdir)}


def run_refit(dfth_dir: str, brot: int, h2_mode: str) -> dict:
    from vqcc.lambda_refit import main as refit_main

    vdir, _ = bundle_dirs()
    argv = [
        "--submission", dfth_dir,
        "--verifiers", str(vdir),
        "--brot", str(brot),
        "--mode", "both",
        "--h2-mode", h2_mode,
        "--top-k", "12",
        "--write-best", "artifacts/dfthcsos_collapsed",
        "--out", "artifacts/lambda_refit.json",
    ]
    return {"exit": refit_main(argv)}


def run_proxy(dfth_dir: str, brot: int, record: float, top_k: int = 10) -> dict:
    """Collapse campaign on the *proxy* scale: exact deltas, frontier-anchored absolutes.

    Needs neither the FCIDUMP nor `kickmix`, so it runs on the same cached bundle
    the archive step just used.  Its job is to answer "which `H2_I` line is
    optimal on the frontier's own scale", which is then handed to the official
    verifier by the build pipeline.
    """
    from vqcc.frontier_search import (
        FRONTIER_METRICS,
        apply_proxy_shift,
        h2_candidates,
        load_submission_dir,
        u_from_payload,
    )
    from vqcc.lambda_frontier import LambdaModel
    from vqcc.lambda_refit import write_candidate

    payload = load_submission_dir(dfth_dir, brot=brot)
    model = LambdaModel(
        u=u_from_payload(payload),
        w_shape=tuple(payload["W"].shape),
        w=payload["W"],
        h2_i=payload["H2_I"],
    )
    rows: list[dict] = []
    for cand in h2_candidates(model.w, model.h2_i):
        shift = apply_proxy_shift(model, model.w, cand.h2)
        rows.append(
            {
                "label": cand.label,
                "Lambda": shift["Lambda_estimate"],
                "delta_lambda_h2": shift["delta_lambda_h2_exact"],
                "E_gap": shift["E_gap"],
                "lambda_eff": shift["lambda_eff_estimate"],
                "e_gap_ok": bool(shift["E_gap"] > 3.914898),
            }
        )
    # Rank by the gate-feasible lambda_eff: E_gap is a hard wall, so a candidate
    # that dips below it is reported but can never be ranked first.
    rows.sort(key=lambda r: (not r["e_gap_ok"], r["lambda_eff"] if math.isfinite(r["lambda_eff"]) else float("inf")))
    best = next((r for r in rows if r["e_gap_ok"]), None)
    best_infeasible = rows[0] if rows else None
    out: dict = {
        "mode": "proxy",
        "proxy_scale": True,
        "anchored_at": FRONTIER_METRICS,
        "candidates": rows[:top_k],
        "best_feasible_e_gap": best,
        "best_any": best_infeasible,
        "note": (
            "lambda_h2 and E_gap deltas are EXACT; Lambda/E_gap/lambda_eff are on the "
            "frontier's reported scale; lambda_h1 and error_1 changes need the full "
            "spectrum and must be confirmed by the official verifier."
        ),
    }
    stage_target = best or best_infeasible
    if stage_target is not None:
        best = stage_target
        # Stage the matching candidate so the official verifier can price it.
        cand = next(c for c in h2_candidates(model.w, model.h2_i) if c.label == best["label"])
        from vqcc.lambda_refit import Candidate

        c = Candidate(label=best["label"], w=np.array(model.w, copy=True), h2=np.array(cand.h2, copy=True))
        c.metrics = {k: best[k] for k in ("Lambda", "E_gap", "lambda_eff")}
        c.metrics["proxy_scale"] = True
        try:
            write_candidate(dfth_dir, c, "artifacts/dfthcsos_proxy_best", label_suffix=" proxy")
            out["staged"] = "artifacts/dfthcsos_proxy_best"
        except Exception as exc:  # noqa: BLE001 - recorded
            out["staged_error"] = f"{type(exc).__name__}: {exc}"
    Path("artifacts/lambda_proxy.json").write_text(json.dumps(out, indent=2, default=str) + "\n")
    return out


def verify_candidate(verifiers: str = "downloads/competition/verifiers") -> dict:
    from vqcc.verifier_runner import VerifierPaths, VerifierRunner

    if not Path("artifacts/dfthcsos_collapsed/submission.npz").is_file():
        return {"status": "skipped", "reason": "no staged candidate"}
    runner = VerifierRunner(VerifierPaths.discover(".", verifiers_dir=verifiers))
    res = runner.verify_dfthcsos("artifacts/dfthcsos_collapsed", salt="")
    Path("artifacts/collapse_verify.json").write_text(
        json.dumps(res, indent=2, default=str) + "\n", encoding="utf-8"
    )
    return {k: res.get(k) for k in ("status", "cost", "ratio", "error")}


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    stage = args[0] if args else ""
    Path("artifacts").mkdir(exist_ok=True)
    try:
        if stage == "bundle":
            print(json.dumps(fetch_bundle(), indent=2))
        elif stage == "unpack":
            zip_path = Path(args[1])
            info = unpack_archive(zip_path, Path("downloads/archive/unpacked"))
            Path("artifacts/lambda_inputs.json").write_text(json.dumps(info, indent=2) + "\n")
            print(json.dumps(info, indent=2))
        elif stage == "proxy":
            info = json.loads(Path("artifacts/lambda_inputs.json").read_text())
            print(json.dumps(run_proxy(info["dfthcsos_dir"], 7, TARGET_GM_SCORE), indent=2, default=str))
        elif stage == "search":
            dfth = Path("artifacts/lambda_inputs.json")
            info = json.loads(dfth.read_text())
            print(json.dumps(run_search(info["dfthcsos_dir"], 7, TARGET_GM_SCORE, 10), indent=2))
        elif stage == "refit":
            info = json.loads(Path("artifacts/lambda_inputs.json").read_text())
            print(json.dumps(run_refit(info["dfthcsos_dir"], 7, "match"), indent=2))
        elif stage == "verify":
            print(json.dumps(verify_candidate(), indent=2, default=str))
        else:
            print(f"unknown stage {stage!r}", file=sys.stderr)
            return 2
    except Exception:  # noqa: BLE001 - the workflow records this
        print(traceback.format_exc())
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
