"""Variable-projection gate test (card 2026-10-25-flatland-projection-search). Local CPU, numpy/scipy only.
usage: python3 -I scripts/chemistry_varpro_gate.py"""
import json, math, sys, time, hashlib
from pathlib import Path
import numpy as np
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts" / "chemistry_campaign"))
import scoring
VD = REPO / "data/official_full/verifiers"
NPZ = REPO / "outputs/chemistry-recipes-2026-10-25/datasets/anazemcev/thc_femoco_thc_r5.npz"
OUT = REPO / "outputs/chemistry-shared-basis-2026-10-25/varpro_gate.json"
N = 76
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
t0 = time.time(); wall = {}
vd, ref, dm, _cp, ref_data = scoring.official(VD)
sh = ref.load_fixed_shifts(VD / "dfthcsos/FeMoCo76o113e.fixed_shifts.npz")
S = np.asarray(dm.symmetric_from_lower(sh["Hsym_lower"], N), float)
tei = np.asarray(ref_data["tei"], float); d = np.arange(N)
T_full = tei.copy(); T_full[:, :, d, d] += 0.5 * S[:, :, None]; T_full[d, d, :, :] += 0.5 * S[None, :, :]
rows, cols = np.tril_indices(N); scale = np.where(rows == cols, 1.0, math.sqrt(2.0)); pairs = rows * N + cols
T = T_full.reshape(N * N, N * N)[np.ix_(pairs, pairs)] * np.outer(scale, scale); T = 0.5 * (T + T.T)
Tf2 = float(np.sum(T * T))
z = scoring.load_arrays(NPZ)
words, edges = z["angle_words"], z["tree_edges"]
u_dec = dm.reconstruct_u_vectors(words / (1 << 10), edges)[N:]
forms = {"decoded_11bit": u_dec, "stored_float_U": z["U"][0]}
for k in forms: forms[k] = forms[k] / np.linalg.norm(forms[k], axis=1, keepdims=True)

def flat(u):  # (B,2926) pair-space vectors of u_b u_b^T
    return (u[:, rows] * u[:, cols] * scale).T

def err_pair(M, Sm):
    A = M @ Sm @ M.T
    return 1e3 * math.sqrt(max(float(np.sum(A * A)) - 2 * float(np.sum(A * T)) + Tf2, 0.0))

def err_official(u, w):  # w (B,C)
    X = dm.reconstruct_x(u[None], w[None]); X = np.tril(X) + np.swapaxes(np.tril(X, k=-1), -1, -2)
    h2 = dm.reconstruct_h2(X); h2 -= T_full
    return 1e3 * float(np.linalg.norm(h2.ravel()))

def err_official_indef(u, Sm):  # same full-tensor arithmetic for an indefinite S* (cannot be written as sum X(x)X)
    Xb = np.einsum("bp,bq->bpq", u, u).reshape(len(u), -1)
    h2 = (Xb.T @ Sm @ Xb).reshape(N, N, N, N); h2 -= T_full
    return 1e3 * float(np.linalg.norm(h2.ravel()))

res = {"card": "experiments/2026-10-25-flatland-projection-search.md", "evidence_tier": "local analysis with the official equations",
       "inputs": {"public_npz_sha256": sha(NPZ), "fcidump_sha256": sha(VD / "dfthcsos/FeMoCo76o113e.fixed_shifts.npz"), "dfthc_math_sha256": sha(VD / "dfthcsos/scoreinfra/dfthc_math.py"),
                  "this_script_sha256": sha(__file__)},
       "controls": {"public_decoded_words_mHa_scorer": None, "continuous_retrain_final_E2_mHa_float64": None, "eckart_young_floor_rank384_mHa": 4.984116764773707}}
res["inputs"]["fixed_shifts_sha256"] = res["inputs"].pop("fcidump_sha256")
res["inputs"]["fcidump_sha256"] = sha(VD / "dfthcsos/FeMoCo76o113e.fcidump")
rep = json.load(open(REPO / "outputs/chemistry-campaign-2026-10-25/local-diag/r1_b496_c384/train_report.json"))
res["controls"]["continuous_retrain_final_E2_mHa_float64"] = rep["metrics"]["final_E2_mHa_float64"]
ev = scoring.evaluate(z, 11, J=10, verifiers=VD)
res["controls"]["public_decoded_words_mHa_scorer"] = 1e3 * ev["metrics"]["error_2"]
res["controls"]["public_Lambda"], res["controls"]["public_lambda_eff"] = ev["metrics"]["Lambda"], ev["metrics"]["lambda_eff"]
# public weights evaluated through this path (sanity)
for name, u in forms.items():
    res["controls"][f"public_weights_{name}_official_arith_mHa"] = err_official(u, z["W"][0])
print("controls", res["controls"], flush=True)
for name, u in forms.items():
    t1 = time.time()
    M = flat(u)
    Q, R = np.linalg.qr(M)
    sv = np.linalg.svd(R, compute_uv=False)
    Ri = np.linalg.inv(R)
    Sst = Ri @ (Q.T @ T @ Q) @ Ri.T; Sst = 0.5 * (Sst + Sst.T)
    ev_, V = np.linalg.eigh(Sst)  # ascending
    out = {"M_cond": float(sv[0] / sv[-1]), "n_negative_eigs_Sstar": int(np.sum(ev_ < 0)), "Sstar_top_eigs": [float(x) for x in ev_[::-1][:5]]}
    # case 1
    out["case1_unconstrained_error2_mHa_pair"] = err_pair(M, Sst)
    out["case1_unconstrained_error2_mHa_official_fulltensor"] = err_official_indef(u, Sst)
    # case 2
    pos = np.clip(ev_, 0, None)
    neg = ev_[ev_ < 0]
    out["negative_mass_clipped"] = {"sum_abs": float(-neg.sum()), "max_abs": float(-neg.min()) if neg.size else 0.0,
                                    "fraction_of_trace_abs": float(-neg.sum() / np.sum(np.abs(ev_))), "fro_fraction": float(np.linalg.norm(neg) / np.linalg.norm(ev_))}
    out["case2_psd_error2_mHa_pair"] = err_pair(M, (V * pos) @ V.T)
    W2 = V * np.sqrt(pos)  # 496 copies
    out["case2_psd_error2_mHa_official"] = err_official(u, W2)
    out["case2_psd_numerical_rank"] = int(np.sum(pos > 1e-12 * pos.max()))
    # case 3
    idx = np.argsort(-pos)[:384]
    W3 = V[:, idx] * np.sqrt(pos[idx])
    out["case3_psd_rank384_error2_mHa_official"] = err_official(u, W3)
    out["case3_psd_rank384_error2_mHa_pair"] = err_pair(M, (V[:, idx] * pos[idx]) @ V[:, idx].T)
    out["case3_eigs_dropped_sum"] = float(pos.sum() - pos[idx].sum())
    idu = np.argsort(-np.abs(ev_))[:384]
    Su = (V[:, idu] * ev_[idu]) @ V[:, idu].T
    out["case3_unclipped_rank384_error2_mHa_INFEASIBLE_if_indefinite"] = err_pair(M, Su)
    out["case3_unclipped_kept_negative_eigs"] = int(np.sum(ev_[idu] < 0))
    # metric-aware (exact) PSD / rank-384 projection: work in P = Q^T T Q, S' = R S R^T (PSD and rank are preserved by the congruence)
    P = Q.T @ T @ Q; P = 0.5 * (P + P.T)
    pe, pV = np.linalg.eigh(P); ppos = np.clip(pe, 0, None)
    def from_Sprime(Sp):  # S = R^-1 S' R^-T
        return Ri @ Sp @ Ri.T
    ma = {}
    ma["psd_full_error2_mHa"] = err_pair(M, from_Sprime((pV * ppos) @ pV.T))
    for Cc in (384,):
        ix = np.argsort(-ppos)[:Cc]
        Sp = (pV[:, ix] * ppos[ix]) @ pV[:, ix].T
        Sm = from_Sprime(Sp)
        ma[f"psd_rank{Cc}_error2_mHa_pair"] = err_pair(M, Sm)
        ev2, V2 = np.linalg.eigh(0.5 * (Sm + Sm.T)); ev2 = np.clip(ev2, 0, None); i2 = np.argsort(-ev2)[:Cc]
        Wm = V2[:, i2] * np.sqrt(ev2[i2])
        ma[f"psd_rank{Cc}_error2_mHa_official"] = err_official(u, Wm)
        ma["_W384"] = Wm
    ma["negative_mass_in_P"] = float(-pe[pe < 0].sum())
    ma["note"] = "exact minimiser of ||M S M^T - T|| over PSD S of rank<=384 for this dictionary (Eckart-Young in the QR metric); the card's literal clip of S* is not the minimiser"
    # step 4: only for the decoded form (the scorer decodes words)
    if name == "decoded_11bit":
        arr = dict(z); arr["W"] = W3[None]
        arr["H2_I"] = W3.sum(axis=0)[None]  # offsets W^(rho c) = H2_I - sum_b w = 0 (free; set to zero)
        e = scoring.evaluate(arr, 11, J=10, verifiers=VD)
        arr2 = dict(z); arr2["W"] = ma["_W384"][None]; arr2["H2_I"] = ma["_W384"].sum(axis=0)[None]
        e2m = scoring.evaluate(arr2, 11, J=10, verifiers=VD)
        out["metric_aware_rank384_scorer"] = {"offsets": "Woff = 0", "metrics": e2m["metrics"], "accepted_official": e2m["accepted_official"]}
        out["case3_scorer"] = {"offsets": "Woff = 0 (H2_I = sum_b w); the public Woff are tied to the public copy basis and not applicable", "metrics": e["metrics"],
                               "accepted_official": e["accepted_official"], "public_Lambda": 294.94, "public_lambda_eff": 47.8955}
        # for information: same weights, error_2 from scorer vs my path
    ma.pop('_W384'); out['metric_aware'] = ma
    out["seconds"] = time.time() - t1
    res[name] = out
    print(name, json.dumps(out, indent=1), flush=True)
res["wall_seconds"] = time.time() - t0
OUT.write_text(json.dumps(res, indent=1))
