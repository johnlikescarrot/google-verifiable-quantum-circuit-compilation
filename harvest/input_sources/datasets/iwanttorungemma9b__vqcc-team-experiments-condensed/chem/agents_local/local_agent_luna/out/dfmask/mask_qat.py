"""Two-body masked-angle QAT for DFTHC loader co-design.

Entries get k low free bits from the original decoded parent amplitude:
    k = clip(floor(log2(AREF / amplitude)), 0, KMAX).
The chosen policy fixes those bits during the recovery fit.  ``zero`` models
forced-zero low bits; ``ones`` and ``random`` are adverse/arbitrary patterns.

Usage:
  python mask_qat.py BASE.npz AREF KMAX STEPS LR_THETA LR_W POLICY SEED OUT.npz
"""
import math
import sys
import time

import numpy as np
import torch

sys.path.insert(0, "/content/verifiers")
import dfthcsos.verify as DV


if len(sys.argv) != 10:
    raise SystemExit(__doc__)
base = sys.argv[1]
aref = float(sys.argv[2])
kmax = int(sys.argv[3])
steps = int(sys.argv[4])
lrt = float(sys.argv[5])
lrw = float(sys.argv[6])
policy = sys.argv[7]
seed = int(sys.argv[8])
out = sys.argv[9]

if policy not in {"zero", "ones", "random"}:
    raise SystemExit("POLICY must be zero, ones, or random")
torch.manual_seed(seed)
np.random.seed(seed)
dev = "cuda" if torch.cuda.is_available() else "cpu"
SUB = base
z = np.load(SUB)
edges = z["tree_edges"]
angle_words = z["angle_words"].astype(np.int64)
inp = DV.load_inputs(SUB)
N = inp.num_orbitals
R, B, C = inp.w.shape
words2_0 = angle_words[N:].copy()
theta0 = np.pi * words2_0.astype(np.float64) / 128.0

# Mask is defined from the parent amplitude before each decoding rotation.
V = np.zeros((words2_0.shape[0], N), dtype=np.float64)
V[:, 0] = 1.0
amp = np.zeros(words2_0.shape, dtype=np.float64)
for t, (p, c) in enumerate(edges):
    amp[:, t] = np.abs(V[:, p])
    pv, cv = V[:, p].copy(), V[:, c].copy()
    th = theta0[:, t]
    V[:, p] = np.cos(th) * pv - np.sin(th) * cv
    V[:, c] = np.sin(th) * pv + np.cos(th) * cv
k = np.clip(np.floor(np.log2(aref / np.maximum(amp, 1e-12))), 0, kmax).astype(np.int64)
free_fraction = float(k.sum() / (8 * k.size))

# A low-bit code per angle.  ``ones`` is the maximal residue for every mask;
# random is a fixed independent assignment, reproducible by SEED.
if policy == "zero":
    code = np.zeros_like(k)
elif policy == "ones":
    code = (1 << k) - 1
else:
    code = np.where(k > 0, np.random.randint(0, 16, size=k.shape) % (1 << np.maximum(k, 1)), 0)

print(f"device={dev} shape={(R, B, C)} AREF={aref:g} KMAX={kmax} policy={policy} "
      f"free_fraction={free_fraction:.6f} entries={np.mean(k > 0):.6f}", flush=True)

ref = inp.ref
tei = np.asarray(ref["tei"], dtype=np.float64)
S = inp.S
T = tei.copy()
d = np.arange(N)
T[:, :, d, d] += 0.5 * S[:, :, None]
T[d, d, :, :] += 0.5 * S[None, :, :]
Tm = torch.tensor(T.reshape(N * N, N * N), dtype=torch.float32, device=dev)
del T, tei
w = torch.tensor(inp.w, dtype=torch.float32, device=dev, requires_grad=True)
base_step = math.pi / 128.0
step = torch.tensor(base_step * (2.0 ** k), dtype=torch.float64, device=dev)
offset = torch.tensor(base_step * code, dtype=torch.float64, device=dev)
theta = torch.tensor(theta0, dtype=torch.float64, device=dev, requires_grad=True)
E = [(int(p), int(c)) for p, c in edges]


def qtheta(th):
    snapped = torch.round((th - offset) / step) * step + offset
    return th + (snapped - th).detach()


def decode(th):
    rows = th.shape[0]
    cols = [torch.ones(rows, dtype=th.dtype, device=dev)]
    cols.extend(torch.zeros(rows, dtype=th.dtype, device=dev) for _ in range(N - 1))
    cs, sn = torch.cos(th), torch.sin(th)
    for t, (p, c) in enumerate(E):
        pv, cv = cols[p], cols[c]
        cols[p] = cs[:, t] * pv - sn[:, t] * cv
        cols[c] = sn[:, t] * pv + cs[:, t] * cv
    return torch.stack(cols, dim=1)


def e2sq(th, ww):
    u = decode(qtheta(th)).float().reshape(R, B, N)
    X = torch.einsum("rbp,rbq,rbc->rcpq", u, u, ww).reshape(R * C, N * N)
    return (X.T @ X - Tm).pow(2).sum().double()


def save_best():
    if best is None:
        return
    words2, best_w = best
    all_words = angle_words.copy()
    all_words[N:] = words2
    np.savez(
        out,
        words2=words2,
        angle_words=all_words,
        w=best_w,
        k=k,
        code=code,
        aref=aref,
        kmax=kmax,
        free_fraction=free_fraction,
        policy=policy,
        seed=seed,
        e2_surrogate=best_e2,
    )


opt = torch.optim.Adam([{"params": [theta], "lr": lrt}, {"params": [w], "lr": lrw}])
t0 = time.time()
best_e2 = float("inf")
best = None
log_every = max(1, steps // 20)
for it in range(steps):
    opt.zero_grad(set_to_none=True)
    loss = e2sq(theta, w)
    loss.backward()
    e = math.sqrt(max(float(loss.detach()), 0.0))
    if e < best_e2:
        best_e2 = e
        with torch.no_grad():
            snapped = torch.round((theta - offset) / step) * step + offset
            word = torch.remainder(torch.round(snapped / base_step).to(torch.int64), 256).cpu().numpy()
            best = (word.copy(), w.detach().cpu().numpy().copy())
    opt.step()
    if it % log_every == 0 or it == steps - 1:
        print(f"step={it} sec={time.time()-t0:.1f} e2={e:.8f} best={best_e2:.8f}", flush=True)
        save_best()

words2, best_w = best
save_best()
print(f"FINAL policy={policy} free_fraction={free_fraction:.6f} e2_surrogate={best_e2:.9f} "
      f"seconds={time.time()-t0:.2f}", flush=True)
