"""Line-searched fixed-U w/W refit for the continuous DF-THC frontier.

Usage: frontier_lbfgs_fixed_u.py INIT.npz OUT.npz OUT.json OUTER_STEPS TARGET_E2 GAP_MIN GAP_MAX
"""
import json
import sys
import time
import tarfile

import numpy as np
import torch

init, out_npz, out_json = sys.argv[1:4]
outer_steps, target = int(sys.argv[4]), float(sys.argv[5])
gap_min, gap_max = float(sys.argv[6]), float(sys.argv[7])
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
u = torch.tensor(np.asarray(z["U"], np.float32), device=device, requires_grad=False)
w = torch.tensor(np.asarray(inp.w, np.float32), device=device, requires_grad=True)
W = torch.tensor(np.asarray(inp.W, np.float64), device=device, requires_grad=True)
R, B, C = inp.w.shape
FLOOR = 3.914898


def evaluate(smooth=0.0):
    un = u / u.norm(dim=2, keepdim=True)
    X = torch.einsum("rbp,rbq,rbc->rcpq", un, un, w)
    Xm = X.reshape(R * C, N * N)
    e2 = (Xm.T @ Xm - Tm).pow(2).sum().double().sqrt()
    h1p = base1 - torch.einsum("rc,rcpq->pq", W, X.double())
    ev = torch.linalg.eigvalsh(0.5 * (h1p + h1p.T))
    absev = torch.sqrt(ev * ev + smooth**2) if smooth else ev.abs()
    lam1 = absev.sum()
    wd = w.double()
    l1 = torch.sqrt(wd * wd + smooth**2).sum(dim=1) if smooth else wd.abs().sum(dim=1)
    wB = W + wd.sum(dim=1)
    awB = torch.sqrt(wB * wB + smooth**2) if smooth else wB.abs()
    lam2 = 0.25 * (l1 + awB).pow(2).sum()
    Lam = lam1 + lam2
    Esos = ecore - eta * beta1 - (lam1 - ev.sum()) - 0.5 * (W * W).sum()
    Egap = Eup - Esos
    leff = torch.sqrt(Egap * (2 * Lam - Egap))
    penalty = 1e7 * torch.relu(e2 - target) ** 2
    penalty = penalty + 1e7 * torch.relu(gap_min - Egap) ** 2
    penalty = penalty + 1e7 * torch.relu(Egap - gap_max) ** 2
    return {"e2": e2, "lam1": lam1, "lam2": lam2, "Lam": Lam, "Egap": Egap, "leff": leff, "loss": leff + penalty}


def vals(m):
    return {k: round(float(m[k]), 9) for k in ("e2", "lam1", "lam2", "Lam", "Egap", "leff", "loss")}


optimizer = torch.optim.LBFGS(
    [w, W],
    lr=1.0,
    max_iter=5,
    max_eval=15,
    tolerance_grad=1e-8,
    tolerance_change=1e-10,
    history_size=20,
    line_search_fn="strong_wolfe",
)
torch.cuda.reset_peak_memory_stats()
start = time.time()
with torch.no_grad():
    initial = vals(evaluate())
print("init", initial, flush=True)
records, best = [], None
for outer in range(outer_steps):
    def closure():
        optimizer.zero_grad(set_to_none=True)
        m = evaluate(smooth=1e-4)
        m["loss"].backward()
        return m["loss"]
    optimizer.step(closure)
    with torch.no_grad():
        m = evaluate()
        v = vals(m)
    valid = v["e2"] <= target and v["Egap"] > FLOOR
    rec = {"outer": outer + 1, "seconds": round(time.time() - start, 3), **v, "valid": valid}
    records.append(rec)
    if valid and (best is None or rec["leff"] < best["leff"]):
        best = rec
    print(rec, flush=True)

with torch.no_grad():
    final = vals(evaluate())
Woff = W.detach().cpu().numpy().astype(np.float64)
w_np = w.detach().cpu().numpy().astype(np.float64)
np.savez(out_npz, U=u.cpu().numpy().astype(np.float64), w=w_np, Woff=Woff)
result = {
    "objective": "fixed U; L-BFGS strong-Wolfe line search on direct lambda_eff with squared error/gap penalties",
    "target_e2": target,
    "gap_min": gap_min,
    "gap_max": gap_max,
    "outer_steps": outer_steps,
    "max_inner_iterations": 5,
    "wall_seconds": round(time.time() - start, 3),
    "peak_gpu_allocated_bytes": torch.cuda.max_memory_allocated(),
    "initial": initial,
    "checkpoints": records,
    "best": best,
    "final": final,
}
with open(out_json, "w") as f:
    json.dump(result, f, indent=2)
print("RESULT", json.dumps(result, separators=(",", ":")), flush=True)
