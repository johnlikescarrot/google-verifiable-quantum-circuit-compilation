"""Fast Experiment Lab #6:
1) Inspect angle_k_9's exact C_R2 (117 x 35) coefficient matrix & rank_R2 across all 15 circuits k=0..14
2) Test bilinear GF(2) synthesis ideas on angle_k_9 + J=10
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


def inspect_dfthcsos(dfth_dir: Path, vpaths: VerifierPaths, km: Any) -> dict[str, Any]:
    sys.path.insert(0, str(vpaths.verifiers_dir))
    sys.path.insert(0, str(vpaths.kickmix_dir))
    from dfthcsos.verify import load_tree_edges
    from vqcc.optimizers.dfthcsos_opt import _gf2_solve_packed

    npz_path = dfth_dir / "submission.npz"
    z = np.load(npz_path, allow_pickle=False)
    angle_words = np.array(z["angle_words"], dtype=np.int64)
    A, num_angles = angle_words.shape
    brot = max(1, int(angle_words.max()).bit_length())
    tree_edges = load_tree_edges(None, dfth_dir)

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

    all_k_algebra = []
    k9_detail = {}
    for k in range(15):
        ck = km.Circuit.from_file(str(dfth_dir / f"angle_k_{k}.kmb"), format="kmb")
        ops = [ln for ln in str(ck).splitlines() if ln and not ln.startswith(("APPEND_TO_REGISTER", "REGISTER"))]
        state = np.zeros((A, 128), dtype=np.uint8)
        addr = np.arange(A, dtype=np.int64)
        for qi in range(11):
            state[:, qi] = ((addr >> qi) & 1).astype(np.uint8)
        basis_vecs = [np.ones(A, dtype=np.uint8)] + [state[:, qi].copy() for qi in range(11)]
        out_terms = []
        in_out = False
        for idx, ln in enumerate(ops):
            p = ln.split()
            op = p[0]
            if op == "CCX":
                c0, c1, tgt = int(p[1][1:]), int(p[2][1:]), int(p[3][1:])
                if tgt >= 46 and not in_out:
                    state[:, tgt] ^= (state[:, c0] & state[:, c1])
                    basis_vecs.append(state[:, tgt].copy())
                elif tgt < 46:
                    in_out = True
                    u = state[:, c0].copy()
                    v = state[:, c1].copy()
                    out_terms.append((u & v, tgt, idx))
                    state[:, tgt] ^= (u & v)
                else:
                    state[:, tgt] ^= (state[:, c0] & state[:, c1])
            elif op == "X":
                state[:, int(p[1][1:])] ^= 1
            elif op == "CX":
                state[:, int(p[2][1:])] ^= state[:, int(p[1][1:])]
            elif op == "HMR":
                state[:, int(p[1][1:])] = 0

        Phi = np.stack(basis_vecs, axis=1)
        Y_rec = state[:, 11:46].copy()
        _, _, R2 = _gf2_solve_packed(Phi, Y_rec)
        rk_phi = gf2_rank(Phi)
        rk_r2 = gf2_rank(R2)

        # Also check Y_orig vs Y_rec difference ONLY on dead entries!
        sub_orig = angle_words[:, 5*k : 5*(k+1)]
        Y_orig = np.stack([(sub_orig >> b) & 1 for b in range(brot)], axis=-1).reshape(A, 35)
        diff = Y_orig ^ Y_rec
        dead_mask = np.repeat(dead[:, 5*k : 5*(k+1)], brot, axis=1)
        mismatch_on_live = int((diff & (~dead_mask)).sum())
        mismatch_on_dead = int((diff & dead_mask).sum())

        info = {
            "k": k,
            "n_basis": len(basis_vecs) - 12,
            "rank_Phi": rk_phi,
            "n_out_ccx": len(out_terms),
            "rank_R2_rec": rk_r2,
            "mismatch_live": mismatch_on_live,
            "mismatch_dead": mismatch_on_dead,
        }
        all_k_algebra.append(info)

        if k == 9:
            P = np.stack([t[0] for t in out_terms], axis=1)
            Phi_P = np.concatenate([Phi, P], axis=1)
            C_sol, _, res_sol = _gf2_solve_packed(Phi_P, Y_rec)
            C_P = C_sol[Phi.shape[1]:, :]  # (117, 35)
            # Check structure of C_P
            col_weights = C_P.sum(axis=0).tolist()
            row_weights = C_P.sum(axis=1).tolist()
            k9_detail = {
                "res_sol_nnz": int(res_sol.sum()),
                "C_P_shape": list(C_P.shape),
                "C_P_rank": gf2_rank(C_P),
                "col_weights_35": col_weights,
                "row_weights_first40": row_weights[:40],
                "row_weight_min_med_max": [int(min(row_weights)), float(np.median(row_weights)), int(max(row_weights))],
                "C_P_first20_rows_first15_cols": C_P[:20, :15].tolist(),
            }

    return {"all_k_algebra": all_k_algebra, "k9_detail": k9_detail}


def run_lab(work_dir: Path) -> dict[str, Any]:
    out: dict[str, Any] = {}
    try:
        vpaths = VerifierPaths.discover(work_dir)
        sys.path.insert(0, str(vpaths.kickmix_dir))
        import kickmix as km
        out["dfthcsos"] = inspect_dfthcsos(work_dir / "downloads" / "release_candidate" / "dfthcsos", vpaths, km)
    except Exception:
        out["err"] = traceback.format_exc()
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
