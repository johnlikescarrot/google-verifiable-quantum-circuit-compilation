#!/usr/bin/env python3
"""Sync compact Top-10 Kaggle sources/logs/manifests into harvest/ and score all unique
invsqrt, dqi, and dfthcsos circuit/table members with kickmix-engine + official verifiers.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


REF_COSTS = {
    "invsqrt": 2076774.233715282,
    "dqi": 24439463583672.93,
    "dfthcsos": 3355599588.3155375,
}

TEXT_SYNC_EXTS = {
    ".ipynb",
    ".py",
    ".json",
    ".log",
    ".md",
    ".txt",
    ".csv",
    ".c",
    ".cc",
    ".cpp",
    ".h",
    ".hpp",
    ".rs",
    ".sh",
    ".toml",
    ".yaml",
    ".yml",
}
MAX_SINGLE_SYNC_BYTES = 2 * 1024 * 1024  # 2 MiB per text/source file
MAX_TOTAL_SYNC_BYTES = 32 * 1024 * 1024  # 32 MiB total in harvest/


def log(msg: str) -> None:
    print(f"[sync-score {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def sha256_dfthcsos_dir(d: Path) -> Optional[str]:
    npz = d / "submission.npz"
    if not npz.is_file():
        return None
    angles = sorted(d.glob("angle_k_*.km[xb]"), key=lambda p: int(p.stem.split("_")[-1]))
    if not angles:
        return None
    expected = [f"angle_k_{i}" for i in range(len(angles))]
    if [p.stem for p in angles] != expected:
        return None
    h = hashlib.sha256()
    for p in angles + [npz]:
        h.update(p.name.encode("utf-8"))
        h.update(sha256_file(p).encode("ascii"))
    return h.hexdigest()


def sync_compact_sources(harvest_out: Path, repo_harvest_dir: Path) -> Dict[str, Any]:
    """Copy manifests, notebooks, logs, and small source files into repo_harvest_dir."""
    if repo_harvest_dir.exists():
        shutil.rmtree(repo_harvest_dir)
    repo_harvest_dir.mkdir(parents=True, exist_ok=True)

    copied_files = 0
    total_bytes = 0
    skipped_large = []

    def _copy_tree_filtered(src_root: Path, dst_root: Path) -> None:
        nonlocal copied_files, total_bytes
        if not src_root.exists():
            return
        for p in sorted(src_root.rglob("*")):
            if not p.is_file():
                continue
            ext = p.suffix.lower()
            if ext not in TEXT_SYNC_EXTS:
                continue
            sz = p.stat().st_size
            rel = p.relative_to(src_root)
            if sz > MAX_SINGLE_SYNC_BYTES:
                skipped_large.append({"path": str(rel), "size": sz})
                continue
            if total_bytes + sz > MAX_TOTAL_SYNC_BYTES:
                skipped_large.append({"path": str(rel), "size": sz, "reason": "total_cap"})
                continue
            dest = dst_root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
            copied_files += 1
            total_bytes += sz

    _copy_tree_filtered(harvest_out / "manifests", repo_harvest_dir / "manifests")
    _copy_tree_filtered(harvest_out / "metric_notebook", repo_harvest_dir / "metric_notebook")
    _copy_tree_filtered(harvest_out / "notebooks", repo_harvest_dir / "top10_sources")
    _copy_tree_filtered(harvest_out / "inputs", repo_harvest_dir / "input_sources")

    return {
        "copied_files": copied_files,
        "total_bytes": total_bytes,
        "skipped_large": skipped_large,
    }


def find_verifiers_dir(comp_dir: Path) -> Optional[Path]:
    direct = comp_dir / "verifiers"
    if direct.is_dir():
        return direct
    for p in comp_dir.rglob("verify_submission_invsqrt.py"):
        return p.parent.parent
    return None


def run_kickmix_engine_verify(
    task: str, target_path: Path, verifiers_dir: Path, salt: str = "", threads: int = 4
) -> Dict[str, Any]:
    env = os.environ.copy()
    env["KICKMIX_ENGINE_VERIFIERS"] = str(verifiers_dir)
    cmd = [
        sys.executable,
        "-m",
        "kickmix_engine",
        "verify",
        task,
        str(target_path),
        "--salt",
        salt,
        "--threads",
        str(threads),
    ]
    t0 = time.monotonic()
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=600)
    elapsed = round(time.monotonic() - t0, 2)
    stdout = (proc.stdout or "").strip()
    parsed: Dict[str, Any] = {}
    if stdout:
        for line in reversed(stdout.splitlines()):
            line = line.strip()
            if line.startswith("{") and line.endswith("}"):
                try:
                    parsed = json.loads(line)
                    break
                except Exception:
                    pass
    passed = proc.returncode == 0 and bool(parsed) and parsed.get("status") != "FAIL"
    cost = parsed.get("score") if passed else None
    ratio = (REF_COSTS[task] / float(cost)) if (passed and cost and float(cost) > 0) else None
    return {
        "pass": passed,
        "returncode": proc.returncode,
        "seconds": elapsed,
        "cost": cost,
        "ratio": ratio,
        "summary": parsed,
        "stderr_tail": (proc.stderr or "")[-400:] if not passed else "",
    }


def scan_and_collect_candidates(
    harvest_out: Path, stage_root: Path
) -> Dict[str, Dict[str, Dict[str, Any]]]:
    """Scan notebooks and inputs (including .zip files) and stage unique members by SHA-256."""
    stage_root.mkdir(parents=True, exist_ok=True)
    members: Dict[str, Dict[str, Dict[str, Any]]] = {
        "invsqrt": {},
        "dqi": {},
        "dfthcsos": {},
    }

    def _register_file(task: str, src_file: Path, origin: str) -> None:
        digest = sha256_file(src_file)
        if digest in members[task]:
            members[task][digest]["origins"].append(origin)
            return
        ext = src_file.suffix.lower()
        dest = stage_root / task / f"{digest[:12]}{ext}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_file, dest)
        members[task][digest] = {
            "sha256": digest,
            "sha12": digest[:12],
            "staged_path": str(dest),
            "size_bytes": dest.stat().st_size,
            "origins": [origin],
        }

    def _register_dfthcsos(src_dir: Path, origin: str) -> None:
        digest = sha256_dfthcsos_dir(src_dir)
        if not digest:
            return
        if digest in members["dfthcsos"]:
            members["dfthcsos"][digest]["origins"].append(origin)
            return
        dest_sub = stage_root / "dfthcsos" / digest[:12] / "dfthcsos"
        dest_sub.mkdir(parents=True, exist_ok=True)
        total_sz = 0
        for p in sorted(src_dir.iterdir()):
            if p.is_file() and (p.name == "submission.npz" or p.name.startswith("angle_k_")):
                shutil.copy2(p, dest_sub / p.name)
                total_sz += (dest_sub / p.name).stat().st_size
        members["dfthcsos"][digest] = {
            "sha256": digest,
            "sha12": digest[:12],
            "staged_path": str(dest_sub),
            "size_bytes": total_sz,
            "origins": [origin],
        }

    def _scan_tree(tree_root: Path, label_prefix: str) -> None:
        if not tree_root.exists():
            return
        # 1. Loose dfthcsos directories
        for npz in sorted(tree_root.rglob("submission.npz")):
            parent = npz.parent
            if list(parent.glob("angle_k_*.km[xb]")):
                rel = str(parent.relative_to(tree_root))
                _register_dfthcsos(parent, f"{label_prefix}:{rel}")

        # 2. Loose invsqrt / dqi files
        for km in sorted(tree_root.rglob("*.km[xb]")):
            low = km.name.lower()
            rel = str(km.relative_to(tree_root))
            if low.startswith("invsqrt") or km.parent.name.lower() == "invsqrt":
                _register_file("invsqrt", km, f"{label_prefix}:{rel}")
            elif low.startswith("dqi") or km.parent.name.lower() == "dqi":
                _register_file("dqi", km, f"{label_prefix}:{rel}")

        # 3. Zip archives (e.g. submission.zip)
        for zpath in sorted(tree_root.rglob("*.zip")):
            rel = str(zpath.relative_to(tree_root))
            try:
                with zipfile.ZipFile(zpath, "r") as zf:
                    names = zf.namelist()
                    has_relevant = any(
                        n.endswith((".kmb", ".kmx", "submission.npz")) for n in names
                    )
                    if not has_relevant:
                        continue
                    with tempfile.TemporaryDirectory(prefix="vqcc_uz_") as tmpd:
                        tpath = Path(tmpd)
                        zf.extractall(tpath)
                        for npz in sorted(tpath.rglob("submission.npz")):
                            if list(npz.parent.glob("angle_k_*.km[xb]")):
                                _register_dfthcsos(npz.parent, f"{label_prefix}:{rel}!dfthcsos")
                        for km in sorted(tpath.rglob("*.km[xb]")):
                            low = km.name.lower()
                            if low.startswith("invsqrt"):
                                _register_file("invsqrt", km, f"{label_prefix}:{rel}!{km.name}")
                            elif low.startswith("dqi"):
                                _register_file("dqi", km, f"{label_prefix}:{rel}!{km.name}")
            except Exception as exc:
                log(f"Warning: could not inspect zip {zpath}: {exc}")

    _scan_tree(harvest_out / "notebooks", "notebooks")
    _scan_tree(harvest_out / "inputs", "inputs")
    return members


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--harvest-out", type=Path, default=Path("/tmp/harvest_out"))
    parser.add_argument("--repo-harvest-dir", type=Path, default=Path("harvest"))
    parser.add_argument("--best-members-dir", type=Path, default=Path("/tmp/best_members"))
    args = parser.parse_args()

    harvest_out = args.harvest_out.resolve()
    repo_harvest = args.repo_harvest_dir.resolve()
    best_dir = args.best_members_dir.resolve()
    best_dir.mkdir(parents=True, exist_ok=True)

    # 1. Sync compact sources, logs, and manifests
    sync_stats = sync_compact_sources(harvest_out, repo_harvest)
    log(
        f"Synced {sync_stats['copied_files']} text/source files "
        f"({sync_stats['total_bytes'] / (1024**2):.2f} MiB) into {repo_harvest}"
    )

    verifiers_dir = find_verifiers_dir(harvest_out / "competition")
    if verifiers_dir is None:
        log("WARNING: verifiers/ directory not found; skipping automated scoring")
        return 0
    log(f"Found official verifiers at {verifiers_dir}")

    # 2. Collect all unique candidate members across notebooks & inputs
    stage_root = Path("/tmp/staged_unique_members")
    members = scan_and_collect_candidates(harvest_out, stage_root)
    for task in ("invsqrt", "dqi", "dfthcsos"):
        log(f"Discovered {len(members[task])} unique '{task}' candidates")

    # 3. Score every unique candidate on public salt ""
    scored_results: Dict[str, List[Dict[str, Any]]] = {"invsqrt": [], "dqi": [], "dfthcsos": []}
    for task in ("invsqrt", "dfthcsos", "dqi"):
        for digest, info in members[task].items():
            target = Path(info["staged_path"])
            # For kickmix-engine verify dfthcsos, pass parent or dfthcsos dir itself (README shows dfthcsos/)
            log(f"Scoring {task} {info['sha12']} ({info['size_bytes'] / (1024**2):.2f} MiB) from {info['origins'][0]}...")
            res = run_kickmix_engine_verify(task, target, verifiers_dir, salt="", threads=4)
            entry = {
                **info,
                "salt_empty": res,
            }
            log(
                f"  -> pass={res['pass']} ratio={res['ratio']} "
                f"Q={res['summary'].get('num_qubits')} T={res['summary'].get('toffoli_count')} "
                f"({res['seconds']}s)"
            )
            scored_results[task].append(entry)

        scored_results[task].sort(
            key=lambda x: (bool(x["salt_empty"]["pass"]), x["salt_empty"]["ratio"] or -1.0),
            reverse=True,
        )

    # 4. Multi-salt robustness check on top 4 dqi candidates (8 deterministic salts)
    test_salts = [f"arena-robustness-salt-{i:02d}-880898ca" for i in range(8)]
    for dqi_entry in scored_results["dqi"][:4]:
        if not dqi_entry["salt_empty"]["pass"]:
            continue
        target = Path(dqi_entry["staged_path"])
        multi = []
        for s in test_salts:
            r = run_kickmix_engine_verify("dqi", target, verifiers_dir, salt=s, threads=4)
            multi.append(
                {
                    "salt": s,
                    "pass": r["pass"],
                    "ratio": r["ratio"],
                    "failed_shots": r["summary"].get("num_failed_shots"),
                }
            )
        ratios = [m["ratio"] for m in multi if m["pass"] and m["ratio"]]
        dqi_entry["multi_salt_8"] = {
            "all_pass": all(m["pass"] for m in multi),
            "geomean_ratio": (math.prod(ratios) ** (1.0 / len(ratios))) if ratios else None,
            "zero_failure_count": sum(1 for m in multi if m.get("failed_shots") == 0),
            "runs": multi,
        }
        log(
            f"DQI {dqi_entry['sha12']} 8-salt geomean={dqi_entry['multi_salt_8']['geomean_ratio']} "
            f"(0-fail on {dqi_entry['multi_salt_8']['zero_failure_count']}/8)"
        )

    # 5. Stage top 3 binary candidates per task into /tmp/best_members for fast artifact download
    for task in ("invsqrt", "dqi", "dfthcsos"):
        for rank_i, entry in enumerate(scored_results[task][:3], start=1):
            src_p = Path(entry["staged_path"])
            dst_p = best_dir / task / f"top{rank_i}_{entry['sha12']}"
            dst_p.mkdir(parents=True, exist_ok=True)
            if src_p.is_dir():
                shutil.copytree(src_p, dst_p / "dfthcsos", dirs_exist_ok=True)
            else:
                shutil.copy2(src_p, dst_p / src_p.name)

    # Compute best composite score on salt=""
    best_ratios = {}
    for task in ("invsqrt", "dqi", "dfthcsos"):
        if scored_results[task] and scored_results[task][0]["salt_empty"]["pass"]:
            best_ratios[task] = scored_results[task][0]["salt_empty"]["ratio"]
    composite_gm = (
        math.prod(best_ratios.values()) ** (1.0 / 3.0) if len(best_ratios) == 3 else None
    )
    log(f"Best harvested per-task ratios (salt=''): {best_ratios} => composite GM = {composite_gm}")

    scores_report = {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sync_stats": sync_stats,
        "best_per_task_ratios_salt_empty": best_ratios,
        "best_harvested_composite_gm_salt_empty": composite_gm,
        "candidates": scored_results,
    }
    manifests_out = repo_harvest / "manifests"
    manifests_out.mkdir(parents=True, exist_ok=True)
    (manifests_out / "member_scores.json").write_text(
        json.dumps(scores_report, indent=2, default=str), encoding="utf-8"
    )

    # Write human-readable overview markdown
    lines = [
        "# VQCC Top-10 Kaggle Harvest & Exact Verification Overview",
        "",
        f"- **Best Harvested Composite Score (`salt=''`)**: `{composite_gm}`",
        f"- **Target to Exceed**: `35.26648`",
        "",
        "## Best Discovered Candidates per Task (`salt=''`)",
        "",
        "| Task | SHA-12 | Ratio (`salt=''`) | Cost | Qubits | Toffolis | Primary Origin |",
        "|---|---|---:|---:|---:|---:|---|",
    ]
    for task in ("invsqrt", "dqi", "dfthcsos"):
        for e in scored_results[task][:5]:
            se = e["salt_empty"]
            summ = se.get("summary") or {}
            r_str = f"{se['ratio']:.6f}" if se.get("ratio") else "FAIL"
            c_str = f"{se['cost']:.4f}" if se.get("cost") else "-"
            lines.append(
                f"| `{task}` | `{e['sha12']}` | {r_str} | {c_str} | "
                f"{summ.get('num_qubits', '-')} | {summ.get('toffoli_count', '-')} | "
                f"`{e['origins'][0]}` |"
            )
    (manifests_out / "harvest_overview.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
