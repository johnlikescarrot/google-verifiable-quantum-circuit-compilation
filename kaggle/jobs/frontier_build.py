"""Kaggle job: portfolio build + multi-salt verification + frontier optimization.

Runs on a Kaggle CPU kernel, where:
  * the competition data is mounted read-only at ``/kaggle/input`` (kickmix + verifiers);
  * a dataset containing the public frontier candidates (``vqcc-probe-kernels``) is mounted;
  * our own source tree arrives either as a dataset or a tarball URL env var.

It (1) stages the best candidate portfolio, (2) verifies it across salts with the
official verifiers, (3) then spends the remaining time on the task-specific
optimizers, re-verifying every improvement, and publishes ``submission.zip`` plus a
verification summary as a Kaggle dataset so GitHub Actions can pick it up.

Environment knobs (set them on the *kernel* via metadata ``env``):
  VQCC_REPO_TAR_URL   tarball URL of the repository source (GitHub codeload)
  VQCC_BUNDLE_DATASET dataset ref with the frontier candidates (default: vqcc-probe-kernels)
  VQCC_PLAN           JSON plan: {"salts": [...], "budget_s": N, "optimize": bool, ...}
  VQCC_PUBLISH_SLUG   dataset slug to publish results to
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from typing import Any

PUBLISH_SLUG = os.environ.get("VQCC_PUBLISH_SLUG", "vqcc-frontier-build")
PUBLISH_TITLE = os.environ.get("VQCC_PUBLISH_TITLE", "VQCC frontier build (submission + verification)")

COMP_CANDIDATES = (
    "/kaggle/input/competitions/google-verifiable-quantum-circuit-compilation",
    "/kaggle/input/google-verifiable-quantum-circuit-compilation",
)


def _find_competition() -> Path:
    for cand in COMP_CANDIDATES:
        if Path(cand).is_dir():
            return Path(cand)
    for root, dirs, files in os.walk("/kaggle/input"):
        if "verifiers" in dirs and "kickmix" in dirs:
            return Path(root)
    raise RuntimeError("competition data (verifiers/ + kickmix/) not found under /kaggle/input")


def _find_bundle(log) -> Path | None:
    ref = os.environ.get("VQCC_BUNDLE_DATASET", "")
    for root, dirs, files in os.walk("/kaggle/input"):
        if "top10" in dirs or "selfplay" in dirs:
            log("bundle mount found:", root)
            return Path(root)
        if "dataset-metadata.json" in files and "probe" in root:
            return Path(root)
    if ref:
        dest = Path("/kaggle/working/bundle")
        if subprocess.run(["kaggle", "datasets", "download", "-d", ref, "-p", str(dest), "--unzip"],
                          capture_output=True, text=True).returncode == 0:
            return dest
    return None


def _install_deps() -> None:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "requests"], check=False)


def _load_plan() -> dict[str, Any]:
    raw = os.environ.get("VQCC_PLAN", "").strip()
    plan = json.loads(raw) if raw else {}
    plan.setdefault("salts", ["", "private-1"])
    plan.setdefault("optimize", True)
    plan.setdefault("budget_s", 8 * 3600)
    plan.setdefault("stage_a_shots_x", 64)
    plan.setdefault("stage_a_dqi_shots", 4096)
    plan.setdefault("stage_a_dfth_shots", 4)
    return plan


def run(work: Path, kaggle_input: Path, log) -> dict[str, Any]:  # noqa: C901
    t0 = time.time()
    sys.path.insert(0, str(work / "repo" / "src"))
    os.environ["PYTHONPATH"] = str(work / "repo" / "src")
    _install_deps()

    # ---- repo source
    repo = work / "repo"
    if not (repo / "src" / "vqcc" / "__init__.py").is_file():
        tar_url = os.environ.get("VQCC_REPO_TAR_URL", "").strip()
        tar_local = Path(os.environ.get("VQCC_REPO_TAR", "/kaggle/working/repo.tar.gz"))
        if tar_local.is_file():
            import tarfile

            with tarfile.open(tar_local, "r:gz") as tf:
                tf.extractall(repo)
        elif tar_url:
            repo.mkdir(parents=True, exist_ok=True)
            tmp = work / "repo.tar.gz"
            subprocess.run(["curl", "-LsSf", tar_url, "-o", str(tmp)], check=True)
            import tarfile

            with tarfile.open(tmp, "r:gz") as tf:
                tf.extractall(repo)
        else:
            raise RuntimeError("no repo source: set VQCC_REPO_TAR_URL")
    if (repo / "src").is_dir():
        src_root = repo
    else:
        nested = [p for p in repo.iterdir() if p.is_dir()]
        src_root = nested[0] if nested and (nested[0] / "src").is_dir() else repo
    log("repo at", src_root)

    # ---- competition data
    comp = _find_competition()
    kick = comp / "kickmix"
    vers = comp / "verifiers"
    log("competition:", comp)
    work_dirs = work / "workdir"
    (work_dirs / "downloads" / "competition").mkdir(parents=True, exist_ok=True)
    link = work_dirs / "downloads" / "competition" / "kickmix"
    if not link.exists():
        shutil.copytree(kick, link)
    link_v = work_dirs / "downloads" / "competition" / "verifiers"
    if not link_v.exists():
        shutil.copytree(vers, link_v)

    # ---- bundle with candidates
    bundle = _find_bundle(log)
    if bundle is not None:
        dst = work_dirs / "downloads"
        for name in ("top10", "selfplay", "kernels", "datasets"):
            if (bundle / name).is_dir() and not (dst / name).exists():
                shutil.copytree(bundle / name, dst / name)
                log("copied bundle dir", name)
        if (bundle / "probe").is_dir() and not (dst / "probe").exists():
            shutil.copytree(bundle / "probe", dst / "probe")
        log("bundle contents:", [p.name for p in dst.iterdir()])

    sys.path.insert(0, str(src_root / "src"))
    from vqcc.build_submission import discover_candidate_pool  # noqa: E402

    pool = discover_candidate_pool(
        work_dirs, manifest_path="analysis/top10_manifest.json", include_sample_submission=True
    )
    log("candidate pool:", {k: len(v) for k, v in pool.items()})
    if not all(pool.values()):
        # fall back to competition sample submission for any empty task
        sample = work_dirs / "downloads" / "competition" / "sample_submission"
        shutil.copytree(comp / "sample_submission", sample, dirs_exist_ok=True)
        pool = discover_candidate_pool(
            work_dirs, manifest_path="analysis/top10_manifest.json", include_sample_submission=True
        )
        log("pool after sample fallback:", {k: len(v) for k, v in pool.items()})

    plan = _load_plan()
    log("plan:", json.dumps({k: plan[k] for k in plan if k != "salts"}), "salts:", plan["salts"])

    from vqcc.verifier_runner import VerifierRunner, VerifierPaths

    runner = VerifierRunner(work_dir=work_dirs)
    out_dir = work / "out" / "submission"
    out_dir.mkdir(parents=True, exist_ok=True)

    summary = build_and_optimize(
        work_dirs, pool, runner, plan, out_dir, src_root, log, t0
    )
    zip_path = work / "out" / "submission.zip"
    pack(out_dir, zip_path)
    summary["submission_zip_sha256"] = _sha(zip_path)
    summary["submission_zip_bytes"] = zip_path.stat().st_size
    (work / "out" / "verification_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    log("summary ->", json.dumps({k: summary[k] for k in ("worst_salt_gm_score", "all_salts_pass") if k in summary}))
    return {"worst_salt_gm_score": summary.get("worst_salt_gm_score"),
            "all_salts_pass": summary.get("all_salts_pass"),
            "zip_sha256": summary["submission_zip_sha256"]}


def build_and_optimize(work_dirs, pool, runner, plan, out_dir, src_root, log, t0):  # noqa: C901
    from vqcc.build_submission import stage_submission_dir
    from vqcc.optimizers.dfthcsos_opt import optimize_dfthcsos
    from vqcc.optimizers.dqi_opt import optimize_dqi
    from vqcc.optimizers.invsqrt_opt import optimize_invsqrt

    budget_s = float(plan["budget_s"])
    salts = list(plan["salts"])
    deadline = t0 + budget_s

    # ---- Stage A: cheap screening on the default salt
    ranked: dict[str, list[tuple[float, Any]]] = {"invsqrt": [], "dqi": [], "dfthcsos": []}
    for cand in pool["invsqrt"]:
        res = runner.verify_invsqrt(cand.path, salt="", shots_per_x=plan["stage_a_shots_x"])
        if res["status"] == "PASS" and res["cost"]:
            ranked["invsqrt"].append((float(res["cost"]), cand))
    for cand in pool["dqi"]:
        res = runner.verify_dqi(cand.path, salt="", num_shots=plan["stage_a_dqi_shots"])
        if res["status"] == "PASS" and res["cost"]:
            ranked["dqi"].append((float(res["cost"]), cand))
    for cand in pool["dfthcsos"]:
        res = runner.verify_dfthcsos(cand.path, salt="", shots_per_address=plan["stage_a_dfth_shots"])
        if res["status"] == "PASS" and res["cost"]:
            ranked["dfthcsos"].append((float(res["cost"]), cand))
    for task in ranked:
        ranked[task].sort(key=lambda t: t[0])
        log(f"{task}: {len(ranked[task])} passing candidates; best={ranked[task][0][0] if ranked[task] else None}")
        if not ranked[task]:
            raise RuntimeError(f"no passing candidate for {task}")

    picks = {task: ranked[task][0][1] for task in ranked}
    diagnostics: dict[str, Any] = {}

    # ---- optimization phase
    if plan.get("optimize", True):
        opt_dir = work_dirs / "artifacts" / "_opt"
        opt_dir.mkdir(parents=True, exist_ok=True)
        order = plan.get("order", ["dfthcsos", "invsqrt", "dqi"])
        for task in order:
            remaining = deadline - time.time()
            if remaining < 600:
                log("no time left for", task)
                break
            share = plan.get("share", {}).get(task, 0.33)
            cap = min(remaining - 300, max(120, share * (deadline - t0)))
            base_cost = ranked[task][0][0]
            try:
                if task == "invsqrt":
                    out_p = opt_dir / "invsqrt.kmb"
                    res = optimize_invsqrt(
                        picks["invsqrt"].path, out_p,
                        verifier_runner=runner,
                        kickmix_dir=runner.paths.kickmix_dir,
                        verifiers_dir=runner.paths.verifiers_dir,
                        verify_salts=salts[:2],
                        max_seconds=cap,
                        baseline_cost=base_cost,
                    )
                    ok = bool(res.improved and out_p.is_file())
                    if ok:
                        from vqcc.build_submission import CandidateItem
                        from vqcc.verifier_runner import compute_sha256

                        picks["invsqrt"] = CandidateItem("invsqrt", out_p, "optimized", compute_sha256(out_p))
                elif task == "dqi":
                    out_p = opt_dir / "dqi.kmb"
                    res = optimize_dqi(
                        picks["dqi"].path, out_p,
                        verifier_runner=runner,
                        kickmix_dir=runner.paths.kickmix_dir,
                        verifiers_dir=runner.paths.verifiers_dir,
                        verify_salts=salts,
                        max_seconds=cap,
                        baseline_cost=base_cost,
                    )
                    ok = bool(res.improved and out_p.is_file())
                    if ok:
                        from vqcc.build_submission import CandidateItem
                        from vqcc.verifier_runner import compute_sha256

                        picks["dqi"] = CandidateItem("dqi", out_p, "optimized", compute_sha256(out_p))
                else:
                    out_p = opt_dir / "dfthcsos"
                    res = optimize_dfthcsos(
                        picks["dfthcsos"].path, out_p,
                        verifier_runner=runner,
                        kickmix_dir=runner.paths.kickmix_dir,
                        verifiers_dir=runner.paths.verifiers_dir,
                        verify_salts=salts[:1],
                        max_seconds=cap,
                        baseline_cost=base_cost if plan["stage_a_dfth_shots"] is None else None,
                    )
                    ok = bool(res.improved and (out_p / "submission.npz").is_file())
                    if ok:
                        from vqcc.build_submission import _dfthcsos_fingerprint, CandidateItem

                        picks["dfthcsos"] = CandidateItem(
                            "dfthcsos", out_p, "optimized", _dfthcsos_fingerprint(out_p)
                        )
                diagnostics[task] = {
                    "improved": bool(ok),
                    "baseline_cost": base_cost,
                    "optimized_cost": getattr(res, "optimized_cost", None),
                    "metrics": getattr(res, "metrics", {}),
                    "notes": getattr(res, "notes", ""),
                }
                log(f"[{task}] optimizer improved={ok} cost={getattr(res, 'optimized_cost', None)}")
            except Exception as exc:  # noqa: BLE001
                import traceback

                diagnostics[task] = {"error": f"{type(exc).__name__}: {exc}",
                                     "traceback": traceback.format_exc()[-3000:]}
                log(f"[{task}] optimizer failed: {exc}")

    # ---- final staging + multi-salt verification
    stage_submission_dir(
        out_dir,
        invsqrt_path=picks["invsqrt"].path,
        dqi_path=picks["dqi"].path,
        dfthcsos_dir=picks["dfthcsos"].path,
        kickmix_dir=runner.paths.kickmix_dir,
    )
    zip_tmp = out_dir.parent / "submission.zip"
    pack(out_dir, zip_tmp)
    summary = runner.verify_submission_zip(
        zip_tmp,
        salts=salts,
        stage="B",
        total_budget_s=max(600.0, deadline - time.time()),
        shots_per_x=None,
        dqi_num_shots=None,
        shots_per_address=None,
        strict_margins=plan.get("strict_margins", False),
        candidate_provenance={
            "invsqrt": picks["invsqrt"].source_label,
            "dqi": picks["dqi"].source_label,
            "dfthcsos": picks["dfthcsos"].source_label,
        },
    )
    summary["optimizer_diagnostics"] = diagnostics
    summary["plan"] = {k: v for k, v in plan.items() if k != "salts"}
    log("verification done: all_pass=", summary["all_salts_pass"],
        "worst=", summary["worst_salt_gm_score"])
    return summary


def pack(staging_dir: Path, out_zip: Path) -> Path:
    if out_zip.exists():
        out_zip.unlink()
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(staging_dir.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(staging_dir).as_posix())
    return out_zip


def _sha(path: Path) -> str:
    import hashlib

    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
