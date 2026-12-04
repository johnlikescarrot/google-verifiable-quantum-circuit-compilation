"""Lead feasibility test: continuous minimization of lambda_eff (verifier formulas) over (u, w, W) with error_2 <= target,
E_gap >= floor (+margin), error_1 ignored (one-body rows are exact eigenvectors in the continuous model).
usage: lamopt.py INIT.npz OUT.npz STEPS TARGET_E2 [lr] [seed]"""
import sys, time, numpy as np, torch
sys.path.insert(0, '/workspaces/Quantum1/data/verifiers')
import dfthcsos.verify as DV
init, out, steps, target = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
lr = float(sys.argv[5]) if len(sys.argv) > 5 else 3e-4
dev = 'cuda'
inp = DV.load_inputs(init); z = np.load(init)
ref = inp.ref; N = ref['orbitals']; eta = ref['electrons']; ecore = ref['ecore']; Eup = inp.energy_upper
S = inp.S; beta1 = inp.beta_1
tei = np.asarray(ref['tei'], np.float64); oei = np.asarray(ref['oei'], np.float64)
h1_thc = oei - 0.5 * np.einsum('prrq->pq', tei)
T = tei.copy(); d = np.arange(N)
T[:, :, d, d] += 0.5 * S[:, :, None]; T[d, d, :, :] += 0.5 * S[None, :, :]
Tm = torch.tensor(T.reshape(N * N, N * N), dtype=torch.float32, device=dev); del T, tei
base1 = torch.tensor(h1_thc - 0.5 * eta * S + beta1 * np.eye(N), dtype=torch.float64, device=dev)
FLOOR = 3.914898 + 0.002
u = torch.tensor(z['U'], dtype=torch.float32, device=dev, requires_grad=True)
w = torch.tensor(inp.w, dtype=torch.float32, device=dev, requires_grad=True)
W = torch.tensor(inp.W, dtype=torch.float64, device=dev, requires_grad=True)
R, B, C = inp.w.shape
opt = torch.optim.Adam([{'params': [u], 'lr': lr}, {'params': [w], 'lr': lr * 0.1}, {'params': [W], 'lr': lr}])
const = Eup - ecore + eta * beta1
def evaluate(u, w, W, smooth=0.0):
    un = u / u.norm(dim=2, keepdim=True)
    X = torch.einsum('rbp,rbq,rbc->rcpq', un, un, w)  # (R,C,N,N) fp32
    Xm = X.reshape(R * C, N * N)
    resid = Xm.T @ Xm - Tm
    e2 = resid.pow(2).sum().double().sqrt()
    h1p = base1 - torch.einsum('rc,rcpq->pq', W, X.double())
    ev = torch.linalg.eigvalsh(0.5 * (h1p + h1p.T))
    absev = torch.sqrt(ev * ev + smooth ** 2) if smooth else ev.abs()
    lam1 = absev.sum()
    wd = w.double()
    l1 = torch.sqrt(wd * wd + smooth ** 2).sum(dim=1) if smooth else wd.abs().sum(dim=1)
    wB = W + wd.sum(dim=1)
    awB = torch.sqrt(wB * wB + smooth ** 2) if smooth else wB.abs()
    lam2 = 0.25 * (l1 + awB).pow(2).sum()
    Lam = lam1 + lam2
    Esos = ecore - eta * beta1 - (lam1 - ev.sum()) - 0.5 * (W * W).sum()
    Egap = Eup - Esos
    leff = torch.sqrt(Egap * (2 * Lam - Egap))
    return dict(e2=e2, lam1=lam1, lam2=lam2, Lam=Lam, Egap=Egap, leff=leff)
with torch.no_grad():
    m = evaluate(u, w, W); print('init', {k: round(float(v), 6) for k, v in m.items()}, flush=True)
mu = 2000.0; t0 = time.time(); best = None
for it in range(steps):
    opt.zero_grad()
    m = evaluate(u, w, W, smooth=1e-4)
    pen = 1e7 * torch.relu(m['e2'] - target) ** 2 + 1e5 * torch.relu(FLOOR + 0.01 - m['Egap']) ** 2
    loss = m['Lam'] + pen
    loss.backward(); opt.step()
    if it % 1000 == 0 or it == steps - 1:
        with torch.no_grad():
            me = evaluate(u, w, W)
        ok = float(me['e2']) <= target * 1.0005 and float(me['Egap']) >= 3.914898
        if ok and (best is None or float(me['leff']) < best[0]):
            best = (float(me['leff']), u.detach().cpu().numpy().copy(), w.detach().cpu().numpy().copy(), W.detach().cpu().numpy().copy())
        print(it, f"{time.time()-t0:.0f}s", {k: round(float(v), 5) for k, v in me.items()}, 'ok' if ok else '', flush=True)
if best:
    np.savez(out, U=best[1], w=best[2], Woff=best[3], leff=best[0]); print('BEST leff', best[0])
