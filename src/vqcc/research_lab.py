"""Fast deep-dive #2 into 19ac00a3 (invsqrt), 0af13d33 (dqi via C++ -O3), and angle_k_9 (dfthcsos)."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import numpy as np

from vqcc.kaggle_client import KaggleClient, _discover_candidates
from vqcc.research_audit import _redact
from vqcc.verifier_runner import VerifierPaths


def dissect_invsqrt_19ac00a3(path: Path, km: Any) -> dict[str, Any]:
    c = km.Circuit.from_file(str(path), format="kmb")
    ops = [ln for ln in str(c).splitlines() if ln and not ln.startswith(("APPEND_TO_REGISTER", "REGISTER"))]

    # Group into chunks by Z_POW and HMR milestones
    hmr_idxs = [i for i, l in enumerate(ops) if l.startswith("HMR ")]
    zpow_idxs = [i for i, l in enumerate(ops) if l.startswith("Z_POW ")]
    # Count CCX/CSWAP/CCZ in 1000-op buckets
    buckets = []
    for s in range(0, len(ops), 2000):
        chunk = ops[s : s + 2000]
        tof = sum(1 for l in chunk if l.startswith(("CCX ", "CCZ ", "CSWAP ")))
        hmr = sum(1 for l in chunk if l.startswith("HMR "))
        zp = sum(1 for l in chunk if l.startswith("Z_POW "))
        pc = sum(1 for l in chunk if l.startswith("PUSH_CONDITION "))
        buckets.append({"start": s, "end": s + len(chunk), "tof": tof, "hmr": hmr, "z_pow": zp, "push": pc})

    return {
        "num_ops": len(ops),
        "buckets_2k": buckets,
        "ops_200_to_450": ops[200:450],
        "ops_10100_to_10750": ops[10100:10750],
        "ops_11400_to_11750": ops[11400:11750],
        "ops_24450_to_24700": ops[24450:24700],
        "ops_26750_to_27000": ops[26750:27000],
        "zpow_first_idx": zpow_idxs[0] if zpow_idxs else -1,
        "zpow_last_idx": zpow_idxs[-1] if zpow_idxs else -1,
        "hmr_count": len(hmr_idxs),
    }


def dissect_angle_k_9(dfth_dir: Path, vpaths: VerifierPaths, km: Any) -> dict[str, Any]:
    sys.path.insert(0, str(vpaths.verifiers_dir))
    sys.path.insert(0, str(vpaths.kickmix_dir))
    from dfthcsos.verify import load_inputs, load_tree_edges

    npz_path = dfth_dir / "submission.npz"
    z = np.load(npz_path, allow_pickle=False)
    angle_words = np.array(z["angle_words"], dtype=np.int64)
    A, _ = angle_words.shape

    c = km.Circuit.from_file(str(dfth_dir / "angle_k_9.kmb"), format="kmb")
    ops = [ln for ln in str(c).splitlines() if ln and not ln.startswith(("APPEND_TO_REGISTER", "REGISTER"))]

    # Simulate angle_k_9 deterministically on all 1219 inputs (HMR resets basis qubit to 0;
    # wait: before HMR, the basis qubit is computed! Let's simulate forward up to each CCX/HMR
    # using outcome b=0 so we see exact boolean functions of every basis qubit q46..q127!)
    state = np.zeros((A, 128), dtype=np.uint8)
    addr = np.arange(A, dtype=np.int64)
    for qi in range(11):
        state[:, qi] = ((addr >> qi) & 1).astype(np.uint8)

    basis_info = []
    out_ccx_info = []
    for idx, ln in enumerate(ops):
        p = ln.split()
        op = p[0]
        if len(p) >= 3 and p[-2] == "if":
            # skip conditional CZ if b0=0
            continue
        if op == "X":
            q = int(p[1][1:])
            state[:, q] ^= 1
        elif op == "CX":
            c_q, t_q = int(p[1][1:]), int(p[2][1:])
            state[:, t_q] ^= state[:, c_q]
        elif op == "CCX":
            c0, c1, tgt = int(p[1][1:]), int(p[2][1:]), int(p[3][1:])
            if tgt >= 46:
                # Basis AND gate! Check algebraic degree / support of c0 and c1
                v0 = state[:, c0]
                v1 = state[:, c1]
                prod = v0 & v1
                basis_info.append({
                    "idx": idx,
                    "c0": c0,
                    "c1": c1,
                    "tgt": tgt,
                    "v0_weight": int(v0.sum()),
                    "v1_weight": int(v1.sum()),
                    "prod_weight": int(prod.sum()),
                })
                state[:, tgt] ^= prod
            else:
                v0 = state[:, c0]
                v1 = state[:, c1]
                prod = v0 & v1
                out_ccx_info.append({
                    "idx": idx,
                    "c0": c0,
                    "c1": c1,
                    "tgt": tgt,
                    "v0_weight": int(v0.sum()),
                    "v1_weight": int(v1.sum()),
                    "prod_weight": int(prod.sum()),
                })
                state[:, tgt] ^= prod
        elif op == "HMR":
            q = int(p[1][1:])
            state[:, q] = 0

    # Also check words[45:50] binary column weights & GF(2) structure
    sub = angle_words[:, 45:50]
    bits = np.stack([(sub >> b) & 1 for b in range(7)], axis=-1).reshape(A, 35)
    col_weights = bits.sum(axis=0).tolist()

    # Run our existing synthesize_anf_table on sub for comparison
    from vqcc.optimizers.dfthcsos_opt import synthesize_anf_table
    plan_ours = synthesize_anf_table(sub, 7, seed=0)

    return {
        "num_ops": len(ops),
        "num_basis_ccx": len(basis_info),
        "num_out_ccx": len(out_ccx_info),
        "basis_info_first_30": basis_info[:30],
        "basis_info_last_15": basis_info[-15:],
        "out_ccx_first_30": out_ccx_info[:30],
        "out_ccx_last_15": out_ccx_info[-15:],
        "col_weights_35": col_weights,
        "ours_plan_summary": {
            "W_init": plan_ours["W_init"],
            "n_init_and": plan_ours["n_init_and"],
            "n_ccx": plan_ours["n_ccx"],
            "total_toffoli_per_pass": plan_ours["total_toffoli_per_pass"],
        },
    }


CPP_DQI_SCANNER = r"""
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <unordered_map>
#include <algorithm>

int main(int argc, char** argv) {
    if (argc < 2) return 1;
    FILE* f = std::fopen(argv[1], "r");
    if (!f) return 2;
    static char buf[1 << 20];
    std::setvbuf(f, buf, _IOFBF, sizeof(buf));

    char line[4096];
    long long line_no = 0;
    long long dead_push_pop = 0;
    long long bit_ops = 0;
    long long total_tof = 0;

    // Detect phase transitions around Toffoli density
    // Print every 2M real (non-BIT) ops
    struct Bucket {
        long long start_op = 0;
        long long end_op = 0;
        long long real_ops = 0;
        long long bit_ops = 0;
        long long ccx = 0, ccz = 0, cswap = 0, cond_tof = 0;
        long long cx = 0, cz = 0, swap_g = 0, hmr = 0, r_g = 0;
        long long push_c = 0, pop_c = 0;
        int max_depth = 0;
        int anc_written_unique = 0;
        int anc_reset_unique = 0;
    };

    std::vector<int> is_syndrome(900, 0);
    std::unordered_map<std::string, std::vector<int>> pend;
    bool regs_done = false;
    int push_depth = 0;

    // Also track for each qubit 0..899: first_op, last_op, ccx_tgt, cx_tgt, hmr, r
    std::vector<long long> q_first(900, -1), q_last(900, -1);
    std::vector<long long> q_ccx_tgt(900, 0), q_cx_tgt(900, 0), q_hmr(900, 0), q_r(900, 0);
    // Track per-5M-op window which ancillas are touched!
    std::vector<int> cur_anc_touch(900, 0), cur_anc_reset(900, 0);
    std::vector<Bucket> buckets;
    Bucket cur;

    std::vector<std::string> sample_block1_ops, sample_block2_ops, sample_block4_ops;
    long long first_tof_op = -1;
    long long first_cond_tof_op = -1;
    long long last_cond_tof_op = -1;

    auto flush_bucket = [&]() {
        cur.end_op = line_no;
        cur.anc_written_unique = 0;
        cur.anc_reset_unique = 0;
        for (int q = 0; q < 900; ++q) {
            if (!is_syndrome[q]) {
                if (cur_anc_touch[q]) cur.anc_written_unique++;
                if (cur_anc_reset[q]) cur.anc_reset_unique++;
            }
            cur_anc_touch[q] = 0;
            cur_anc_reset[q] = 0;
        }
        buckets.push_back(cur);
        cur = Bucket{};
        cur.start_op = line_no;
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

        line_no++;
        if (line[0] == 'B') {
            bit_ops++;
            cur.bit_ops++;
            if (cur.bit_ops + cur.real_ops >= 10000000LL) flush_bucket();
            continue;
        }

        cur.real_ops++;
        if (std::strncmp(line, "PUSH_CONDITION", 14) == 0) {
            cur.push_c++;
            push_depth++;
            if (push_depth > cur.max_depth) cur.max_depth = push_depth;
        } else if (std::strncmp(line, "POP_CONDITION", 13) == 0) {
            cur.pop_c++;
            if (push_depth > 0) push_depth--;
        } else {
            bool is_tof = false;
            if (std::strncmp(line, "CCX ", 4) == 0) { cur.ccx++; is_tof = true; }
            else if (std::strncmp(line, "CCZ ", 4) == 0) { cur.ccz++; is_tof = true; }
            else if (std::strncmp(line, "CSWAP ", 6) == 0) { cur.cswap++; is_tof = true; }
            else if (std::strncmp(line, "CX ", 3) == 0) { cur.cx++; }
            else if (std::strncmp(line, "CZ ", 3) == 0) { cur.cz++; }
            else if (std::strncmp(line, "SWAP ", 5) == 0) { cur.swap_g++; }
            else if (std::strncmp(line, "HMR ", 4) == 0) { cur.hmr++; }
            else if (std::strncmp(line, "R ", 2) == 0) { cur.r_g++; }

            if (is_tof) {
                total_tof++;
                if (first_tof_op < 0) first_tof_op = line_no;
                if (push_depth > 0) {
                    cur.cond_tof++;
                    if (first_cond_tof_op < 0) first_cond_tof_op = line_no;
                    last_cond_tof_op = line_no;
                }
            }

            // Parse qubit args quickly
            int qargs[4];
            int nq = 0;
            const char* p = std::strchr(line, ' ');
            while (p && nq < 4) {
                while (*p == ' ') p++;
                if (!*p) break;
                if (p[0] == 'q' && p[1] >= '0' && p[1] <= '9') {
                    qargs[nq++] = std::atoi(p + 1);
                } else if (p[0] == 'i' && p[1] == 'f') {
                    break;
                }
                p = std::strchr(p, ' ');
            }
            for (int i = 0; i < nq; ++i) {
                int q = qargs[i];
                if (q >= 0 && q < 900) {
                    if (q_first[q] < 0) q_first[q] = line_no;
                    q_last[q] = line_no;
                    cur_anc_touch[q] = 1;
                }
            }
            if (line[0] == 'C' && line[1] == 'C' && line[2] == 'X' && nq >= 3) {
                q_ccx_tgt[qargs[2]]++;
            } else if (line[0] == 'C' && line[1] == 'X' && nq >= 2) {
                q_cx_tgt[qargs[1]]++;
            } else if (line[0] == 'H' && line[1] == 'M' && nq >= 1) {
                q_hmr[qargs[0]]++;
                cur_anc_reset[qargs[0]] = 1;
            } else if (line[0] == 'R' && line[1] == ' ' && nq >= 1) {
                q_r[qargs[0]]++;
                cur_anc_reset[qargs[0]] = 1;
            }

            if (first_tof_op > 0 && line_no >= first_tof_op && sample_block1_ops.size() < 40) {
                sample_block1_ops.push_back(line);
            }
            if (first_cond_tof_op > 0 && line_no >= first_cond_tof_op && sample_block2_ops.size() < 40) {
                sample_block2_ops.push_back(line);
            }
            if (last_cond_tof_op > 0 && line_no > 110000000LL && sample_block4_ops.size() < 40) {
                sample_block4_ops.push_back(line);
            }
        }

        if (cur.bit_ops + cur.real_ops >= 10000000LL) flush_bucket();
    }
    if (cur.bit_ops + cur.real_ops > 0) flush_bucket();
    std::fclose(f);

    // Emit JSON
    std::printf("{\n");
    std::printf("  \"total_ops\": %lld, \"bit_ops\": %lld, \"total_tof\": %lld,\n", line_no, bit_ops, total_tof);
    std::printf("  \"first_tof_op\": %lld, \"first_cond_tof_op\": %lld, \"last_cond_tof_op\": %lld,\n",
                first_tof_op, first_cond_tof_op, last_cond_tof_op);
    std::printf("  \"buckets\": [\n");
    for (size_t i = 0; i < buckets.size(); ++i) {
        auto& b = buckets[i];
        std::printf("    {\"start\": %lld, \"end\": %lld, \"real_ops\": %lld, \"bit_ops\": %lld, \"ccx\": %lld, \"ccz\": %lld, \"cswap\": %lld, \"cond_tof\": %lld, \"cx\": %lld, \"cz\": %lld, \"swap\": %lld, \"hmr\": %lld, \"r\": %lld, \"push\": %lld, \"pop\": %lld, \"max_d\": %d, \"anc_touch\": %d, \"anc_rst\": %d}%s\n",
                    b.start_op, b.end_op, b.real_ops, b.bit_ops, b.ccx, b.ccz, b.cswap, b.cond_tof,
                    b.cx, b.cz, b.swap_g, b.hmr, b.r_g, b.push_c, b.pop_c, b.max_depth,
                    b.anc_written_unique, b.anc_reset_unique, (i+1<buckets.size() ? "," : ""));
    }
    std::printf("  ],\n");
    std::printf("  \"ancillas\": [\n");
    std::vector<int> ancs;
    for (int q = 0; q < 900; ++q) if (!is_syndrome[q]) ancs.push_back(q);
    for (size_t i = 0; i < ancs.size(); ++i) {
        int q = ancs[i];
        std::printf("    {\"q\": %d, \"first\": %lld, \"last\": %lld, \"ccx_t\": %lld, \"cx_t\": %lld, \"hmr\": %lld, \"r\": %lld}%s\n",
                    q, q_first[q], q_last[q], q_ccx_tgt[q], q_cx_tgt[q], q_hmr[q], q_r[q], (i+1<ancs.size() ? "," : ""));
    }
    std::printf("  ],\n");
    std::printf("  \"sample_block1\": [");
    for (size_t i = 0; i < sample_block1_ops.size(); ++i) {
        std::printf("\"%s\"%s", sample_block1_ops[i].c_str(), (i+1<sample_block1_ops.size()?", ":""));
    }
    std::printf("],\n  \"sample_block2\": [");
    for (size_t i = 0; i < sample_block2_ops.size(); ++i) {
        std::printf("\"%s\"%s", sample_block2_ops[i].c_str(), (i+1<sample_block2_ops.size()?", ":""));
    }
    std::printf("],\n  \"sample_block4\": [");
    for (size_t i = 0; i < sample_block4_ops.size(); ++i) {
        std::printf("\"%s\"%s", sample_block4_ops[i].c_str(), (i+1<sample_block4_ops.size()?", ":""));
    }
    std::printf("]\n}\n");
    return 0;
}
"""


def dissect_dqi_0af13d33(path: Path, km: Any) -> dict[str, Any]:
    t0 = time.monotonic()
    c = km.Circuit.from_file(str(path), format="kmb")
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        kmx_path = td_p / "dqi.kmx"
        c.to_file(str(kmx_path), format="kmx")
        del c
        cpp_path = td_p / "scan.cpp"
        bin_path = td_p / "scan"
        cpp_path.write_text(CPP_DQI_SCANNER, encoding="utf-8")
        subprocess.run(["g++", "-O3", str(cpp_path), "-o", str(bin_path)], check=True)
        proc = subprocess.run([str(bin_path), str(kmx_path)], capture_output=True, text=True, check=True)
        data = json.loads(proc.stdout)
    data["elapsed_s"] = round(time.monotonic() - t0, 2)
    return data


def run_lab(work_dir: Path) -> dict[str, Any]:
    client = KaggleClient(work_dir=work_dir)
    client.download_competition_files("downloads")
    client.fetch_top_kernels("downloads", limit=2)
    candidates = _discover_candidates(work_dir / "downloads", work_dir)
    vpaths = VerifierPaths.discover(work_dir)
    sys.path.insert(0, str(vpaths.kickmix_dir))
    import kickmix as km

    inv_cand = next((c for c in candidates["invsqrt"] if c["sha256"].startswith("19ac00a3")), None)
    dqi_cand = next((c for c in candidates["dqi"] if c["sha256"].startswith("0af13d33")), None)
    dfth_cand = next((c for c in candidates["dfthcsos"] if c["npz_sha256"].startswith("738527f3")), None)

    out: dict[str, Any] = {}
    if inv_cand:
        out["invsqrt"] = dissect_invsqrt_19ac00a3(work_dir / inv_cand["path"], km)
    if dfth_cand:
        out["dfthcsos_angle9"] = dissect_angle_k_9(work_dir / dfth_cand["dir"], vpaths, km)
    if dqi_cand:
        out["dqi"] = dissect_dqi_0af13d33(work_dir / dqi_cand["path"], km)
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
