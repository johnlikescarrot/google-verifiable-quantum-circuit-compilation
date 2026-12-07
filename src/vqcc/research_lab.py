"""Fast Experiment Lab #5:
1) Reverse-engineer angle_k_9's 117 out_ccx terms (distinct u_t/v_t, CX fanouts, exact algebra)
2) Check J=5..11 table ranks & avail_temp on 738527f3's angle_words + outer_sp/inner_sp breakdown
3) Inspect invsqrt 19ac00a3 ops 9000..10580 to see how y_norm fits in Q=36
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path
from typing import Any

import numpy as np

from vqcc.research_audit import _redact
from vqcc.verifier_runner import VerifierPaths


def gf2_rank(M: np.ndarray) -> int:
    if M.size == 0:
        return 0
    m = M.copy()
    r = 0
    for col in range(m.shape[1]):
        piv = np.where(m[r:, col] == 1)[0]
        if len(piv) == 0:
            continue
        pr = r + int(piv[0])
        if pr != r:
            m[[r, pr]] = m[[pr, r]]
        xr = np.where(m[:, col] == 1)[0]
        xr = xr[xr != r]
        m[xr] ^= m[r]
        r += 1
    return r


def lab_dfthcsos(dfth_dir: Path, vpaths: VerifierPaths, km: Any) -> dict[str, Any]:
    sys.path.insert(0, str(vpaths.verifiers_dir))
    sys.path.insert(0, str(vpaths.kickmix_dir))
    from dfthcsos.verify import load_inputs, load_tree_edges, compute_costs_and_verify_circuits
    from dfthcsos.costs_prepare import compute_outer_costs, compute_inner_costs

    npz_path = dfth_dir / "submission.npz"
    z = np.load(npz_path, allow_pickle=False)
    angle_words = np.array(z["angle_words"], dtype=np.int64)
    A, num_angles = angle_words.shape
    brot = max(1, int(angle_words.max()).bit_length())
    tree_edges = load_tree_edges(None, dfth_dir)

    # Dead entries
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

    # Exact trace of angle_k_9 output CCX terms
    c9 = km.Circuit.from_file(str(dfth_dir / "angle_k_9.kmb"), format="kmb")
    ops = [ln for ln in str(c9).splitlines() if ln and not ln.startswith(("APPEND_TO_REGISTER", "REGISTER"))]

    state = np.zeros((A, 128), dtype=np.uint8)
    addr = np.arange(A, dtype=np.int64)
    for qi in range(11):
        state[:, qi] = ((addr >> qi) & 1).astype(np.uint8)

    basis_vecs = [np.ones(A, dtype=np.uint8)] + [state[:, qi].copy() for qi in range(11)]
    out_terms = []  # (u_bytes, v_bytes, tgt, idx)
    in_output_stage = False
    for idx, ln in enumerate(ops):
        p = ln.split()
        op = p[0]
        if op == "CCX":
            c0, c1, tgt = int(p[1][1:]), int(p[2][1:]), int(p[3][1:])
            if tgt >= 46 and not in_output_stage:
                state[:, tgt] ^= (state[:, c0] & state[:, c1])
                basis_vecs.append(state[:, tgt].copy())
            elif tgt < 46:
                in_output_stage = True
                u = state[:, c0].copy()
                v = state[:, c1].copy()
                out_terms.append((u, v, tgt, idx))
                state[:, tgt] ^= (u & v)
            else:
                # uncomputation
                state[:, tgt] ^= (state[:, c0] & state[:, c1])
        elif op == "X":
            state[:, int(p[1][1:])] ^= 1
        elif op == "CX":
            state[:, int(p[2][1:])] ^= state[:, int(p[1][1:])]
        elif op == "HMR":
            state[:, int(p[1][1:])] = 0

    Phi = np.stack(basis_vecs, axis=1)  # (1219, 94)
    U_mat = np.stack([t[0] for t in out_terms], axis=1)
    V_mat = np.stack([t[1] for t in out_terms], axis=1)
    # Check if all U and V lie in span(Phi)
    from vqcc.optimizers.dfthcsos_opt import _gf2_solve_packed
    _, _, res_U = _gf2_solve_packed(Phi, U_mat)
    _, _, res_V = _gf2_solve_packed(Phi, V_mat)

    # Canonicalize unordered pairs {u, v} (and check distinct u's, v's)
    u_set = {t[0].tobytes() for t in out_terms}
    v_set = {t[1].tobytes() for t in out_terms}
    uv_union = u_set | v_set
    # Count how many times each vector appears in U union V
    from collections import Counter
    freq = Counter()
    for t in out_terms:
        freq[t[0].tobytes()] += 1
        freq[t[1].tobytes()] += 1
    top_freqs = freq.most_common(15)

    # Check if U_mat or V_mat columns are sparse in Phi coordinates!
    C_U, _, _ = _gf2_solve_packed(Phi, U_mat)
    C_V, _, _ = _gf2_solve_packed(Phi, V_mat)
    u_phi_weights = C_U.sum(axis=0).tolist()
    v_phi_weights = C_V.sum(axis=0).tolist()

    # Check J = 5, 8, 9, 10, 11 on these exact angle_words
    j_study = {}
    for J in (5, 8, 9, 10, 11):
        M = J * brot
        avail_temp = 128 - 11 - M
        W_max = avail_temp - 4
        n_circ = (num_angles + J - 1) // J
        # Analyze first full batch k=2 (e.g. offset 2*J) and k=0
        off = 2 * J
        sub = angle_words[:, off : off + J]
        d_sub = dead[:, off : off + J]
        Y = np.stack([(sub >> b) & 1 for b in range(brot)], axis=-1).reshape(A, J * brot)
        j_study[f"J={J}"] = {
            "n_circuits": n_circ,
            "M": M,
            "avail_temp": avail_temp,
            "W_max": W_max,
            "rank_Y_orig": gf2_rank(Y),
            "dead_entries_sample": int(d_sub.sum()),
        }

    # Also check outer_sp + inner_sp breakdown from submission.npz
    inputs = load_inputs(vpaths.verifiers_dir / "dfthcsos" / "FeMoCo76o113e.fcidump")
    w = np.array(z["w"], dtype=np.int64)
    # Inspect keys of submission.npz
    npz_keys = {k: list(np.asarray(z[k]).shape) for k in z.files}
    r_outer, r_inner, r_c = int(w[0]), int(w[1]), int(w[2])
    c_outer = compute_outer_costs(inputs.N, r_outer)
    c_inner = compute_inner_costs(inputs.N, r_inner, r_c)

    return {
        "npz_keys": npz_keys,
        "w": w.tolist(),
        "outer_costs": c_outer,
        "inner_costs": c_inner,
        "angle_k_9_terms": {
            "n_terms": len(out_terms),
            "U_outside_Phi": int(np.any(res_U, axis=0).sum()),
            "V_outside_Phi": int(np.any(res_V, axis=0).sum()),
            "distinct_U": len(u_set),
            "distinct_V": len(v_set),
            "distinct_UV_union": len(uv_union),
            "top_vec_freqs": [c for _, c in top_freqs],
            "u_phi_weights_first20": u_phi_weights[:20],
            "v_phi_weights_first20": v_phi_weights[:20],
            "u_phi_weight_min_med_max": [int(min(u_phi_weights)), float(np.median(u_phi_weights)), int(max(u_phi_weights))],
            "v_phi_weight_min_med_max": [int(min(v_phi_weights)), float(np.median(v_phi_weights)), int(max(v_phi_weights))],
            "targets_seq": [t[2] for t in out_terms],
        },
        "j_study": j_study,
    }


def lab_invsqrt(inv_path: Path, km: Any) -> dict[str, Any]:
    c = km.Circuit.from_file(str(inv_path), format="kmb")
    ops = [ln for ln in str(c).splitlines() if ln and not ln.startswith(("APPEND_TO_REGISTER", "REGISTER"))]
    return {
        "ops_9000_9400": ops[9000:9400],
        "ops_9400_9800": ops[9400:9800],
        "ops_9800_10200": ops[9800:10200],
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
