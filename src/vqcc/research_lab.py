"""Fast Experiment Lab #3:
A) dfthcsos angle_k_9 algebraic rank & J=5..10 + dead-entry don't-care prototype
B) dqi 0af13d33 exact phase/ancilla dissection (C++ -O3)
C) invsqrt piecewise-quadratic fixed-point precision & Toffoli/qubit estimator
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import numpy as np

from vqcc.kaggle_client import KaggleClient, _discover_candidates, _safe_unpack_zip
from vqcc.research_audit import _redact
from vqcc.verifier_runner import VerifierPaths


def exp_a_dfthcsos(dfth_dir: Path, vpaths: VerifierPaths, km: Any) -> dict[str, Any]:
    sys.path.insert(0, str(vpaths.verifiers_dir))
    sys.path.insert(0, str(vpaths.kickmix_dir))
    from dfthcsos.verify import load_tree_edges

    npz_path = dfth_dir / "submission.npz"
    z = np.load(npz_path, allow_pickle=False)
    angle_words = np.array(z["angle_words"], dtype=np.int64)
    A, num_angles = angle_words.shape
    brot = max(1, int(angle_words.max()).bit_length())
    tree_edges = load_tree_edges(None, dfth_dir)

    # Compute dead entries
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

    # Dissect angle_k_9: collect Phi (1219 x 94) AND exact (u_t, v_t, c_t) for all 117 out_ccx!
    c9 = km.Circuit.from_file(str(dfth_dir / "angle_k_9.kmb"), format="kmb")
    ops = [ln for ln in str(c9).splitlines() if ln and not ln.startswith(("APPEND_TO_REGISTER", "REGISTER"))]

    state = np.zeros((A, 128), dtype=np.uint8)
    addr = np.arange(A, dtype=np.int64)
    for qi in range(11):
        state[:, qi] = ((addr >> qi) & 1).astype(np.uint8)

    basis_vecs = [np.ones(A, dtype=np.uint8)] + [state[:, qi].copy() for qi in range(11)]
    out_terms = []
    # Also track pre_cx, post_cx, and for each out_ccx track which word qubits changed if we only ran that CCX block
    for idx, ln in enumerate(ops):
        p = ln.split()
        op = p[0]
        if len(p) >= 3 and p[-2] == "if":
            continue
        if op == "X":
            state[:, int(p[1][1:])] ^= 1
        elif op == "CX":
            state[:, int(p[2][1:])] ^= state[:, int(p[1][1:])]
        elif op == "CCX":
            c0, c1, tgt = int(p[1][1:]), int(p[2][1:]), int(p[3][1:])
            if tgt >= 46:
                state[:, tgt] ^= (state[:, c0] & state[:, c1])
                basis_vecs.append(state[:, tgt].copy())
            else:
                prod = state[:, c0] & state[:, c1]
                out_terms.append((prod, tgt, idx))
                state[:, tgt] ^= prod
        elif op == "HMR":
            state[:, int(p[1][1:])] = 0

    Phi = np.stack(basis_vecs, axis=1)  # (1219, 94)
    Y_rec = state[:, 11:46].copy()  # (1219, 35)

    def gf2_rank(M: np.ndarray) -> int:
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

    rank_Phi = gf2_rank(Phi)
    rank_Phi_Y = gf2_rank(np.concatenate([Phi, Y_rec], axis=1))
    prods = np.stack([t[0] for t in out_terms], axis=1) if out_terms else np.zeros((A, 0), dtype=np.uint8)
    rank_prods = gf2_rank(prods)
    rank_Phi_prods = gf2_rank(np.concatenate([Phi, prods], axis=1))

    # How many columns of Y_rec are in span(Phi)? Check linear residual after projecting onto Phi
    from vqcc.optimizers.dfthcsos_opt import _gf2_solve_packed
    L_phi, _, R_2 = _gf2_solve_packed(Phi, Y_rec)
    col_nnz_R2 = R_2.sum(axis=0).tolist()
    row_nnz_R2 = int(np.any(R_2, axis=1).sum())
    # Also check GF(2) rank of Y_rec alone, and rank of R_2
    rank_Y = gf2_rank(Y_rec)
    rank_R2 = gf2_rank(R_2)

    # Check if we take Y_orig (without dead-entry modification) vs Y_rec (with dead-entry modification)
    sub_orig = angle_words[:, 45:50]
    Y_orig = np.stack([(sub_orig >> b) & 1 for b in range(brot)], axis=-1).reshape(A, 35)
    _, _, R_2_orig = _gf2_solve_packed(Phi, Y_orig)
    rank_Phi_Yorig = gf2_rank(np.concatenate([Phi, Y_orig], axis=1))

    # ALSO test what happens if we check all 35 columns of R_2:
    # Look at the 117 prods: how many prods fall inside span(Phi)?
    in_phi_count = 0
    # Quick check:
    _, _, res_p = _gf2_solve_packed(Phi, prods)
    in_phi_count = int(np.sum(~np.any(res_p, axis=0)))

    return {
        "Phi_shape": list(Phi.shape),
        "rank_Phi": rank_Phi,
        "rank_Y_rec": rank_Y,
        "rank_Phi_Y_rec": rank_Phi_Y,
        "rank_Phi_Y_orig": rank_Phi_Yorig,
        "num_out_ccx": len(out_terms),
        "rank_prods": rank_prods,
        "rank_Phi_prods": rank_Phi_prods,
        "prods_in_span_Phi": in_phi_count,
        "rank_R2_rec": rank_R2,
        "row_nnz_R2_rec": row_nnz_R2,
        "col_nnz_R2_rec": col_nnz_R2,
        "row_nnz_R2_orig": int(np.any(R_2_orig, axis=1).sum()),
        "dead_entries_in_k9": int(dead[:, 45:50].sum()),
    }


CPP_DQI_PHASES = r"""
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <unordered_map>

int main(int argc, char** argv) {
    if (argc < 2) return 1;
    FILE* f = std::fopen(argv[1], "r");
    if (!f) return 2;
    static char buf[1 << 20];
    std::setvbuf(f, buf, _IOFBF, sizeof(buf));

    char line[4096];
    std::vector<int> is_syndrome(900, 0);
    std::unordered_map<std::string, std::vector<int>> pend;
    bool regs_done = false;
    long long op_idx = 0;
    int push_depth = 0;

    // Fine-grained 2M-real-op windows AFTER op 82,250,000 (the quantum region ~49.8M ops!)
    struct Win {
        long long start_op = 0, end_op = 0;
        long long ops = 0, ccx = 0, ccz = 0, cond_tof = 0, hmr = 0, r = 0, cx = 0, cz = 0, swp = 0;
        long long push = 0;
        std::vector<int> anc_rst;
        std::vector<int> anc_tgt;
    };
    std::vector<Win> wins;
    Win cur;
    cur.anc_rst.assign(900, 0);
    cur.anc_tgt.assign(900, 0);

    // Also track samples at specific milestones: 82.256M, 89M, 95M, 102M, 112M, 122M
    struct Sample { long long at; std::vector<std::string> lines; };
    std::vector<Sample> samples = {
        {82256000, {}}, {86000000, {}}, {89000000, {}}, {95000000, {}},
        {102000000, {}}, {112000000, {}}, {122000000, {}}, {131900000, {}}
    };

    while (std::fgets(line, sizeof(line), f)) {
        size_t len = std::strlen(line);
        while (len > 0 && (line[len-1] == '\n' || line[len-1] == '\r')) line[--len] = 0;
        if (len == 0) continue;

        if (!regs_done) {
            if (std::strncmp(line, "APPEND_TO_REGISTER ", 19) == 0) {
                int q = std::atoi(line + 20);
                const char* sp = std::strchr(line + 20, ' ');
                if (sp) pend[sp + 1].push_back(q);
                continue;
            }
            if (std::strncmp(line, "REGISTER ", 9) == 0) {
                const char* sp = std::strchr(line + 9, ' ');
                if (sp) {
                    std::string rid(line + 9, sp - (line + 9));
                    std::string rname(sp + 1);
                    if (rname.size() >= 3 && rname[0] == '"' && rname[1] == 'S') {
                        for (int q : pend[rid]) if (q >= 0 && q < 900) is_syndrome[q] = 1;
                    }
                    pend.erase(rid);
                }
                continue;
            }
            regs_done = true;
        }
        op_idx++;
        if (op_idx < 82255000LL) continue;
        if (cur.start_op == 0) cur.start_op = op_idx;

        if (line[0] == 'B') continue;

        for (auto& s : samples) {
            if (op_idx >= s.at && s.lines.size() < 25) s.lines.push_back(line);
        }

        cur.ops++;
        if (std::strncmp(line, "PUSH_CONDITION", 14) == 0) { cur.push++; push_depth++; }
        else if (std::strncmp(line, "POP_CONDITION", 13) == 0) { if (push_depth > 0) push_depth--; }
        else if (std::strncmp(line, "CCX ", 4) == 0) {
            cur.ccx++; if (push_depth > 0) cur.cond_tof++;
            const char* p = line + 4;
            int q0 = std::atoi(p + 1); p = std::strchr(p, ' '); if (p) { while(*p==' ')p++; p = std::strchr(p, ' '); }
            if (p) { while(*p==' ')p++; if (p[0]=='q') { int qt = std::atoi(p+1); if (qt>=0 && qt<900) cur.anc_tgt[qt]++; } }
            (void)q0;
        }
        else if (std::strncmp(line, "CCZ ", 4) == 0) { cur.ccz++; if (push_depth > 0) cur.cond_tof++; }
        else if (std::strncmp(line, "CX ", 3) == 0) {
            cur.cx++;
            const char* p = std::strchr(line + 3, ' ');
            if (p) { while(*p==' ')p++; if (p[0]=='q') { int qt = std::atoi(p+1); if (qt>=0 && qt<900) cur.anc_tgt[qt]++; } }
        }
        else if (std::strncmp(line, "CZ ", 3) == 0) cur.cz++;
        else if (std::strncmp(line, "SWAP ", 5) == 0) cur.swp++;
        else if (std::strncmp(line, "HMR ", 4) == 0) {
            cur.hmr++;
            int q = std::atoi(line + 5);
            if (q >= 0 && q < 900) cur.anc_rst[q]++;
        }
        else if (std::strncmp(line, "R ", 2) == 0) {
            cur.r++;
            int q = std::atoi(line + 3);
            if (q >= 0 && q < 900) cur.anc_rst[q]++;
        }

        if (cur.ops >= 2500000LL) {
            cur.end_op = op_idx;
            wins.push_back(std::move(cur));
            cur = Win{};
            cur.anc_rst.assign(900, 0);
            cur.anc_tgt.assign(900, 0);
        }
    }
    if (cur.ops > 0) { cur.end_op = op_idx; wins.push_back(std::move(cur)); }
    std::fclose(f);

    std::vector<int> ancs;
    for (int q = 0; q < 900; ++q) if (!is_syndrome[q]) ancs.push_back(q);

    std::printf("{\n  \"windows\": [\n");
    for (size_t i = 0; i < wins.size(); ++i) {
        auto& w = wins[i];
        int n_rst = 0, n_tgt = 0;
        for (int q : ancs) {
            if (w.anc_rst[q] > 0) n_rst++;
            if (w.anc_tgt[q] > 0) n_tgt++;
        }
        std::printf("    {\"s\": %lld, \"e\": %lld, \"ops\": %lld, \"ccx\": %lld, \"ccz\": %lld, \"cond_tof\": %lld, \"hmr\": %lld, \"r\": %lld, \"cx\": %lld, \"cz\": %lld, \"swp\": %lld, \"push\": %lld, \"anc_tgt\": %d, \"anc_rst\": %d}%s\n",
                    w.start_op, w.end_op, w.ops, w.ccx, w.ccz, w.cond_tof, w.hmr, w.r, w.cx, w.cz, w.swp, w.push, n_tgt, n_rst, (i+1<wins.size()?",":""));
    }
    std::printf("  ],\n  \"samples\": [\n");
    for (size_t i = 0; i < samples.size(); ++i) {
        std::printf("    {\"at\": %lld, \"lines\": [", samples[i].at);
        for (size_t j = 0; j < samples[i].lines.size(); ++j) {
            std::printf("\"%s\"%s", samples[i].lines[j].c_str(), (j+1<samples[i].lines.size()?", ":""));
        }
        std::printf("]}%s\n", (i+1<samples.size()?",":""));
    }
    std::printf("  ]\n}\n");
    return 0;
}
"""


def exp_b_dqi(path: Path, km: Any, work_dir: Path) -> dict[str, Any]:
    t0 = time.monotonic()
    c = km.Circuit.from_file(str(path), format="kmb")
    kmx_path = work_dir / "_tmp_dqi.kmx"
    try:
        c.to_file(str(kmx_path), format="kmx")
        del c
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            cpp_p = td_p / "p.cpp"
            bin_p = td_p / "p"
            cpp_p.write_text(CPP_DQI_PHASES, encoding="utf-8")
            subprocess.run(["g++", "-O3", str(cpp_p), "-o", str(bin_p)], check=True)
            proc = subprocess.run([str(bin_p), str(kmx_path)], capture_output=True, text=True, check=True)
            res = json.loads(proc.stdout)
    finally:
        kmx_path.unlink(missing_ok=True)
    res["elapsed_s"] = round(time.monotonic() - t0, 2)
    return res


def exp_c_invsqrt_model() -> dict[str, Any]:
    """Check piecewise-quadratic Chebyshev error across ALL 3,133,452 inputs x!"""
    max_x = 3_133_452
    xs = np.arange(1, max_x + 1, dtype=np.uint64)
    _, exp = np.frexp(xs.astype(np.float64))
    msb = exp - 1
    s = ((22 - 1 - msb) >> 1).astype(np.uint64)
    x_norm = xs << (np.uint64(2) * s)
    m = x_norm.astype(np.float64) / float(1 << 20)  # in [1, 4)

    results = {}
    for k_bits in (7, 8, 9):
        # Uniform grid on [1, 4) with step h = 2^(2 - k_bits) -> idx = x_norm >> (22 - k_bits)
        shift = 22 - k_bits
        idx = (x_norm >> np.uint64(shift)).astype(np.int32)
        dx_int = (x_norm & np.uint64((1 << shift) - 1)).astype(np.float64)
        dx = dx_int / float(1 << 20)
        h = float(1 << shift) / float(1 << 20)
        n_ent = 1 << k_bits
        # Fit degree-2 Chebyshev on [ix*h, (ix+1)*h] for ix >= n_ent//4
        nodes = 0.5 * h * (1.0 - np.cos((2 * np.arange(3) + 1) * np.pi / 6.0))
        c0 = np.zeros(n_ent)
        c1 = np.zeros(n_ent)
        c2 = np.zeros(n_ent)
        for ix in range(n_ent // 4, n_ent):
            pts = ix * h + nodes
            poly = np.polyfit(nodes, pts ** (-0.5), 2)[::-1]
            c0[ix], c1[ix], c2[ix] = poly[0], poly[1], poly[2]

        # Float error
        y_float = c0[idx] + dx * (c1[idx] + dx * c2[idx])
        err_float = np.abs(y_float - m ** (-0.5)) * np.sqrt(m)

        # Quantized fixed-point error: test bit widths
        q_tests = {}
        for w0, w1, w2, dx2_bits in [(27, 20, 13, 8), (28, 21, 14, 9), (26, 19, 12, 7)]:
            c0_q = np.round(c0 * (1 << w0)) / (1 << w0)
            c1_q = np.round(c1 * (1 << w1)) / (1 << w1)
            c2_q = np.round(c2 * (1 << w2)) / (1 << w2)
            # Quantize dx for c2*dx^2 to top dx2_bits
            dx_hi = np.floor(dx * (1 << (k_bits - 2 + dx2_bits))) / (1 << (k_bits - 2 + dx2_bits))
            term2 = c2_q[idx] * (dx_hi ** 2)
            y_q = c0_q[idx] + dx * c1_q[idx] + term2
            err_q = np.abs(y_q - m ** (-0.5)) * np.sqrt(m)
            max_ratio = float(np.max(err_q) / (2.0 ** -24))
            q_tests[f"{w0}_{w1}_{w2}_dx{dx2_bits}"] = {
                "max_tol_ratio": round(max_ratio, 5),
                "passes": bool(max_ratio < 0.95),
            }

        results[f"k_{k_bits}_n{3*n_ent//4}"] = {
            "float_max_tol_ratio": round(float(np.max(err_float) / (2.0 ** -24)), 6),
            "dx_bits": shift,
            "q_tests": q_tests,
        }
    return results


def run_lab(work_dir: Path) -> dict[str, Any]:
    import traceback

    out: dict[str, Any] = {}
    try:
        client = KaggleClient(work_dir=work_dir)
        kickmix_so = work_dir / "downloads/competition/kickmix/kickmix.so"
        femoco = work_dir / "downloads/competition/verifiers/dfthcsos/FeMoCo76o113e.fcidump"
        if not kickmix_so.is_file() or not femoco.is_file():
            client.download_competition_files("downloads")
        for sub_zip in sorted((work_dir / "downloads/top10").glob("*/output/submission.zip")):
            tdir = sub_zip.parent / "_unpacked" / sub_zip.stem
            if not tdir.exists():
                _safe_unpack_zip(sub_zip, tdir, budget=client.budget, sha256_blobs=client._sha256_blobs)
        candidates = _discover_candidates(work_dir / "downloads", work_dir)
        dqi_cand = next((c for c in candidates["dqi"] if c["sha256"].startswith("0af13d33")), None)
        dfth_cand = next((c for c in candidates["dfthcsos"] if c["npz_sha256"].startswith("738527f3")), None)
        if not dqi_cand or not dfth_cand:
            client.fetch_top_kernels("downloads", limit=2)
            candidates = _discover_candidates(work_dir / "downloads", work_dir)
        vpaths = VerifierPaths.discover(work_dir)
        sys.path.insert(0, str(vpaths.kickmix_dir))
        import kickmix as km
    except Exception:
        out["setup_err"] = traceback.format_exc()
        return out

    dqi_cand = next((c for c in candidates["dqi"] if c["sha256"].startswith("0af13d33")), None)
    dfth_cand = next((c for c in candidates["dfthcsos"] if c["npz_sha256"].startswith("738527f3")), None)

    if dfth_cand:
        try:
            out["dfthcsos_angle9_algebra"] = exp_a_dfthcsos(work_dir / dfth_cand["dir"], vpaths, km)
        except Exception:
            out["dfthcsos_angle9_algebra_err"] = traceback.format_exc()
    try:
        out["invsqrt_piecewise_quad"] = exp_c_invsqrt_model()
    except Exception:
        out["invsqrt_piecewise_quad_err"] = traceback.format_exc()
    if dqi_cand:
        try:
            out["dqi_phases"] = exp_b_dqi(work_dir / dqi_cand["path"], km, work_dir)
        except Exception:
            out["dqi_phases_err"] = traceback.format_exc()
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
