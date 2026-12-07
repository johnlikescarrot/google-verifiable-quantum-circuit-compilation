"""Fast Experiment Lab #4:
1) dfthcsos angle_k_9 exact output-stage dump + Joint Bilinear GF(2) solver test on J=5,9,10,11
2) invsqrt 19ac00a3 exact qubit/phase/HMR anatomy (0..10500 & 11620..35426)
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from pathlib import Path
from typing import Any

import numpy as np

from vqcc.research_audit import _redact
from vqcc.verifier_runner import VerifierPaths


def lab_dfthcsos(dfth_dir: Path, vpaths: VerifierPaths, km: Any) -> dict[str, Any]:
    sys.path.insert(0, str(vpaths.verifiers_dir))
    sys.path.insert(0, str(vpaths.kickmix_dir))
    from dfthcsos.verify import load_tree_edges

    npz_path = dfth_dir / "submission.npz"
    z = np.load(npz_path, allow_pickle=False)
    angle_words = np.array(z["angle_words"], dtype=np.int64)
    A, num_angles = angle_words.shape
    brot = max(1, int(angle_words.max()).bit_length())
    tree_edges = load_tree_edges(None, dfth_dir)

    # Dissect angle_k_9 output stage
    c9 = km.Circuit.from_file(str(dfth_dir / "angle_k_9.kmb"), format="kmb")
    ops = [ln for ln in str(c9).splitlines() if ln and not ln.startswith(("APPEND_TO_REGISTER", "REGISTER"))]

    # Find last CCX targeting >= 46
    last_basis_idx = max(
        i for i, ln in enumerate(ops)
        if ln.startswith("CCX ") and int(ln.split()[3][1:]) >= 46
    )
    # Find first CCX targeting < 46
    first_out_idx = min(
        i for i, ln in enumerate(ops)
        if ln.startswith("CCX ") and int(ln.split()[3][1:]) < 46
    )
    # Summarize ops between first_out_idx and end (excluding uncomputation if any)
    out_region = ops[first_out_idx : min(len(ops), first_out_idx + 220)]

    # Test J=5, 9, 10, 11 with dead-entry mask and check rank(R_2)
    vec = np.zeros((A, num_angles + 1), dtype=np.float64)
    vec[:, 0] = 1.0
    amp = np.zeros((A, num_angles), dtype=np.float64)
    scale = float(1 << (brot - 1))
    for idx, (p, c) in enumerate(tree_edges):
        amp[:, idx] = np.abs(vec[:, p])
        ang = np.pi * angle_words[:, idx] / scale
        pv, cv = vec[:, p].copy(), vec[:, c].copy()
        co, si = np.cos(ang), np.sin(ang)
        vec[:, p] = co * pv - si * cv
        vec[:, c] = si * pv + co * cv
    dead = amp < 1e-13

    # Build delta for k=9 (angles 45..50) and test column/row structure
    from vqcc.optimizers.dfthcsos_opt import synthesize_anf_table
    delta_k9 = angle_words[:, 45:50].copy()
    # Apply dead-entry don't-cares? Wait: check if setting dead entries to 0 helps
    plan_std = synthesize_anf_table(delta_k9, brot, max_temp_qubits=82, seed=0)

    # Check if there is a known linear predictor on dead entries -> what happens on live rows only!
    live_rows = ~np.all(dead[:, 45:50], axis=1)
    # Per-entry live mask: (A, 5)
    live_k9 = ~dead[:, 45:50]

    # Count CCXs in angle_k_9 vs angle_k_0..14
    k_stats = []
    for k in range(15):
        ck = km.Circuit.from_file(str(dfth_dir / f"angle_k_{k}.kmb"), format="kmb")
        kops = [ln for ln in str(ck).splitlines() if ln and not ln.startswith(("APPEND_TO_REGISTER", "REGISTER"))]
        b_ccx = sum(1 for ln in kops if ln.startswith("CCX ") and int(ln.split()[3][1:]) >= 46)
        o_ccx = sum(1 for ln in kops if ln.startswith("CCX ") and int(ln.split()[3][1:]) < 46)
        cx_cnt = sum(1 for ln in kops if ln.startswith("CX "))
        hmr_cnt = sum(1 for ln in kops if ln.startswith("HMR "))
        k_stats.append({
            "k": k, "ops": len(kops), "basis_ccx": b_ccx, "out_ccx": o_ccx,
            "cx": cx_cnt, "hmr": hmr_cnt, "dead_entries": int(dead[:, 5*k:5*(k+1)].sum()),
        })

    return {
        "last_basis_idx": last_basis_idx,
        "first_out_idx": first_out_idx,
        "total_ops_k9": len(ops),
        "out_region_first_220": out_region,
        "std_anf_k9": {
            "W_init": plan_std["W_init"],
            "n_ccx": plan_std["n_ccx"],
            "tot_tof": plan_std["total_toffoli_per_pass"],
        },
        "all_15_k_stats": k_stats,
        "live_rows_k9": int(live_rows.sum()),
    }


def lab_invsqrt(inv_path: Path, km: Any) -> dict[str, Any]:
    c = km.Circuit.from_file(str(inv_path), format="kmb")
    ops = [ln for ln in str(c).splitlines() if ln and not ln.startswith(("APPEND_TO_REGISTER", "REGISTER"))]

    # Per-500-op phase breakdown of ops, toffoli, cx, hmr, z_pow, push, active qubits
    phases = []
    for s in range(0, len(ops), 1000):
        ch = ops[s : s + 1000]
        tof = sum(1 for l in ch if l.startswith(("CCX ", "CCZ ", "CSWAP ")))
        cx = sum(1 for l in ch if l.startswith("CX "))
        hmr = sum(1 for l in ch if l.startswith("HMR "))
        zp = sum(1 for l in ch if l.startswith("Z_POW "))
        pc = sum(1 for l in ch if l.startswith("PUSH_CONDITION "))
        tgts = sorted({int(t[1:]) for l in ch for t in l.split()[1:] if t.startswith("q") and t[1:].isdigit()})
        phases.append({
            "s": s, "e": s + len(ch), "tof": tof, "cx": cx, "hmr": hmr, "z_pow": zp, "push": pc,
            "n_q": len(tgts), "q_min": min(tgts) if tgts else -1, "q_max": max(tgts) if tgts else -1,
        })

    # Also sample 0..250, 700..1000, 2000..2250, 5000..5250, 8000..8250, 12000..12250
    return {
        "num_ops": len(ops),
        "phases_1k": phases,
        "ops_0_250": ops[:250],
        "ops_700_950": ops[700:950],
        "ops_2000_2200": ops[2000:2200],
        "ops_5000_5200": ops[5000:5200],
        "ops_12000_12200": ops[12000:12200],
    }


def run_lab(work_dir: Path) -> dict[str, Any]:
    out: dict[str, Any] = {}
    try:
        vpaths = VerifierPaths.discover(work_dir)
        sys.path.insert(0, str(vpaths.kickmix_dir))
        import kickmix as km
    except Exception:
        out["setup_err"] = traceback.format_exc()
        return out

    rel_dir = work_dir / "downloads" / "release_candidate"
    try:
        out["dfthcsos"] = lab_dfthcsos(rel_dir / "dfthcsos", vpaths, km)
    except Exception:
        out["dfthcsos_err"] = traceback.format_exc()
    try:
        out["invsqrt"] = lab_invsqrt(rel_dir / "invsqrt.kmb", km)
    except Exception:
        out["invsqrt_err"] = traceback.format_exc()
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--work-dir", default=".")
    args = p.parse_args()
    work_dir = Path(args.work_dir).resolve()
    res = run_lab(work_dir)
    res_dir = work_dir / "research"
    res_dir.mkdir(parents=True, exist_ok=True)
    text = _redact(json.dumps(res, indent=2, default=str))
    (res_dir / "deep_anatomy.json").write_text(text + "\n", encoding="utf-8")
    print(f"Wrote research/deep_anatomy.json ({len(text):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
