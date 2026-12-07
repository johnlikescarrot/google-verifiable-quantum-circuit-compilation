"""Fast deep-anatomy diagnostic for exact SOTA circuits (19ac00a3, 0af13d33, 738527f3).

Runs on GitHub Actions (Python 3.13 + kickmix + numpy + scipy), downloads only
competition files and top-2 public kernels, and emits structured anatomy
measurements to `research/deep_anatomy.json`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
import time
from collections import Counter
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
    from dfthcsos.verify import load_inputs, load_tree_edges
    from dfthcsos.scoreinfra.circuits import recover_words_from_circuits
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

    angle_files = sorted(
        dfth_dir.glob("angle_k_*.kmb"),
        key=lambda p: int(re.search(r"(\d+)", p.name).group(1)),
    )
    circuits = [km.Circuit.from_file(str(p), format="kmb") for p in angle_files]
    recovered_words, layout, toffoli = recover_words_from_circuits(
        circuits, num_vectors=num_vecs, num_angles=num_angles, shots_per_address=4, seed=0
    )

    diff_mask = recovered_words != angle_words
    diff_live = int(np.sum(diff_mask & (~dead_1e9)))
    diff_dead = int(np.sum(diff_mask & dead_1e9))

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

        ccx_targets_lt46 = Counter()
        ccx_targets_ge46 = 0
        hmr_list = []
        ccx_all = []
        pre_cx = Counter()
        mid_cx = Counter()
        post_cx = Counter()
        first_ccx_idx = next((i for i, l in enumerate(ops) if l.startswith("CCX ")), len(ops))
        last_hmr_idx = max((i for i, l in enumerate(ops) if l.startswith("HMR ")), default=-1)
        first_w_ccx_idx = next(
            (i for i, l in enumerate(ops) if l.startswith("CCX ") and int(l.split()[3][1:]) < 46),
            len(ops),
        )
        for i, l in enumerate(ops):
            p = l.split()
            if p[0] == "CCX":
                q0, q1, q2 = int(p[1][1:]), int(p[2][1:]), int(p[3][1:])
                ccx_all.append([i, q0, q1, q2])
                if q2 < 46:
                    ccx_targets_lt46[q2] += 1
                else:
                    ccx_targets_ge46 += 1
            elif p[0] == "HMR":
                hmr_list.append([i, int(p[1][1:]), p[2]])
            elif p[0] == "CX":
                c_q, t_q = int(p[1][1:]), int(p[2][1:])
                bucket = pre_cx if i < first_ccx_idx else (post_cx if i > last_hmr_idx else mid_cx)
                cls = (
                    f"{'S' if c_q < 11 else ('W' if c_q < 46 else 'T')}"
                    f"->{'S' if t_q < 11 else ('W' if t_q < 46 else 'T')}"
                )
                bucket[cls] += 1

        # Also inspect the CX gates around first_w_ccx_idx and between temp CCXs for angle_k_9
        J = layout.batch_size
        sub_words = recovered_words[:, k_idx * J : (k_idx + 1) * J]
        bits = np.stack([(sub_words >> b) & 1 for b in range(brot)], axis=-1).reshape(num_vecs, -1)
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

        # Sample ops around first CCX onto W, and around first 10 temp CCXs
        dissect[f"angle_k_{k_idx}"] = {
            "num_ops": len(ops),
            "regs": regs,
            "first_ccx_idx": first_ccx_idx,
            "first_w_ccx_idx": first_w_ccx_idx,
            "last_hmr_idx": last_hmr_idx,
            "pre_cx": dict(pre_cx),
            "mid_cx": dict(mid_cx),
            "post_cx": dict(post_cx),
            "ccx_targets_lt46": dict(sorted(ccx_targets_lt46.items())),
            "ccx_targets_ge46": ccx_targets_ge46,
            "hmr_count": len(hmr_list),
            "ccx_all": ccx_all if k_idx == 9 else ccx_all[:40],
            "hmr_all": hmr_list if k_idx == 9 else hmr_list[:40],
            "ops_first_80": ops[:80],
            "ops_around_first_w_ccx": ops[max(0, first_w_ccx_idx - 25) : first_w_ccx_idx + 25],
            "ops_last_80": ops[-80:],
            "word_bits_gf2_rank": rank,
            "dead_1e9_entries": int(dead_1e9[:, k_idx * J : (k_idx + 1) * J].sum()),
            "dead_1e13_entries": int(dead_1e13[:, k_idx * J : (k_idx + 1) * J].sum()),
            "diff_vs_npz_in_loader": int(diff_mask[:, k_idx * J : (k_idx + 1) * J].sum()),
        }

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
        "eigvals_min_15": np.round(eigvals[:15], 5).tolist(),
        "eigvals_max_15": np.round(eigvals[-15:], 5).tolist(),
        "W_fro_sq_half": float(0.5 * np.sum(inputs.W ** 2)),
        "W_abs_sum": float(np.sum(np.abs(inputs.W))),
        "w_abs_sum": float(np.sum(np.abs(inputs.w))),
        "beta_1": float(inputs.beta_1),
        "ecore": float(inputs.ref["ecore"]),
        "lam_h2_rc_top10": np.round(np.sort(lam_h2_terms.ravel())[::-1][:10], 4).tolist(),
        "lam_h2_rc_bot10": np.round(np.sort(lam_h2_terms.ravel())[:10], 4).tolist(),
        "diff_recovered_vs_npz": {"live_1e9": diff_live, "dead_1e9": diff_dead},
        "total_dead_1e9": int(dead_1e9.sum()),
        "total_dead_1e13": int(dead_1e13.sum()),
        "tree_edges_all": tree_edges.tolist(),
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
    info_tags = []
    q_first = {}
    q_last = {}
    q_hmr = Counter()
    q_ccx_tgt = Counter()
    q_cswap = Counter()
    push_depth = 0
    max_push_depth = 0
    cond_ops = Counter()
    for idx, ln in enumerate(ops):
        t = ln.split()
        op = t[0]
        op_counts[op] += 1
        if op == "INFO_TAG":
            info_tags.append([idx, ln])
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
        if op == "CSWAP":
            q_cswap[int(t[1][1:])] += 1
        for tok in t[1:]:
            if tok.startswith("q") and tok[1:].isdigit():
                qi = int(tok[1:])
                if qi not in q_first:
                    q_first[qi] = idx
                q_last[qi] = idx

    lifetimes = [
        {
            "q": qi,
            "first": q_first.get(qi, -1),
            "last": q_last.get(qi, -1),
            "hmr": q_hmr.get(qi, 0),
            "ccx_tgt": q_ccx_tgt.get(qi, 0),
            "cswap_ctrl": q_cswap.get(qi, 0),
        }
        for qi in range(c.num_qubits)
    ]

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
        "info_tags": info_tags[:100],
        "num_info_tags": len(info_tags),
        "lifetimes": lifetimes,
        "first_100_ops": ops[:100],
        "last_100_ops": ops[-100:],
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
        syndrome_qubits: set[int] = set()
        anc_set: set[int] = set()
        live_ancilla: set[int] = set()
        max_live_ancilla = 0
        max_live_at_op = 0
        ancilla_resets: Counter[int] = Counter()
        ancilla_ccx_tgt: Counter[int] = Counter()
        push_depth = 0
        max_depth = 0
        total_ops = 0
        block_toffolis: list[dict[str, Any]] = []
        cur_block: dict[str, Any] = {
            "ops": 0, "tof": 0, "cond_tof": 0, "hmr": 0, "r": 0, "cx": 0, "max_live_anc": 0
        }
        first_100_ops: list[str] = []
        info_tags: list[str] = []
        sample_cond_blocks: list[str] = []

        # Fast line scan: skip BIT_* quickly, only parse qubit args on non-CX or target ops
        with kmx_path.open("r", encoding="utf-8", buffering=8 << 20) as f:
            for raw in f:
                ln = raw.rstrip("\n")
                if not ln:
                    continue
                c0 = ln[0]
                if c0 == "B":  # BIT_INVERT, BIT_STORE0, BIT_STORE1
                    sp = ln.find(" ")
                    op = ln[:sp] if sp > 0 else ln
                    op_counts[op] += 1
                    total_ops += 1
                    cur_block["ops"] += 1
                    continue
                if c0 == "A" and ln.startswith("APPEND_TO_REGISTER "):
                    t = ln.split()
                    pend.setdefault(t[2], []).append(int(t[1][1:]))
                    continue
                if c0 == "R" and ln.startswith("REGISTER "):
                    t = ln.split()
                    rname = t[2].strip('"')
                    qlist = pend.pop(t[1])
                    regs[rname] = qlist
                    if rname.startswith("S"):
                        syndrome_qubits.update(qlist)
                    continue

                if not anc_set:
                    anc_set = set(range(num_qubits)) - syndrome_qubits

                total_ops += 1
                cur_block["ops"] += 1
                sp = ln.find(" ")
                op = ln[:sp] if sp > 0 else ln
                op_counts[op] += 1

                if len(first_100_ops) < 100:
                    first_100_ops.append(ln)

                if op == "INFO_TAG":
                    if len(info_tags) < 120:
                        info_tags.append(f"@{total_ops}: {ln}")
                    continue

                if op == "PUSH_CONDITION":
                    push_depth += 1
                    if push_depth > max_depth:
                        max_depth = push_depth
                    if len(sample_cond_blocks) < 25:
                        sample_cond_blocks.append(f"@{total_ops} d={push_depth}: {ln}")
                    continue
                if op == "POP_CONDITION":
                    if push_depth > 0:
                        push_depth -= 1
                    continue

                if op == "CX":
                    cur_block["cx"] += 1
                    # target is second token
                    p1 = ln.find(" ", 3)
                    p2 = ln.find(" ", p1 + 1)
                    tgt_s = ln[p1 + 1 :] if p2 < 0 else ln[p1 + 1 : p2]
                    if tgt_s.startswith("q"):
                        tgt = int(tgt_s[1:])
                        if tgt in anc_set:
                            live_ancilla.add(tgt)
                elif op in ("CCX", "CCZ", "CSWAP"):
                    depth_toffolis[push_depth] += 1
                    cur_block["tof"] += 1
                    if push_depth > 0:
                        cur_block["cond_tof"] += 1
                    t = ln.split()
                    if op == "CCX":
                        tgt = int(t[3][1:])
                        if tgt in anc_set:
                            live_ancilla.add(tgt)
                            ancilla_ccx_tgt[tgt] += 1
                    elif op == "CSWAP":
                        for tok in (t[2], t[3]):
                            qa = int(tok[1:])
                            if qa in anc_set:
                                live_ancilla.add(qa)
                elif op == "HMR":
                    cur_block["hmr"] += 1
                    p1 = ln.find(" ", 4)
                    qa = int(ln[5:p1])
                    if qa in anc_set:
                        ancilla_resets[qa] += 1
                        live_ancilla.discard(qa)
                elif op == "R":
                    cur_block["r"] += 1
                    p1 = ln.find(" ", 2)
                    qa = int(ln[3:] if p1 < 0 else ln[3:p1])
                    if qa in anc_set:
                        ancilla_resets[qa] += 1
                        live_ancilla.discard(qa)
                elif op in ("X", "H", "NEG"):
                    p1 = ln.find(" ", sp + 1)
                    tok = ln[sp + 1 :] if p1 < 0 else ln[sp + 1 : p1]
                    if tok.startswith("q"):
                        qa = int(tok[1:])
                        if qa in anc_set:
                            live_ancilla.add(qa)
                elif op == "SWAP":
                    t = ln.split()
                    for tok in (t[1], t[2]):
                        qa = int(tok[1:])
                        if qa in anc_set:
                            live_ancilla.add(qa)

                nlive = len(live_ancilla)
                if nlive > max_live_ancilla:
                    max_live_ancilla = nlive
                    max_live_at_op = total_ops
                if nlive > cur_block["max_live_anc"]:
                    cur_block["max_live_anc"] = nlive

                if cur_block["ops"] >= 10_000_000:
                    block_toffolis.append(cur_block)
                    cur_block = {
                        "ops": 0, "tof": 0, "cond_tof": 0, "hmr": 0, "r": 0, "cx": 0,
                        "max_live_anc": nlive,
                    }

        if cur_block["ops"] > 0:
            block_toffolis.append(cur_block)

    return {
        "sha256": _sha256_file(path),
        "elapsed_s": round(time.monotonic() - t0, 2),
        "num_qubits": num_qubits,
        "num_bits": num_bits,
        "static_toffoli": int(stat.num_toffoli_like),
        "total_ops": total_ops,
        "op_counts": dict(op_counts),
        "register_names": sorted(regs.keys()),
        "num_syndrome_qubits": len(syndrome_qubits),
        "ancilla_qubit_ids": sorted(anc_set),
        "max_push_depth": max_depth,
        "toffolis_by_push_depth": {str(k): int(v) for k, v in sorted(depth_toffolis.items())},
        "max_simultaneously_live_ancillas": max_live_ancilla,
        "max_live_at_op": max_live_at_op,
        "ancilla_resets_per_qubit": {str(q): int(ancilla_resets.get(q, 0)) for q in sorted(anc_set)},
        "ancilla_ccx_tgt_per_qubit": {str(q): int(ancilla_ccx_tgt.get(q, 0)) for q in sorted(anc_set)},
        "block_profile": block_toffolis,
        "info_tags": info_tags,
        "first_100_ops": first_100_ops,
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

    inv_cand = next((c for c in candidates["invsqrt"] if c["sha256"].startswith("19ac00a3")), None)
    dqi_cand = next((c for c in candidates["dqi"] if c["sha256"].startswith("0af13d33")), None)
    dfth_cand = next((c for c in candidates["dfthcsos"] if c["npz_sha256"].startswith("738527f3")), None)

    out: dict[str, Any] = {
        "kernels": [{"ref": k.get("ref"), "title": k.get("title")} for k in kernels],
        "matched": {
            "invsqrt": inv_cand,
            "dqi": dqi_cand,
            "dfthcsos": dfth_cand,
        },
        "all_discovered_prefixes": {
            "invsqrt": [c["sha256"][:12] for c in candidates["invsqrt"]],
            "dqi": [c["sha256"][:12] for c in candidates["dqi"]],
            "dfthcsos": [c["npz_sha256"][:12] for c in candidates["dfthcsos"]],
        },
    }

    if dfth_cand:
        out["dfthcsos"] = analyze_dfthcsos(work_dir / dfth_cand["dir"], vpaths, km)
    if inv_cand:
        out["invsqrt"] = analyze_invsqrt(work_dir / inv_cand["path"], km)
    if dqi_cand:
        out["dqi"] = analyze_dqi(work_dir / dqi_cand["path"], km)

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
