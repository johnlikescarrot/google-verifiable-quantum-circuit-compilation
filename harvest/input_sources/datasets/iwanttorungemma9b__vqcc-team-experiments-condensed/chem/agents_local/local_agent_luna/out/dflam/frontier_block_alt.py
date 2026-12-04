"""Block-alternating continuous lambda_eff probe for a DF-THC start.

Usage: frontier_block_alt.py INIT.npz OUT.npz OUT.json STEPS TARGET_E2 LR SEED GAP_MIN GAP_MAX

Alternates 250-step blocks of (U,w) and W-offset updates. The output is a
continuous research factorization, not an official quantized submission.
"""
import json
import sys
import time
import tarfile

import numpy as np
import torch

init, out_npz, out_json = sys.argv[1:4]
steps, target = int(sys.argv[4]), float(sys.argv[5])
lr, seed = float(sys.argv[6]), int(sys.argv[7])
gap_min, gap_max = float(sys.argv[8]), float(sys.argv[9])
torch.manual_seed(seed)
np.random.seed(seed)
device = "cuda"
sys.path.insert(0, "/content/verifiers")
with tarfile.open("/content/official_verifier.tar.gz", "r:gz") as archive:
    archive.extractall("/content/verifiers", filter="data")
import dfthcsos.verify as DV

inp = DV.load_inputs(init)
z = np.load(init)
ref = inp.ref
N = ref["orbitals"]
eta, ecore, Eup = ref["electrons"], ref["ecore"], inp.energy_upper
S, beta1 = inp.S, inp.beta_1
tei = np.asarray(ref["tei"], np.float64)
oei = np.asarray(ref["oei"], np.float64)
h1_thc = oei - 0.5 * np.einsum("prrq->pq", tei)
T = tei.copy()
d = np.arange(N)
T[:, :, d, d] += 0.5 * S[:, :, None]
T[d, d, :, :] += 0.5 * S[None, :, :]
Tm = torch.tensor(T.reshape(N * N, N * N), dtype=torch.float32, device=device)
del T, tei
base1 = torch.tensor(h1_thc - 0.5 * eta * S + beta1 * np.eye(N), dtype=torch.float64, device=device)
u = torch.tensor(np.asarray(z["U"], np.float32), device=device, requires_grad=True)
w = torch.tensor(np.asarray(inp.w, np.float32), device=device, requires_grad=True)
W = torch.tensor(np.asarray(inp.W, np.float64), device=device, requires_grad=True)
R, B, C = inp.w.shape
FLOOR = 3.914898


def evaluate(u_, w_, W_, smooth=0.0):
    un = u_ / u_.norm(dim=2, keepdim=True)
    X = torch.einsum("rbp,rbq,rbc->rcpq", un, un, w_)
    Xm = X.reshape(R * C, N * N)
    e2 = (Xm.T @ Xm - Tm).pow(2).sum().double().sqrt()
    h1p = base1 - torch.einsum("rc,rcpq->pq", W_, X.double())
    ev = torch.linalg.eigvalsh(0.5 * (h1p + h1p.T))
    absev = torch.sqrt(ev * ev + smooth**2) if smooth else ev.abs()
    lam1 = absev.sum()
    wd = w_.double()
    l1 = torch.sqrt(wd * wd + smooth**2).sum(dim=1) if smooth else wd.abs().sum(dim=1)
    wB = W_ + wd.sum(dim=1)
    awB = torch.sqrt(wB * wB + smooth**2) if smooth else wB.abs()
    lam2 = 0.25 * (l1 + awB).pow(2).sum()
    Lam = lam1 + lam2
    Esos = ecore - eta * beta1 - (lam1 - ev.sum()) - 0.5 * (W_ * W_).sum()
    Egap = Eup - Esos
    leff = torch.sqrt(Egap * (2 * Lam - Egap))
    return {"e2": e2, "lam1": lam1, "lam2": lam2, "Lam": Lam, "Egap": Egap, "leff": leff}


def vals(m):
    return {k: round(float(v), 9) for k, v in m.items()}


opt_uw = torch.optim.Adam([{"params": [u], "lr": lr}, {"params": [w], "lr": lr * 0.1}])
opt_W = torch.optim.Adam([{"params": [W], "lr": lr * 0.1}])
start = time.time()
torch.cuda.reset_peak_memory_stats()
with torch.no_grad():
    print("init", vals(evaluate(u, w, W)), flush=True)
records = []
best = None
for it in range(steps):
    uw_phase = (it % 500) < 250
    u.requires_grad_(uw_phase)
    w.requires_grad_(uw_phase)
    W.requires_grad_(not uw_phase)
    opt_uw.zero_grad(set_to_none=True)
    opt_W.zero_grad(set_to_none=True)
    m = evaluate(u, w, W, smooth=1e-4)
    penalty = 1e7 * torch.relu(m["e2"] - target) ** 2
    penalty = penalty + 1e7 * torch.relu(gap_min - m["Egap"]) ** 2
    penalty = penalty + 1e7 * torch.relu(m["Egap"] - gap_max) ** 2
    (m["leff"] + penalty).backward()
    (opt_uw if uw_phase else opt_W).step()
    if it % 500 == 0 or it == steps - 1:
        with torch.no_grad():
            v = vals(evaluate(u, w, W))
        valid = v["e2"] <= target and v["Egap"] > FLOOR
        rec = {"step": it, "seconds": round(time.time() - start, 3), "block": "Uw" if uw_phase else "W", **v, "valid": valid}
        records.append(rec)
        if valid and (best is None or v["leff"] < best["leff"]):
            best = {**rec}
        print(rec, flush=True)

with torch.no_grad():
    final = vals(evaluate(u, w, W))
np.savez(
    out_npz,
    U=u.detach().cpu().numpy().astype(np.float64),
    w=w.detach().cpu().numpy().astype(np.float64),
    Woff=W.detach().cpu().numpy().astype(np.float64),
)
result = {
    "objective": "direct lambda_eff with error_2 and two-sided gap penalties; 250-step Uw/W blocks",
    "target_e2": target,
    "gap_min": gap_min,
    "gap_max": gap_max,
    "seed": seed,
    "wall_seconds": round(time.time() - start, 3),
    "peak_gpu_allocated_bytes": torch.cuda.max_memory_allocated(),
    "checkpoints": records,
    "best": best,
    "final": final,
}
with open(out_json, "w") as f:
    json.dump(result, f, indent=2)
print("RESULT", json.dumps(result, separators=(",", ":")), flush=True)
