"""Lead DF shape feasibility: continuous fit of the THC-block factorization (R groups, B unit vectors, C factors per group)
to T = tei + shift (verifier's error_2 formula, fp32 Gram), Adam + cosine lr, random or EY-guided init.
usage: thcfit.py R B C STEPS OUT.npz [init=ey|rand|NPZ] [lr=3e-3] [seed=0]"""
import sys, time, math, numpy as np, torch
sys.path.insert(0, '/workspaces/Quantum1/data/verifiers')
import dfthcsos.verify as DV
R, B, C, steps, out = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
init = sys.argv[6] if len(sys.argv) > 6 else 'ey'
lr0 = float(sys.argv[7]) if len(sys.argv) > 7 else 3e-3
seed = int(sys.argv[8]) if len(sys.argv) > 8 else 0
torch.manual_seed(seed); rng = np.random.default_rng(seed)
dev = 'cuda'
BASE = '/workspaces/dfthc_work/candidates/df_compliant_dfxora_relaxed_isabe29418b6c'
import glob
npzs = glob.glob(BASE + '/**/submission.npz', recursive=True) + glob.glob(BASE + '/**/*.npz', recursive=True)
inp = DV.load_inputs(npzs[0])
ref = inp.ref; N = ref['orbitals']
tei = np.asarray(ref['tei'], np.float64); S = inp.S
T = tei.copy(); d = np.arange(N)
T[:, :, d, d] += 0.5 * S[:, :, None]; T[d, d, :, :] += 0.5 * S[None, :, :]
Tm64 = T.reshape(N * N, N * N); Tm64 = 0.5 * (Tm64 + Tm64.T)
Tm = torch.tensor(Tm64, dtype=torch.float32, device=dev)
def ey_init():
    import os
    cf = '/workspaces/dfthc_work/lead2/df_shape/ey_top600.npz'
    if os.path.exists(cf):
        zz = np.load(cf); ev, V = zz['ev'], zz['V']
    else:
        ev, V = np.linalg.eigh(Tm64); idx = np.argsort(-ev)[:600]; ev, V = ev[idx], V[:, idx]; np.savez(cf, ev=ev, V=V)
    Xs = [math.sqrt(max(ev[i], 0)) * V[:, i].reshape(N, N) for i in range(R * C)]
    u = np.zeros((R, B, N)); w = np.zeros((R, B, C))
    for r in range(R):
        grp = Xs[r::R]  # interleave so groups have similar weight
        cand = []
        for c, X in enumerate(grp):
            mu, A = np.linalg.eigh(0.5 * (X + X.T))
            for p in range(N): cand.append((abs(mu[p]), A[:, p]))
        cand.sort(key=lambda t: -t[0])
        # greedy pick B nearly-distinct vectors
        chosen = []
        for s, a in cand:
            if all(abs(a @ b) < 0.95 for b in chosen): chosen.append(a)
            if len(chosen) == B: break
        while len(chosen) < B:
            v = rng.normal(size=N); chosen.append(v / np.linalg.norm(v))
        U = np.array(chosen); u[r] = U
        P = np.einsum('bp,bq->bpq', U, U).reshape(B, N * N)
        G = P @ P.T + 1e-6 * np.eye(B)
        for c, X in enumerate(grp):
            w[r, :, c] = np.linalg.solve(G, P @ X.reshape(-1))
    return u, w
if init == 'ey':
    u0, w0 = ey_init()
elif init == 'rand':
    u0 = rng.normal(size=(R, B, N)); w0 = rng.normal(size=(R, B, C)) * 0.05
else:
    z = DV.load_inputs(init); uu = np.load(init)['U']; ww = z.w
    u0 = uu[:R, :B]; w0 = ww[:R, :B, :C]
u = torch.tensor(u0, dtype=torch.float32, device=dev, requires_grad=True)
w = torch.tensor(w0, dtype=torch.float32, device=dev, requires_grad=True)
TT = float((Tm.double() ** 2).sum())
def e2fn(u, w):
    un = u / u.norm(dim=2, keepdim=True)
    X = torch.einsum('rbp,rbq,rbc->rcpq', un, un, w).reshape(R * C, N * N)
    XT = X @ Tm
    cross = (XT * X).sum()
    G = X @ X.T
    e2sq = TT - 2 * cross.double() + (G.double() ** 2).sum()
    return e2sq
def e2exact(u, w):
    un = u / u.norm(dim=2, keepdim=True)
    X = torch.einsum('rbp,rbq,rbc->rcpq', un, un, w).reshape(R * C, N * N)
    return float((X.T @ X - Tm).pow(2).sum().double().sqrt())
opt = torch.optim.Adam([u, w], lr=lr0)
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda it: 0.02 + 0.98 * 0.5 * (1 + math.cos(math.pi * min(it, steps) / steps)))
t0 = time.time()
with torch.no_grad(): print('init e2', e2exact(u, w), flush=True)
best = (1e9, None)
for it in range(steps):
    opt.zero_grad(); loss = e2fn(u, w); loss.backward(); opt.step(); sched.step()
    if it % max(1, steps // 10) == 0 or it == steps - 1:
        with torch.no_grad(): e = e2exact(u, w)
        print(it, f'{time.time()-t0:.0f}s e2 {e:.5f}', flush=True)
        if e < best[0]: best = (e, (u.detach().cpu().numpy().copy(), w.detach().cpu().numpy().copy()))
un = best[1][0] / np.linalg.norm(best[1][0], axis=2, keepdims=True)
np.savez(out, U=un, w=best[1][1], e2=best[0], shape=np.array([R, B, C]))
print('FINAL', R, B, C, 'e2', round(best[0], 5), 'RCB', R * B * C, flush=True)
