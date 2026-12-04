"""STE quantization-aware refit at brot bits: latent Givens angles (submission tree) + continuous w, forward uses quantized
angles (exact decoded vectors), loss = verifier error_2^2. Starts from the trained submission words (8-bit) or an npz (U,w).
usage: qat7.py BROT STEPS LR_THETA LR_W OUT.npz [init.npz]"""
import sys, math, time, numpy as np, torch
sys.path.insert(0, '/workspaces/Quantum1/data/verifiers')
import dfthcsos.verify as DV
brot, steps, lrt, lrw, out = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
SUB = '/workspaces/dfthc_work/candidates/df_compliant_dfxora_relaxed_isabe29418b6c/submission.npz'
dev = 'cuda'
z = np.load(SUB); edges = z['tree_edges']; words8 = z['angle_words']; inp = DV.load_inputs(SUB)
ref = inp.ref; N = ref['orbitals']; tei = np.asarray(ref['tei'], np.float64); S = inp.S
T = tei.copy(); d = np.arange(N)
T[:, :, d, d] += 0.5 * S[:, :, None]; T[d, d, :, :] += 0.5 * S[None, :, :]
Tm = torch.tensor(T.reshape(N * N, N * N), dtype=torch.float32, device=dev); del T, tei
TT = float((Tm.double() ** 2).sum())
w0 = inp.w; R, B, C = w0.shape
theta0 = np.pi * words8[N:].astype(np.float64) / 128.0  # two-body rows only
if len(sys.argv) > 6:
    zz = np.load(sys.argv[6]); w0 = zz['w']
    if 'theta' in zz.files: theta0 = zz['theta']
s = math.pi / (1 << (brot - 1))
th = torch.tensor(theta0, dtype=torch.float64, device=dev, requires_grad=True)
w = torch.tensor(w0, dtype=torch.float32, device=dev, requires_grad=True)
E = [(int(p), int(c)) for p, c in edges]
def decode(theta):
    V = theta.shape[0]
    cols = [torch.ones(V, dtype=theta.dtype, device=dev)] + [torch.zeros(V, dtype=theta.dtype, device=dev) for _ in range(N - 1)]
    cs, sn = torch.cos(theta), torch.sin(theta)
    for t, (p, c) in enumerate(E):
        pv, cv = cols[p], cols[c]
        cols[p] = cs[:, t] * pv - sn[:, t] * cv; cols[c] = sn[:, t] * pv + cs[:, t] * cv
    return torch.stack(cols, 1)
def qtheta(theta):
    return theta + (torch.round(theta / s) * s - theta).detach()
def e2sq(theta, w):
    u = decode(qtheta(theta)).float().reshape(R, B, N)
    X = torch.einsum('rbp,rbq,rbc->rcpq', u, u, w).reshape(R * C, N * N)
    return (X.T @ X - Tm).pow(2).sum().double()
opt = torch.optim.Adam([{'params': [th], 'lr': lrt}, {'params': [w], 'lr': lrw}])
t0 = time.time(); best = (1e9, None)
for it in range(steps):
    opt.zero_grad(); l = e2sq(th, w); l.backward(); opt.step()
    e = math.sqrt(max(float(l), 0))
    if e < best[0]: best = (e, (th.detach().cpu().numpy().copy(), w.detach().cpu().numpy().copy()))
    if it % max(1, steps // 20) == 0 or it == steps - 1:
        print(it, f'{time.time()-t0:.0f}s e2 {e:.5f} best {best[0]:.5f}', flush=True)
thb, wb = best[1]
qw = np.mod(np.round(thb / s), 1 << brot).astype(np.int64)
np.savez(out, theta=thb, w=wb, words2=qw, e2=best[0], brot=brot)
print('FINAL brot', brot, 'best e2', round(best[0], 5), flush=True)
