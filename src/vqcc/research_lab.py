"""Fast Experiment Lab #8:
1) Measure rank([Phi, R2, p_1..p_k]) - rank([Phi, p_1..p_k]) along k=0..117 in angle_k_9
2) Check if bit-0 of delta_k in 738527f3 was perturbed on dead entries or naturally in span(Phi)
3) Check brot=6 error_1, error_2 on 738527f3's factorization (U, W, H2_I, Hsym_lower)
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


def run_exp(dfth_dir: Path, vpaths: VerifierPaths, km: Any) -> dict[str, Any]:
    sys.path.insert(0, str(vpaths.verifiers_dir))
    sys.path.insert(0, str(vpaths.kickmix_dir))
    from dfthcsos.verify import load_tree_edges, load_inputs
    from dfthcsos.scoreinfra.circuits import recover_words_from_circuits
    from vqcc.optimizers.dfthcsos_opt import _gf2_solve_packed

    npz_path = dfth_dir / "submission.npz"
    z = np.load(npz_path, allow_pickle=False)
    angle_words = np.array(z["angle_words"], dtype=np.int64)
    A, num_angles = angle_words.shape
    brot = max(1, int(angle_words.max()).bit_length())
    tree_edges = load_tree_edges(None, dfth_dir)

    # Dissect angle_k_9
    c9 = km.Circuit.from_file(str(dfth_dir / "angle_k_9.kmb"), format="kmb")
    ops = [ln for ln in str(c9).splitlines() if ln and not ln.startswith(("APPEND_TO_REGISTER", "REGISTER"))]

    state = np.zeros((A, 128), dtype=np.uint8)
    addr = np.arange(A, dtype=np.int64)
    for qi in range(11):
        state[:, qi] = ((addr >> qi) & 1).astype(np.uint8)
    basis_vecs = [np.ones(A, dtype=np.uint8)] + [state[:, qi].copy() for qi in range(11)]
    prods = []
    in_out = False
    for ln in ops:
        p = ln.split()
        op = p[0]
        if op == "CCX":
            c0, c1, tgt = int(p[1][1:]), int(p[2][1:]), int(p[3][1:])
            if tgt >= 46 and not in_out:
                state[:, tgt] ^= (state[:, c0] & state[:, c1])
                basis_vecs.append(state[:, tgt].copy())
            elif tgt < 46:
                in_out = True
                prod = state[:, c0] & state[:, c1]
                prods.append(prod.copy())
                state[:, tgt] ^= prod
            else:
                state[:, tgt] ^= (state[:, c0] & state[:, c1])
        elif op == "X":
            state[:, int(p[1][1:])] ^= 1
        elif op == "CX":
            state[:, int(p[2][1:])] ^= state[:, int(p[1][1:])]
        elif op == "HMR":
            state[:, int(p[1][1:])] = 0

    Phi = np.stack(basis_vecs, axis=1)
    P = np.stack(prods, axis=1)
    Y_rec = state[:, 11:46].copy()

    # Check rank trajectory of Y_rec mod (Phi, P[:, :k])
    traj = []
    for k in [0, 5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100, 105, 110, 112, 114, 115, 116, 117]:
        cur = np.concatenate([Phi, P[:, :k]], axis=1)
        rk_cur = gf2_rank(cur)
        rk_with_Y = gf2_rank(np.concatenate([cur, Y_rec], axis=1))
        traj.append({"k": k, "rk_Phi_Pk": rk_cur, "rem_dim_Y": rk_with_Y - rk_cur})

    # Also check Y_rec vs delta_orig (angle_words[:, 45:50] ^ angle_words[:, 40:45]) bit-by-bit
    dk_orig = angle_words[:, 45:50] ^ angle_words[:, 40:45]
    Y_orig = np.stack([(dk_orig >> b) & 1 for b in range(brot)], axis=-1).reshape(A, 35)
    col_diff = (Y_rec ^ Y_orig).sum(axis=0).tolist()
    _, _, R2_orig = _gf2_solve_packed(Phi, Y_orig)
    rk_R2_orig = gf2_rank(R2_orig)

    # Check brot=6 quantization error on 738527f3's factorization
    from dfthcsos.verify import evaluate_words
    inputs = load_inputs(npz_path)
    brot6_res = {}
    # angle_words are unsigned [0, 2^7); signed = where(aw >= 64, aw - 128, aw)
    aw_signed = np.where(angle_words >= (1 << (brot - 1)), angle_words - (1 << brot), angle_words)
    for br in (6, 7):
        div = 1 << (brot - br)
        aw_q = np.rint(aw_signed / float(div)).astype(np.int64) & ((1 << br) - 1)
        m = evaluate_words(inputs, aw_q, tree_edges, br)
        brot6_res[f"brot={br}"] = {k: (float(v) if isinstance(v, (float, np.floating)) else v) for k, v in m.items()}

    return {
        "traj": traj,
        "col_diff_Y_rec_vs_Y_orig": col_diff,
        "rk_R2_orig": rk_R2_orig,
        "brot6_check": brot6_res,
    }


def run_lab(work_dir: Path) -> dict[str, Any]:
    out: dict[str, Any] = {}
    try:
        vpaths = VerifierPaths.discover(work_dir)
        sys.path.insert(0, str(vpaths.kickmix_dir))
        import kickmix as km
        out["res"] = run_exp(work_dir / "downloads" / "release_candidate" / "dfthcsos", vpaths, km)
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
