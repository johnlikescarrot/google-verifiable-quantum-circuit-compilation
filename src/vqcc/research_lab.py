"""Fast Experiment Lab #9:
1) Benchmark dead-entry don't-care + Bilinear-ANF prototypes on angle_k_9 (J=5) and J=8..11
2) Measure invsqrt 19ac00a3 ops 950..1500 + piecewise-quadratic fixed-point grid search (passing tol!)
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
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


def solve_with_dont_cares(Phi: np.ndarray, Y: np.ndarray, live_mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each column j of Y, solve Phi @ x_j = Y[:, j] ONLY on rows where live_mask[:, j] == 1.
    Returns (L, R_masked) where R_masked[i, j] = 0 if live_mask[i, j] == 0 else (Phi@L ^ Y)[i, j].
    """
    from vqcc.optimizers.dfthcsos_opt import _gf2_solve_packed
    A, D = Phi.shape
    M = Y.shape[1]
    L = np.zeros((D, M), dtype=np.uint8)
    R = np.zeros((A, M), dtype=np.uint8)
    for j in range(M):
        idx = np.nonzero(live_mask[:, j])[0]
        if len(idx) == 0:
            continue
        x_j, _, _ = _gf2_solve_packed(Phi[idx], Y[idx, j : j + 1])
        L[:, j] = x_j[:, 0]
        R[idx, j] = ((Phi[idx] @ x_j[:, 0]) & 1) ^ Y[idx, j]
    return L, R


def prototype_sparse_bilinear_col(Phi: np.ndarray, y: np.ndarray, live: np.ndarray, rng: np.random.Generator) -> int:
    """Upper bound on CCXs for 1 column y using 2-sided linear solve:
    Pick a subset S_1 of <= D//2 ones of r, and S_0 of <= D//2 zeros of r -> solve a, b linearly!
    """
    from vqcc.optimizers.dfthcsos_opt import _gf2_solve_packed
    A, D = Phi.shape
    r = y.copy()
    r[~live] = 0
    # Subtract linear projection on live rows
    idx_live = np.nonzero(live)[0]
    x0, _, _ = _gf2_solve_packed(Phi[idx_live], r[idx_live : idx_live + 1].T if False else r[idx_live, None])
    r[idx_live] ^= ((Phi[idx_live] @ x0[:, 0]) & 1)

    steps = 0
    while np.any(r[idx_live]) and steps < 30:
        ones = np.nonzero(r & live)[0]
        zeros = np.nonzero((~r.astype(bool)) & live)[0]
        # Can eliminate up to D-4 ones if we find v=Phi@b = 1 on S_1 and 0 on S_0?
        # Simpler: pick S_1 of size up to D - 2 (if <= D - 2 ones left, maybe 1 step? No, zeros matter!)
        # With 2-sided: pick <= D//2 ones (say k1) and <= (D - k1) zeros for a, and <= (D - k1) zeros for b!
        k1 = min(len(ones), max(1, D // 3))
        s1 = rng.choice(ones, size=k1, replace=False) if len(ones) > k1 else ones
        # Pick s0_a of size min(len(zeros), D - k1 - 2) and s0_b of size min(len(zeros) - len(s0_a), D - k1 - 2)
        rem_z = zeros
        ka = min(len(rem_z), max(0, D - k1 - 2))
        s0_a = rng.choice(rem_z, size=ka, replace=False) if ka > 0 else np.empty(0, dtype=np.int64)
        rem_z2 = np.setdiff1d(rem_z, s0_a, assume_unique=True)
        kb = min(len(rem_z2), max(0, D - k1 - 2))
        s0_b = rng.choice(rem_z2, size=kb, replace=False) if kb > 0 else np.empty(0, dtype=np.int64)

        rows_a = np.concatenate([s1, s0_a])
        rhs_a = np.concatenate([np.ones(len(s1), dtype=np.uint8), np.zeros(len(s0_a), dtype=np.uint8)])
        rows_b = np.concatenate([s1, s0_b])
        rhs_b = np.concatenate([np.ones(len(s1), dtype=np.uint8), np.zeros(len(s0_b), dtype=np.uint8)])

        a_sol, _, res_a = _gf2_solve_packed(Phi[rows_a], rhs_a[:, None])
        b_sol, _, res_b = _gf2_solve_packed(Phi[rows_b], rhs_b[:, None])
        if np.any(res_a) or np.any(res_b):
            # Fall back to standard D-row mask v_b
            b_vec = rng.integers(0, 2, size=D, dtype=np.uint8)
            v = (Phi @ b_vec) & 1
            sub = idx_live[v[idx_live] == 1]
            # Solve Phi[sub] @ a = r[sub] on first D-2 rows
            sub = sub[: min(len(sub), max(1, D - 2))]
            a_sol, _, _ = _gf2_solve_packed(Phi[sub], r[sub, None])
            p = ((Phi @ a_sol[:, 0]) & 1) & v
        else:
            p = ((Phi @ a_sol[:, 0]) & 1) & ((Phi @ b_sol[:, 0]) & 1)

        r[idx_live] ^= p[idx_live]
        # Re-project onto Phi[idx_live]
        x_p, _, _ = _gf2_solve_packed(Phi[idx_live], r[idx_live, None])
        r[idx_live] ^= ((Phi[idx_live] @ x_p[:, 0]) & 1)
        steps += 1
    return steps


def lab_dfthcsos(dfth_dir: Path, vpaths: VerifierPaths) -> dict[str, Any]:
    sys.path.insert(0, str(vpaths.verifiers_dir))
    sys.path.insert(0, str(vpaths.kickmix_dir))
    from dfthcsos.verify import load_tree_edges
    from vqcc.optimizers.dfthcsos_opt import _gf2_solve_packed, _gf2_rank_insert, _pack_vector

    z = np.load(dfth_dir / "submission.npz", allow_pickle=False)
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

    # Build basis Phi with W=78 (for J=5) and W=43 (for J=10)
    def build_phi(W_target: int) -> np.ndarray:
        addr = np.arange(A, dtype=np.int64)
        X = np.stack([((addr >> i) & 1).astype(np.uint8) for i in range(11)], axis=1)
        cols = [np.ones(A, dtype=np.uint8)] + [X[:, i] for i in range(11)]
        pivots: dict[int, np.ndarray] = {}
        for c in cols:
            _gf2_rank_insert(pivots, _pack_vector(c))
        rng = np.random.default_rng(0)
        for i in range(1, 12):
            for j in range(i + 1, 12):
                if len(cols) - 12 >= min(W_target, max(W_target // 2, W_target - 24)):
                    break
                v = cols[i] & cols[j]
                if _gf2_rank_insert(pivots, _pack_vector(v)):
                    cols.append(v)
        att = 0
        while len(cols) - 12 < W_target and att < 400:
            att += 1
            Phi_cur = np.stack(cols, axis=1)
            a_v = rng.integers(0, 2, size=len(cols), dtype=np.uint8)
            b_v = rng.integers(0, 2, size=len(cols), dtype=np.uint8)
            if not np.any(a_v) or not np.any(b_v):
                continue
            cand = ((Phi_cur @ a_v) & 1) & ((Phi_cur @ b_v) & 1)
            if _gf2_rank_insert(pivots, _pack_vector(cand)):
                cols.append(cand)
        return np.stack(cols, axis=1)

    Phi_78 = build_phi(78)  # (1219, 90)
    Phi_43 = build_phi(43)  # (1219, 55)

    # Check J=5 k=9 delta & J=10 k=2 delta with dead-entry don't cares
    dk5 = angle_words[:, 45:50] ^ angle_words[:, 40:45]
    Y5 = np.stack([(dk5 >> b) & 1 for b in range(brot)], axis=-1).reshape(A, 35)
    live5 = np.repeat(~(dead[:, 45:50] | dead[:, 40:45]), brot, axis=1)
    _, _, R5_strict = _gf2_solve_packed(Phi_78, Y5)
    _, R5_dc = solve_with_dont_cares(Phi_78, Y5, live5)

    # Test prototype_sparse_bilinear_col on first 3 non-zero cols of R5_strict
    rng = np.random.default_rng(42)
    col_steps_strict = [prototype_sparse_bilinear_col(Phi_78, Y5[:, j], np.ones(A, dtype=bool), rng) for j in range(1, 5)]

    dk10 = angle_words[:, 20:30] ^ angle_words[:, 10:20]
    Y10 = np.stack([(dk10 >> b) & 1 for b in range(brot)], axis=-1).reshape(A, 70)
    live10 = np.repeat(~(dead[:, 20:30] | dead[:, 10:20]), brot, axis=1)
    _, _, R10_strict = _gf2_solve_packed(Phi_43, Y10)
    _, R10_dc = solve_with_dont_cares(Phi_43, Y10, live10)

    return {
        "Phi78_rank": gf2_rank(Phi_78),
        "Phi43_rank": gf2_rank(Phi_43),
        "J5_k9_rk_strict": gf2_rank(R5_strict),
        "J5_k9_rk_dc": gf2_rank(R5_dc),
        "J5_2sided_steps_cols_1_4": col_steps_strict,
        "J10_k2_rk_strict": gf2_rank(R10_strict),
        "J10_k2_rk_dc": gf2_rank(R10_dc),
    }


def lab_invsqrt_details(inv_path: Path, km: Any) -> dict[str, Any]:
    c = km.Circuit.from_file(str(inv_path), format="kmb")
    ops = [ln for ln in str(c).splitlines() if ln and not ln.startswith(("APPEND_TO_REGISTER", "REGISTER"))]

    # Inspect ops[950:1200] to see what happens right after barrel shift
    # Also check piecewise quadratic fixed-point pass on k=8, 9 with exact integer scaling
    max_x = 3_133_452
    xs = np.arange(1, max_x + 1, dtype=np.uint64)
    _, exp = np.frexp(xs.astype(np.float64))
    msb = exp - 1
    s = ((22 - 1 - msb) >> 1).astype(np.uint64)
    x_norm = xs << (np.uint64(2) * s)
    m = x_norm.astype(np.float64) / float(1 << 20)

    quad_pass = {}
    for k_bits in (8, 9, 10):
        shift = 22 - k_bits
        idx = (x_norm >> np.uint64(shift)).astype(np.int32)
        dx = (x_norm & np.uint64((1 << shift) - 1)).astype(np.float64) / float(1 << 20)
        h = float(1 << shift) / float(1 << 20)
        n_ent = 1 << k_bits
        nodes = 0.5 * h * (1.0 - np.cos((2 * np.arange(3) + 1) * np.pi / 6.0))
        c0 = np.zeros(n_ent)
        c1 = np.zeros(n_ent)
        c2 = np.zeros(n_ent)
        for ix in range(n_ent // 4, n_ent):
            pts = ix * h + nodes
            poly = np.polyfit(nodes, pts ** (-0.5), 2)[::-1]
            c0[ix], c1[ix], c2[ix] = poly[0], poly[1], poly[2]
        for w0, w1, w2, dx_keep in [(27, 27, 27, shift), (28, 28, 28, 10), (28, 26, 24, 9), (27, 26, 25, 8)]:
            c0_q = np.round(c0 * (1 << w0)) / (1 << w0)
            c1_q = np.round(c1 * (1 << w1)) / (1 << w1)
            c2_q = np.round(c2 * (1 << w2)) / (1 << w2)
            drop = max(0, shift - dx_keep)
            dx2 = ((x_norm & np.uint64((1 << shift) - 1)) >> np.uint64(drop)).astype(np.float64) * float(1 << drop) / float(1 << 20)
            y_q = c0_q[idx] + dx * c1_q[idx] + (dx2 ** 2) * c2_q[idx]
            err_q = np.abs(y_q - m ** (-0.5)) * np.sqrt(m)
            quad_pass[f"k{k_bits}_w{w0}_{w1}_{w2}_dxk{dx_keep}"] = round(float(np.max(err_q) / (2.0 ** -24)), 5)

    return {
        "ops_950_1150": ops[950:1150],
        "quad_pass": quad_pass,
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
        out["dfthcsos"] = lab_dfthcsos(rel_dir / "dfthcsos", vpaths)
    except Exception:
        out["dfthcsos_err"] = traceback.format_exc()
    try:
        out["invsqrt"] = lab_invsqrt_details(rel_dir / "invsqrt.kmb", km)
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
