"""Fast deep-anatomy diagnostic for SOTA circuits (invsqrt, dqi, dfthcsos).

Runs on GitHub Actions (Python 3.13 + kickmix + numpy + scipy), downloads only
competition files and top-2 public kernels, and emits structured anatomy
measurements to `research/deep_anatomy.json`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from vqcc.kaggle_client import KaggleClient, _discover_candidates
from vqcc.research_audit import _redact
from vqcc.verifier_runner import VerifierPaths


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def analyze_dfthcsos(dfth_dir: Path, vpaths: VerifierPaths, km: Any) -> dict[str, Any]:
    sys.path.insert(0, str(vpaths.verifiers_dir))
    sys.path.insert(0, str(vpaths.kickmix_dir))
    from dfthcsos.verify import load_inputs, load_tree_edges, evaluate_words
    from dfthcsos.scoreinfra.circuits import recover_words_from_circuits, register_layout
    from dfthcsos.scoreinfra.dfthc_math import (
        build_h1_prime,
        lambda_h2,
        reconstruct_u_vectors,
        reconstruct_x,
        split_u_vectors,
    )

    npz_path = dfth_dir / "submission.npz"
    z = np.load(npz_path, allow_pickle=False)
    npz_info = {k: {"shape": list(z[k].shape), "dtype": str(z[k].dtype)} for k in z.files}

    inputs = load_inputs(npz_path)
    tree_edges = load_tree_edges(None, dfth_dir)
    angle_words = np.array(z["angle_words"], dtype=np.int64)
    brot = max(1, int(angle_words.max()).bit_length())

    # Exact metrics breakdown
    u_all = reconstruct_u_vectors(angle_words / (1 << (brot - 1)), tree_edges)
    row_norms = np.linalg.norm(u_all, axis=1, keepdims=True)
    one_body_vecs, u_b_rho = split_u_vectors(u_all / row_norms, inputs.w)
    X_rho_c = reconstruct_x(u_b_rho, inputs.w)
    X_rho_c = np.tril(X_rho_c) + np.swapaxes(np.tril(X_rho_c, k=-1), -1, -2)
    h1_thc = inputs.ref["oei"] - 0.5 * np.einsum("prrq->pq", inputs.ref["tei"])
    h1_prime = build_h1_prime(
        h1_thc, inputs.S, inputs.beta_1, inputs.ref["electrons"], inputs.W, X_rho_c
    )
    eigvals = np.linalg.eigvalsh(h1_prime)
    lam_h1 = float(np.sum(np.abs(eigvals)))
    lam_h2 = float(lambda_h2(inputs.w, inputs.W))
    w_B = inputs.W + np.sum(inputs.w, axis=1)
    lam_h2_terms = 0.25 * (np.abs(w_B) + np.sum(np.abs(inputs.w), axis=1)) ** 2

    # Compute amplitudes along Givens tree to find dead entries
    num_vecs, num_angles = angle_words.shape
    vec = np.zeros((num_vecs, num_angles + 1), dtype=np.float64)
    vec[:, 0] = 1.0
    amp = np.zeros((num_vecs, num_angles), dtype=np.float64)
    scale = float(1 << (brot - 1))
    for idx, (p, c) in enumerate(tree_edges):
        amp[:, idx] = np.abs(vec[:, p])
        ang = np.pi * angle_words[:, idx] / scale
        pv = vec[:, p].copy()
        cv = vec[:, c].copy()
        co = np.cos(ang)
        si = np.sin(ang)
        vec[:, p] = co * pv - si * cv
        vec[:, c] = si * pv + co * cv

    dead_1e9 = amp < 1e-9
    dead_1e13 = amp < 1e-13

    # Load angle_k circuits and recover words
    angle_files = sorted(
        dfth_dir.glob("angle_k_*.kmb"),
        key=lambda p: int(re.search(r"(\d+)", p.name).group(1)),
    )
    circuits = [km.Circuit.from_file(str(p), format="kmb") for p in angle_files]
    recovered_words, layout, toffoli = recover_words_from_circuits(
        circuits, num_vectors=num_vecs, num_angles=num_angles, shots_per_address=4, seed=0
    )

    # Compare recovered_words vs angle_words on live vs dead entries
    diff_mask = recovered_words != angle_words
    diff_live = int(np.sum(diff_mask & (~dead_1e9)))
    diff_dead = int(np.sum(diff_mask & dead_1e9))

    # Dissect angle_k_9 and angle_k_0
    dissect = {}
    for k_idx in (0, 2, 9):
        if k_idx >= len(circuits):
            continue
        lines = str(circuits[k_idx]).splitlines()
        regs: dict[str, list[int]] = {}
        pend: dict[str, list[int]] = {}
        ops = []
        for ln in lines:
            t = ln.split()
            if not t:
                continue
            if t[0] == "APPEND_TO_REGISTER":
                pend.setdefault(t[2], []).append(int(t[1][1:]))
            elif t[0] == "REGISTER":
                regs[t[2].strip('"')] = pend.pop(t[1])
            else:
                ops.append(ln)
        # Analyze gate phases: before first CCX, CCX targets (<46 vs >=46), HMRs, CX counts by phase
        ccx_targets_lt46 = Counter()
        ccx_targets_ge46 = 0
        hmr_qubits = []
        first_ccx_idx = next((i for i, l in enumerate(ops) if l.startswith("CCX ")), len(ops))
        last_hmr_idx = max((i for i, l in enumerate(ops) if l.startswith("HMR ")), default=-1)
        # Check CX directionality before first CCX, during CCX, after last HMR
        pre_cx = Counter()
        mid_cx = Counter()
        post_cx = Counter()
        ccx_list = []
        for i, l in enumerate(ops):
            p = l.split()
            if p[0] == "CCX":
                q0, q1, q2 = int(p[1][1:]), int(p[2][1:]), int(p[3][1:])
                if len(ccx_list) < 25:
                    ccx_list.append((i, q0, q1, q2))
                if q2 < 46:
                    ccx_targets_lt46[q2] += 1
                else:
                    ccx_targets_ge46 += 1
            elif p[0] == "HMR":
                hmr_qubits.append(int(p[1][1:]))
            elif p[0] == "CX":
                c_q, t_q = int(p[1][1:]), int(p[2][1:])
                bucket = pre_cx if i < first_ccx_idx else (post_cx if i > last_hmr_idx else mid_cx)
                cls = f"{'S' if c_q < 11 else ('W' if c_q < 46 else 'T')}->{'S' if t_q < 11 else ('W' if t_q < 46 else 'T')}"
                bucket[cls] += 1

        # Analyze recovered word GF(2) rank and column weights for this loader
        J = layout.batch_size
        sub_words = recovered_words[:, k_idx * J : (k_idx + 1) * J]
        bits = np.stack([(sub_words >> b) & 1 for b in range(brot)], axis=-1).reshape(num_vecs, -1)
        # GF(2) rank of bits (1219 x 35)
        mat = bits.copy()
        rank = 0
        for col in range(mat.shape[1]):
            piv = np.where(mat[rank:, col] == 1)[0]
            if len(piv) == 0:
                continue
            p_row = rank + piv[0]
            if p_row != rank:
                mat[[rank, p_row]] = mat[[p_row, rank]]
            xor_rows = np.where(mat[:, col] == 1)[0]
            xor_rows = xor_rows[xor_rows != rank]
            mat[xor_rows] ^= mat[rank]
            rank += 1

        dissect[f"angle_k_{k_idx}"] = {
            "num_ops": len(ops),
            "regs": regs,
            "first_ccx_idx": first_ccx_idx,
            "last_hmr_idx": last_hmr_idx,
            "pre_cx": dict(pre_cx),
            "mid_cx": dict(mid_cx),
            "post_cx": dict(post_cx),
            "ccx_targets_lt46": dict(sorted(ccx_targets_lt46.items())),
            "ccx_targets_ge46": ccx_targets_ge46,
            "hmr_count": len(hmr_qubits),
            "sample_first_25_ccx": ccx_list,
            "first_45_ops": ops[:45],
            "last_45_ops": ops[-45:],
            "word_bits_gf2_rank": rank,
            "dead_1e9_entries": int(dead_1e9[:, k_idx * J : (k_idx + 1) * J].sum()),
            "dead_1e13_entries": int(dead_1e13[:, k_idx * J : (k_idx + 1) * J].sum()),
            "diff_vs_npz_in_loader": int(diff_mask[:, k_idx * J : (k_idx + 1) * J].sum()),
        }

    # Check eigenvalues and h1_prime structure
    return {
        "npz_sha256": _sha256_file(npz_path),
        "npz_info": npz_info,
        "w_shape": list(inputs.w.shape),
        "W_shape": list(inputs.W.shape),
        "num_vectors": int(num_vecs),
        "num_angles": int(num_angles),
        "brot": int(brot),
        "batch_size_J": int(layout.batch_size),
        "toffoli_total_mean": float(toffoli),
        "lambda_h1": lam_h1,
        "lambda_h2": lam_h2,
        "Lambda": lam_h1 + lam_h2,
        "eigvals_sum": float(np.sum(eigvals)),
        "eigvals_neg_sum": float(np.sum(eigvals[eigvals < 0])),
        "eigvals_pos_sum": float(np.sum(eigvals[eigvals > 0])),
        "eigvals_min_10": np.round(eigvals[:10], 4).tolist(),
        "eigvals_max_10": np.round(eigvals[-10:], 4).tolist(),
        "W_fro_sq_half": float(0.5 * np.sum(inputs.W ** 2)),
        "beta_1": float(inputs.beta_1),
        "ecore": float(inputs.ref["ecore"]),
        "lam_h2_rc_top10": np.round(np.sort(lam_h2_terms.ravel())[::-1][:10], 4).tolist(),
        "lam_h2_rc_bot10": np.round(np.sort(lam_h2_terms.ravel())[:10], 4).tolist(),
        "lam_h2_rc_sum": float(np.sum(lam_h2_terms)),
        "diff_recovered_vs_npz": {"live_1e9": diff_live, "dead_1e9": diff_dead},
        "total_dead_1e9": int(dead_1e9.sum()),
        "total_dead_1e13": int(dead_1e13.sum()),
        "tree_edges_first_15": tree_edges[:15].tolist(),
        "dissect": dissect,
    }


def analyze_invsqrt(path: Path, km: Any) -> dict[str, Any]:
    c = km.Circuit.from_file(str(path), format="kmb")
    lines = str(c).splitlines()
    regs: dict[str, list[int]] = {}
    pend: dict[str, list[int]] = {}
    ops = []
    for ln in lines:
        t = ln.split()
        if not t:
            continue
        if t[0] == "APPEND_TO_REGISTER":
            pend.setdefault(t[2], []).append(int(t[1][1:]))
        elif t[0] == "REGISTER":
            regs[t[2].strip('"')] = pend.pop(t[1])
        else:
            ops.append(ln)

    op_counts = Counter()
    z_pows = []
    q_first = {}
    q_last = {}
    q_hmr = Counter()
    q_ccx_tgt = Counter()
    push_depth = 0
    max_push_depth = 0
    cond_ops = Counter()
    for idx, ln in enumerate(ops):
        t = ln.split()
        op = t[0]
        op_counts[op] += 1
        if op == "PUSH_CONDITION":
            push_depth += 1
            max_push_depth = max(max_push_depth, push_depth)
        elif op == "POP_CONDITION":
            push_depth = max(0, push_depth - 1)
        if push_depth > 0:
            cond_ops[op] += 1
        if op == "Z_POW":
            z_pows.append({"idx": idx, "depth": push_depth, "line": ln})
        if op == "HMR":
            q_hmr[int(t[1][1:])] += 1
        if op == "CCX":
            q_ccx_tgt[int(t[3][1:])] += 1
        for tok in t[1:]:
            if tok.startswith("q") and tok[1:].isdigit():
                qi = int(tok[1:])
                if qi not in q_first:
                    q_first[qi] = idx
                q_last[qi] = idx

    # Find qubit lifetimes
    lifetimes = []
    for qi in range(c.num_qubits):
        lifetimes.append(
            {
                "q": qi,
                "first": q_first.get(qi, -1),
                "last": q_last.get(qi, -1),
                "hmr": q_hmr.get(qi, 0),
                "ccx_tgt": q_ccx_tgt.get(qi, 0),
            }
        )

    return {
        "sha256": _sha256_file(path),
        "num_qubits": int(c.num_qubits),
        "num_bits": int(c.num_bits),
        "num_ops": len(ops),
        "regs": regs,
        "op_counts": dict(op_counts),
        "max_push_depth": max_push_depth,
        "cond_op_counts": dict(cond_ops),
        "num_z_pow": len(z_pows),
        "z_pows": z_pows,
        "lifetimes": lifetimes,
        "first_60_ops": ops[:60],
        "last_60_ops": ops[-60:],
    }


def analyze_dqi(path: Path, km: Any) -> dict[str, Any]:
    t0 = time.monotonic()
    c = km.Circuit.from_file(str(path), format="kmb")
    num_qubits = int(c.num_qubits)
    num_bits = int(c.num_bits)
    stat = c.operation_statistics()

    with tempfile.TemporaryDirectory() as td:
        kmx_path = Path(td) / "dqi.kmx"
        c.to_file(str(kmx_path), format="kmx")
        del c

        regs: dict[str, list[int]] = {}
        pend: dict[str, list[int]] = {}
        op_counts: Counter[str] = Counter()
        depth_toffolis: Counter[int] = Counter()
        ancilla_dirty_events = 0
        # Track for ancillas (>=840 or non-syndrome) how often they are reset (R/HMR) and live count
        syndrome_qubits: set[int] = set()
        ancilla_qubits: list[int] = []
        live_ancilla: set[int] = set()
        max_live_ancilla = 0
        max_live_at_op = 0
        ancilla_resets: Counter[int] = Counter()
        ancilla_ccx_tgt: Counter[int] = Counter()
        ancilla_touches: Counter[int] = Counter()
        push_depth = 0
        max_depth = 0
        total_ops = 0
        # Bucketed Toffolis in 20 segments of ~6.6M ops
        block_toffolis: list[dict[str, int]] = []
        cur_block = {"ops": 0, "tof": 0, "cond_tof": 0, "hmr": 0, "r": 0, "cx": 0, "max_live_anc": 0}
        first_80_ops: list[str] = []
        sample_cond_blocks: list[str] = []

        with kmx_path.open("r", encoding="utf-8") as f:
            for raw in f:
                ln = raw.strip()
                if not ln:
                    continue
                t = ln.split()
                op = t[0]
                if op == "APPEND_TO_REGISTER":
                    pend.setdefault(t[2], []).append(int(t[1][1:]))
                    continue
                if op == "REGISTER":
                    rname = t[2].strip('"')
                    qlist = pend.pop(t[1])
                    regs[rname] = qlist
                    if rname.startswith("S"):
                        syndrome_qubits.update(qlist)
                    continue

                if not ancilla_qubits and regs:
                    ancilla_qubits = [q for q in range(num_qubits) if q not in syndrome_qubits]
                    anc_set = set(ancilla_qubits)
                elif not ancilla_qubits:
                    anc_set = set(range(840, num_qubits))

                total_ops += 1
                op_counts[op] += 1
                if len(first_80_ops) < 80:
                    first_80_ops.append(ln)

                if op == "PUSH_CONDITION":
                    push_depth += 1
                    max_depth = max(max_depth, push_depth)
                    if len(sample_cond_blocks) < 20:
                        sample_cond_blocks.append(f"@{total_ops} depth={push_depth}: {ln}")
                elif op == "POP_CONDITION":
                    push_depth = max(0, push_depth - 1)

                cur_block["ops"] += 1
                if op in ("CCX", "CCZ", "CSWAP"):
                    depth_toffolis[push_depth] += 1
                    cur_block["tof"] += 1
                    if push_depth > 0:
                        cur_block["cond_tof"] += 1
                elif op == "HMR":
                    cur_block["hmr"] += 1
                elif op == "R":
                    cur_block["r"] += 1
                elif op == "CX":
                    cur_block["cx"] += 1

                # Track ancilla liveness approximately: any gate writing/touching ancilla activates it,
                # R or HMR resets it to |0> (clean).
                # Note: in KMX, conditional ops end with `if b<j>`.
                args = t[1:]
                if len(args) >= 2 and args[-2] == "if":
                    args = args[:-2]
                q_args = [int(a[1:]) for a in args if a.startswith("q") and a[1:].isdigit()]
                for qa in q_args:
                    if qa in anc_set:
                        ancilla_touches[qa] += 1

                if op in ("R", "HMR"):
                    for qa in q_args:
                        if qa in anc_set:
                            ancilla_resets[qa] += 1
                            live_ancilla.discard(qa)
                elif op in ("CCX", "X", "CX", "SWAP", "CSWAP", "H", "NEG"):
                    # target is last qubit for X/CX/CCX/NEG, both for SWAP/CSWAP[1:]
                    if op in ("X", "CX", "CCX", "H", "NEG") and q_args:
                        tgt = q_args[-1]
                        if tgt in anc_set:
                            live_ancilla.add(tgt)
                            if op == "CCX":
                                ancilla_ccx_tgt[tgt] += 1
                    elif op == "SWAP" and len(q_args) == 2:
                        for qa in q_args:
                            if qa in anc_set:
                                live_ancilla.add(qa)
                    elif op == "CSWAP" and len(q_args) == 3:
                        for qa in q_args[1:]:
                            if qa in anc_set:
                                live_ancilla.add(qa)

                if len(live_ancilla) > max_live_ancilla:
                    max_live_ancilla = len(live_ancilla)
                    max_live_at_op = total_ops
                if len(live_ancilla) > cur_block["max_live_anc"]:
                    cur_block["max_live_anc"] = len(live_ancilla)

                if cur_block["ops"] >= 7_000_000:
                    block_toffolis.append(cur_block)
                    cur_block = {"ops": 0, "tof": 0, "cond_tof": 0, "hmr": 0, "r": 0, "cx": 0, "max_live_anc": len(live_ancilla)}

        if cur_block["ops"] > 0:
            block_toffolis.append(cur_block)

    return {
        "sha256": _sha256_file(path),
        "elapsed_s": round(time.monotonic() - t0, 2),
        "num_qubits": num_qubits,
        "num_bits": num_bits,
        "static_toffoli": int(stat.num_toffoli_like),
        "total_ops": total_ops,
        "register_names": sorted(regs.keys()),
        "num_syndrome_qubits": len(syndrome_qubits),
        "num_ancilla_qubits": len(ancilla_qubits) if ancilla_qubits else (num_qubits - 840),
        "ancilla_qubit_ids": ancilla_qubits,
        "max_push_depth": max_depth,
        "toffolis_by_push_depth": {str(k): int(v) for k, v in sorted(depth_toffolis.items())},
        "max_simultaneously_live_ancillas_approx": max_live_ancilla,
        "max_live_at_op": max_live_at_op,
        "ancilla_resets_summary": {
            "num_with_resets": len(ancilla_resets),
            "min_resets": min(ancilla_resets.values()) if ancilla_resets else 0,
            "max_resets": max(ancilla_resets.values()) if ancilla_resets else 0,
        },
        "ancilla_touches_min_max": [
            min(ancilla_touches.values()) if ancilla_touches else 0,
            max(ancilla_touches.values()) if ancilla_touches else 0,
        ],
        "block_profile": block_toffolis,
        "first_80_ops": first_80_ops,
        "sample_cond_blocks": sample_cond_blocks,
    }


def run_lab(work_dir: Path) -> dict[str, Any]:
    client = KaggleClient(work_dir=work_dir)
    client.download_competition_files("downloads")
    kernels = client.fetch_top_kernels("downloads", limit=2)
    candidates = _discover_candidates(work_dir / "downloads", work_dir)
    vpaths = VerifierPaths.discover(work_dir)
    sys.path.insert(0, str(vpaths.kickmix_dir))
    import kickmix as km

    out: dict[str, Any] = {
        "kernels": [{"ref": k.get("ref"), "title": k.get("title")} for k in kernels],
        "num_candidates": {k: len(v) for k, v in candidates.items()},
    }

    if candidates["dfthcsos"]:
        dfth_dir = work_dir / candidates["dfthcsos"][0]["dir"]
        out["dfthcsos"] = analyze_dfthcsos(dfth_dir, vpaths, km)

    if candidates["invsqrt"]:
        inv_path = work_dir / candidates["invsqrt"][0]["path"]
        out["invsqrt"] = analyze_invsqrt(inv_path, km)

    if candidates["dqi"]:
        dqi_path = work_dir / candidates["dqi"][0]["path"]
        out["dqi"] = analyze_dqi(dqi_path, km)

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
