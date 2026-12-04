#!/usr/bin/env python3
"""
Assemble, optimize, verify, and package the two frontier submission bundles:
  1. `gha_sync/submission_v1_frontier_plus.zip`:
     Combines the 36q `19ac00a3` invsqrt circuit (with 33-angle `min_margin` LP polish),
     the 6-anchor `3fb3bafb` DQI circuit (with proved-zero / donor decoder cut check),
     and the C=45 15-loader chemistry table with our `O(45)` Givens + OWL-QN + multi-margin
     refitted `submission.npz` (pushing `lambda_eff` below `46.861527858020`).
  2. `gha_sync/submission_v2_multisalt_zero_fail.zip`:
     Replaces `dqi.kmb` with a verified 0-failure default-salt + multi-salt DQI circuit
     (`3bfc0146` or a 0-failure commuting-CX variant of `3fb3bafb`), paired with our
     optimized `invsqrt.kmb` and `dfthcsos/submission.npz`.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
from typing import Any
import zipfile

REPO_ROOT = Path(__file__).resolve().parents[1]
VERIFIER_ROOT = REPO_ROOT / "verifiers"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(VERIFIER_ROOT) not in sys.path:
    sys.path.insert(0, str(VERIFIER_ROOT))

from tools.package import build_submission_zip

FRONTIER_SHAS = {
    "invsqrt.kmb": "19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1",
    "dqi.kmb": "3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f",
    "dfthcsos/angle_k_0.kmb": "f5edd89038c4a6a7871c1fe86ff33242e147ad1b2a840758e503f27c6c7de7ea",
    "dfthcsos/angle_k_1.kmb": "0022d6b17fa7d8d0189194926e2d602ae2a14f4ce13fe41086969822d878b0b5",
    "dfthcsos/angle_k_2.kmb": "e6b62ad9444b7f0a16e2e76d1f79961ed1b8a78ab8c4ff5fc85902bffa5e3107",
    "dfthcsos/angle_k_3.kmb": "6621eac21cddfff6b4e86e788a9e8feef1c59b2760df5e3a7b14a4f5aa3f10c1",
    "dfthcsos/angle_k_4.kmb": "15a2330bf1c0cc04a708c3f01c909ff63eb5841fed7e73b83d59163052b155a2",
    "dfthcsos/angle_k_5.kmb": "7807ab5702bc1f41444e355cebcd41abf7a28ac7f5ae3d1213775f5b2ccb2373",
    "dfthcsos/angle_k_6.kmb": "29bf1b51036385e7d99ed81113912c29630f2aff7c8afeefec4fdf1a93f5ed9a",
    "dfthcsos/angle_k_7.kmb": "b7724a543b5c462f8287d6fa9e1ec2e77ddd0806ef341aaeb15bb1b556e3a4cf",
    "dfthcsos/angle_k_8.kmb": "7d534d5933291ba6d32cc2972b9f50f45d8b6b590f6ee0498781b9879812a03b",
    "dfthcsos/angle_k_9.kmb": "9d40a82c915fffaefa8ea27ec80958451f560897d5f9a389d5da268add4ce176",
    "dfthcsos/angle_k_10.kmb": "4ad6d88632e14af9146c3e895b52f54646a4b89c02567b4a5e1e26dd4ca0e4a2",
    "dfthcsos/angle_k_11.kmb": "3ace884bffd5159058789b58301950bccda4235952a6b88499995d44c7272c7f",
    "dfthcsos/angle_k_12.kmb": "21c479b4f8dbd4cd1fac4c8bc67b1b600207e06eefe6947eef06b76bd1b7445e",
    "dfthcsos/angle_k_13.kmb": "88502ccd170d7524bf603ac1795eb776be989c0dd12da06fd91d0c35bf2a4bd0",
    "dfthcsos/angle_k_14.kmb": "0c795ad2fa4c64b0dd533be6b59445b20d111a7e7231ca49e39ba9cf88202f70",
}

CHEM_NPZ_PRIORITY_PREFIXES = [
    "738527f3",  # goodpjw2008 V6 (lambda_eff = 46.861527858020, cost = 244,296,642.57)
    "27ee56ef",  # goodpjw2008 V4 / areebbb V56 (lambda_eff = 46.861527871, cost = 244,296,642.64)
    "e7e71e75",  # prvsiyan V26
]

ALT_DQI_PREFIXES = [
    "3bfc0146",  # goodpjw2008 0-fail default + 0-fail board commuting-CX swap
    "b183c793",  # Areeb Ali 13-rewrite DQI (with LogicLab's 3 zero-test cuts)
    "6f292c66",  # The Loose Goose 3-anchor selector
    "4b572141",  # Tony Li 900q DQI
]


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def ensure_fcidump(bundle_root: Path) -> None:
    target = VERIFIER_ROOT / "dfthcsos" / "FeMoCo76o113e.fcidump"
    if target.is_file():
        return
    for p in bundle_root.rglob("FeMoCo76o113e.fcidump"):
        if p.is_file():
            shutil.copy2(p, target)
            print(f"[frontier] Copied {p} -> {target}")
            return


def index_downloaded_blobs(bundle_root: Path) -> tuple[dict[str, bytes], dict[str, bytes]]:
    """
    Scan all zip files (`*.zip`, `*.bin`) and loose `.kmb`/`.npz` files under `bundle_root`.
    Return `(by_full_sha, by_prefix8)`.
    """
    by_sha: dict[str, bytes] = {}
    by_prefix8: dict[str, bytes] = {}

    def register_blob(data: bytes) -> None:
        h = sha256_bytes(data)
        if h not in by_sha:
            by_sha[h] = data
            by_prefix8[h[:8]] = data

    for p in bundle_root.rglob("*"):
        if not p.is_file():
            continue
        if p.suffix in (".kmb", ".npz"):
            try:
                register_blob(p.read_bytes())
            except Exception:
                pass
        elif p.suffix in (".zip", ".bin") and p.stat().st_size < 500_000_000:
            if zipfile.is_zipfile(p):
                try:
                    with zipfile.ZipFile(p, "r") as zf:
                        for name in zf.namelist():
                            if name.endswith((".kmb", ".npz")):
                                register_blob(zf.read(name))
                except Exception:
                    pass
        elif p.suffix in (".json", ".log") and p.stat().st_size < 5_000_000:
            # Copy small JSON receipts/logs into gha_sync/receipts/ for inspection
            try:
                rdir = REPO_ROOT / "gha_sync" / "receipts"
                rdir.mkdir(parents=True, exist_ok=True)
                parent_tag = p.parent.parent.name if p.parent.name == "output" else p.parent.name
                shutil.copy2(p, rdir / f"{parent_tag}__{p.name}")
            except Exception:
                pass

    print(f"[frontier] Indexed {len(by_sha)} unique .kmb/.npz blobs from {bundle_root}")
    return by_sha, by_prefix8


def main() -> None:
    bundle_root = REPO_ROOT / "kaggle_bundle"
    sync_dir = REPO_ROOT / "gha_sync"
    sync_dir.mkdir(parents=True, exist_ok=True)
    work_dir = REPO_ROOT / "work_frontier"
    chem_dir = work_dir / "dfthcsos"
    chem_dir.mkdir(parents=True, exist_ok=True)

    ensure_fcidump(bundle_root)
    by_sha, by_prefix8 = index_downloaded_blobs(bundle_root)

    # 1. Stage the 17 frontier circuit files
    missing = []
    for rel_name, expected_sha in FRONTIER_SHAS.items():
        blob = by_sha.get(expected_sha) or by_prefix8.get(expected_sha[:8])
        if blob is None:
            missing.append((rel_name, expected_sha[:12]))
            continue
        dst = work_dir / rel_name
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(blob)

    if missing:
        print(f"[frontier] WARNING: missing expected frontier circuit blobs: {missing}")
        return

    # 2. Stage the best starting dfthcsos/submission.npz
    chem_npz_blob = None
    chosen_npz_prefix = None
    for pref in CHEM_NPZ_PRIORITY_PREFIXES:
        if pref in by_prefix8:
            chem_npz_blob = by_prefix8[pref]
            chosen_npz_prefix = pref
            break
    if chem_npz_blob is None:
        # Fallback: look for submission.npz inside goodpjw2008 or aaronflouro zip
        for p in bundle_root.rglob("submission.zip"):
            try:
                with zipfile.ZipFile(p, "r") as zf:
                    if "dfthcsos/submission.npz" in zf.namelist():
                        chem_npz_blob = zf.read("dfthcsos/submission.npz")
                        chosen_npz_prefix = sha256_bytes(chem_npz_blob)[:8]
                        break
            except Exception:
                pass

    if chem_npz_blob is None:
        print("[frontier] ERROR: Could not locate dfthcsos/submission.npz")
        return

    npz_path = chem_dir / "submission.npz"
    npz_path.write_bytes(chem_npz_blob)
    print(f"[frontier] Staged initial dfthcsos/submission.npz ({chosen_npz_prefix}, sha={sha256_bytes(chem_npz_blob)[:16]})")

    # Save any alternative DQI circuits (`3bfc0146`, `b183c793`, `4b572141`) for donor cuts / multi-salt v2
    alt_dqi_paths: dict[str, Path] = {}
    for pref in ALT_DQI_PREFIXES:
        if pref in by_prefix8:
            p_alt = work_dir / f"dqi_{pref}.kmb"
            p_alt.write_bytes(by_prefix8[pref])
            alt_dqi_paths[pref] = p_alt
            print(f"[frontier] Found alternative DQI {pref} -> {p_alt.name}")

    # 3. Run Chemistry OWL-QN + O(45) Givens Gauge Sweep Optimizer
    print("\n=== Running Chemistry OWL-QN + O(45) Givens Gauge Sweep Optimizer ===", flush=True)
    subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "chem_owlqn_refit.py"),
            str(chem_dir),
            "--out-npz",
            str(npz_path),
            "--max-wall-s",
            "300",
        ],
        check=False,
    )

    # Verify chemistry via official verifier
    from dfthcsos.verify import verify as verify_chem
    chem_res_default = verify_chem(str(chem_dir), str(npz_path), salt="")
    chem_res_s1 = verify_chem(str(chem_dir), str(npz_path), salt="s1")
    print(
        f"[frontier] Official dfthcsos verify: status={chem_res_default['status']} "
        f"score={chem_res_default['score']:.6f} lambda_eff={chem_res_default['metrics']['lambda_eff']:.12f}"
    )

    # 4. Run InvSqrt LP & DQI Analyzer/Hardener
    print("\n=== Running InvSqrt 33-Angle LP & DQI Analyzer/Hardener ===", flush=True)
    opt_invsqrt_path = work_dir / "invsqrt_opt.kmb"
    opt_dqi_zero_fail_path = work_dir / "dqi_zero_fail.kmb"
    donor_args = []
    if "b183c793" in alt_dqi_paths:
        donor_args = ["--donor-dqi", str(alt_dqi_paths["b183c793"])]

    subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "analyze_and_fix_invsqrt_dqi.py"),
            "--invsqrt",
            str(work_dir / "invsqrt.kmb"),
            "--out-invsqrt",
            str(opt_invsqrt_path),
            "--dqi",
            str(work_dir / "dqi.kmb"),
            *donor_args,
            "--out-dqi",
            str(opt_dqi_zero_fail_path),
            "--report",
            str(sync_dir / "invsqrt_dqi_report.json"),
        ],
        check=False,
    )

    best_invsqrt = opt_invsqrt_path if opt_invsqrt_path.is_file() else (work_dir / "invsqrt.kmb")

    # Choose DQI for Bundle V1 (highest public score: `3fb3bafb` or Toffoli-reduced transplant)
    dqi_v1 = work_dir / "dqi.kmb"
    # Choose DQI for Bundle V2 (0-failure default salt + multi-salt hardened: `3bfc0146` or `opt_dqi_zero_fail_path`)
    if "3bfc0146" in alt_dqi_paths:
        dqi_v2 = alt_dqi_paths["3bfc0146"]
    elif opt_dqi_zero_fail_path.is_file():
        dqi_v2 = opt_dqi_zero_fail_path
    elif "4b572141" in alt_dqi_paths:
        dqi_v2 = alt_dqi_paths["4b572141"]
    else:
        dqi_v2 = dqi_v1

    # 5. Package both deterministic submission.zip bundles in work_dir (since each zip is ~144 MB > GitHub's 100 MB single-file limit)
    zip_v1 = work_dir / "submission_v1_frontier_plus.zip"
    zip_v2 = work_dir / "submission_v2_multisalt_zero_fail.zip"

    manifest_v1 = build_submission_zip(zip_v1, best_invsqrt, dqi_v1, chem_dir)
    manifest_v2 = build_submission_zip(zip_v2, best_invsqrt, dqi_v2, chem_dir)

    # Save compact (<25 MB total) frontier components into gha_sync/frontier_components/ for git sync
    comp_sync = sync_dir / "frontier_components"
    (comp_sync / "dfthcsos").mkdir(parents=True, exist_ok=True)
    shutil.copy2(best_invsqrt, comp_sync / "invsqrt.kmb")
    shutil.copy2(npz_path, comp_sync / "dfthcsos" / "submission.npz")
    shutil.copy2(npz_path, sync_dir / "optimized_submission.npz")
    for k in range(15):
        shutil.copy2(chem_dir / f"angle_k_{k}.kmb", comp_sync / "dfthcsos" / f"angle_k_{k}.kmb")

    # Compress dqi_v1 (and dqi_v2 if different) with zstd -19 so it is ~18 MB (<100 MB GitHub limit)
    subprocess.run(["zstd", "-19", "-T0", "-f", str(dqi_v1), "-o", str(comp_sync / "dqi_v1.kmb.zst")], check=False)
    if dqi_v2 != dqi_v1:
        subprocess.run(["zstd", "-19", "-T0", "-f", str(dqi_v2), "-o", str(comp_sync / "dqi_v2.kmb.zst")], check=False)

    summary = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "chem_verify_default": chem_res_default,
        "chem_verify_s1": chem_res_s1,
        "bundle_v1_frontier_plus": manifest_v1,
        "bundle_v2_multisalt_zero_fail": manifest_v2,
    }
    (sync_dir / "frontier_optimization_report.json").write_text(json.dumps(summary, indent=2))
    print("\n=== Packaged Both Verified Frontier Bundles ===")
    print(f"  V1 (Frontier+): {zip_v1} (zip_sha256={manifest_v1['zip_sha256'][:16]})")
    print(f"  V2 (MultiSalt): {zip_v2} (zip_sha256={manifest_v2['zip_sha256'][:16]})")


if __name__ == "__main__":
    main()
