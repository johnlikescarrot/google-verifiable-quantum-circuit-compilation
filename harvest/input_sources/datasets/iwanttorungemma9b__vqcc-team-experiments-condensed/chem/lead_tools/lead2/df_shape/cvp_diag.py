"""Lattice-quantization feasibility diagnostic for DF angle words.
Gauss-Newton Hessian H = J^T J of the verifier's error_2 residual w.r.t. the 85,800 two-body Givens angles at the current solution.
Stochastic Lanczos quadrature gives AM and GM of its spectrum. In the quadratic regime:
  naive rounding error^2 = (step^2/12) tr H;  optimal lattice point (Gaussian heuristic) error^2 ~ M/(2 pi e) step^2 GM.
  So the best possible improvement over naive rounding is gain_opt = sqrt(AM/GM * 2 pi e / 12), independent of the step (of brot).
usage: cvp_diag.py PROBES LANCZOS OUT.npz"""
import sys, math, time, numpy as np, torch
sys.path.insert(0, '/workspaces/Quantum1/data/verifiers')
import dfthcsos.verify as DV
probes, steps, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
SUB = '/workspaces/dfthc_work/candidates/df_compliant_dfxora_relaxed_npzfd4d4d00/submission.npz'
dev = 'cuda'; torch.manual_seed(20261108)
z = np.load(SUB); edges = z['tree_edges']; words = z['angle_words']; inp = DV.load_inputs(SUB)
ref = inp.ref; N = ref['orbitals']; tei = np.asarray(ref['tei'], np.float64); S = inp.S
T = tei.copy(); d = np.arange(N)
T[:, :, d, d] += 0.5 * S[:, :, None]; T[d, d, :, :] += 0.5 * S[None, :, :]
Tm = torch.tensor(T.reshape(N * N, N * N), dtype=torch.float32, device=dev); del T, tei
w0 = inp.w; R, B, C = w0.shape; w = torch.tensor(w0, dtype=torch.float32, device=dev)
theta = torch.tensor(np.pi * words[N:].astype(np.float64) / 128.0, dtype=torch.float32, device=dev)
E = [(int(p), int(c)) for p, c in edges]; M = theta.numel()
def decode(th):
    V = th.shape[0]; cols = [torch.ones(V, dtype=th.dtype, device=dev)] + [torch.zeros(V, dtype=th.dtype, device=dev) for _ in range(N - 1)]
    cs, sn = torch.cos(th), torch.sin(th)
    for t, (p, c) in enumerate(E):
        pv, cv = cols[p], cols[c]
        cols[p] = cs[:, t] * pv - sn[:, t] * cv; cols[c] = sn[:, t] * pv + cs[:, t] * cv
    return torch.stack(cols, 1)
def f(th):
    u = decode(th).reshape(R, B, N)
    X = torch.einsum('rbp,rbq,rbc->rcpq', u, u, w).reshape(R * C, N * N)
    return X.T @ X
with torch.no_grad():
    r0 = f(theta) - Tm; e0 = float(r0.double().pow(2).sum().sqrt()); print('e2 at current words', round(e0, 5), 'M', M, flush=True)
_, vjp_fn = torch.func.vjp(f, theta)
def hv(v):
    _, jv = torch.func.jvp(f, (theta,), (v,))
    return vjp_fn(jv)[0].detach()
t0 = time.time(); v = torch.randint(0, 2, theta.shape, device=dev, dtype=torch.float32) * 2 - 1; hv(v); print('one Hv', round(time.time() - t0, 3), 's', flush=True)
nodes, weights = [], []
for p in range(probes):
    v = (torch.randint(0, 2, theta.shape, device=dev, dtype=torch.float32) * 2 - 1).reshape(-1); v = v / v.norm()
    Q = [v]; al, be = [], []
    for j in range(steps):
        w_ = hv(Q[-1].reshape(theta.shape)).reshape(-1)
        a = float((w_ * Q[-1]).sum()); al.append(a)
        w_ = w_ - a * Q[-1] - (be[-1] * Q[-2] if j else 0)
        for q in Q: w_ = w_ - (w_ * q).sum() * q   # full reorthogonalization
        b = float(w_.norm())
        if b < 1e-9 or j == steps - 1: break
        be.append(b); Q.append(w_ / b)
    TT = np.diag(al) + np.diag(be[:len(al) - 1], 1) + np.diag(be[:len(al) - 1], -1)
    lam, ev = np.linalg.eigh(TT); nodes.append(lam); weights.append(ev[0, :] ** 2); del Q
    print(f'probe {p} done {time.time()-t0:.0f}s lam range {lam.min():.3e} {lam.max():.3e}', flush=True)
lam = np.concatenate(nodes); wt = np.concatenate(weights) / probes
am = float((wt * lam).sum()); trH = am * M
print('tr H', trH, 'sqrt(tr H) (compare 11.6 e2 per RMS rad)', math.sqrt(trH))
for clip in (1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-8):
    fl = max(lam.max() * clip, 0.0); l = np.maximum(lam, fl); gm = math.exp(float((wt * np.log(l)).sum()) / float(wt.sum()))
    print(f'clip {clip:g} x lam_max: GM {gm:.4e} AM/GM {am/gm:.2f} gain_opt {math.sqrt(am/gm*2*math.pi*math.e/12):.2f}x')
qs = np.cumsum(wt[np.argsort(lam)]) / wt.sum(); sl = np.sort(lam)
for q in (0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99): print(f'quantile {q}: lam {sl[np.searchsorted(qs, q)]:.3e}')
np.savez(out, lam=lam, wt=wt, e0=e0, M=M, am=am)
for b in (8, 7):
    step = math.pi / (1 << (b - 1)); print(f'brot {b}: naive rounding e2 {step/math.sqrt(12)*math.sqrt(trH):.4f}')
