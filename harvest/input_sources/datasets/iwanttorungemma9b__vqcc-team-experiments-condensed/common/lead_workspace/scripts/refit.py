"""Fixed-vector weight refit for DF-THC-SOS (FeMoCo76o113e).

Given the decoded (quantized) vectors of a submission (fixed circuits), optimize the
weights w (R,B,C) and W (R,C) for any copy count C to minimize Lambda subject to
error_2 <= e2max, error_1 <= e1max, E_gap >= gmin. All in float64.

The pre-computed npz (precompute.py) holds K (RB x RB), M (RB x RB), Tnorm2, U2, V1,
base_h1p, ecore, electrons, beta_1.
"""
from __future__ import annotations
import math, time, json, sys, os
import numpy as np
import torch
from scipy.optimize import linear_sum_assignment

E_UPPER = -22140.27335
GAP_FLOOR = 3.914898
torch.set_default_dtype(torch.float64)


class Problem:
    def __init__(self, pre, R, B, device='cpu'):
        self.dev = device
        self.R, self.B = R, B
        t = lambda x: torch.as_tensor(np.asarray(x), dtype=torch.float64, device=device)
        self.K = t(pre['K']); self.M = t(pre['M'])
        RB = R * B
        self.M4 = self.M.reshape(R, B, R, B)
        self.Kd = torch.stack([self.K[r * B:(r + 1) * B, r * B:(r + 1) * B] for r in range(R)])  # (R,B,B)
        self.Tnorm2 = float(pre['Tnorm2'])
        self.U2 = t(pre['U2']); self.V1 = t(pre['V1'])
        self.base_h1p = t(pre['base_h1p'])
        self.ecore = float(pre['ecore']); self.eta = int(pre['electrons']); self.beta_1 = float(pre['beta_1'])
        self.const_sos = self.ecore - self.eta * self.beta_1
        self.perm = None

    def parts(self, w, W, eps=0.0, need_e1=True):
        R, B = self.R, self.B
        # Gram of X's: G[r,c,r',c'] = sum_bb' w[r,b,c] M[r,b,r',b'] w[r',b',c']
        Mw = torch.einsum('rbsd,sdc->rbsc', self.M4, w)          # (R,B,R,C)
        G = torch.einsum('rbe,rbsc->resc', w, Mw)                # (R,C,R,C)
        trK = torch.einsum('rbc,rbd,rdc->', w, self.Kd, w)
        e2sq = (G * G).sum() - 2.0 * trK + self.Tnorm2
        d = torch.einsum('rbc,rc->rb', w, W).reshape(-1)         # (RB,)
        h1p = self.base_h1p - (self.U2.T * d) @ self.U2
        h1p = 0.5 * (h1p + h1p.T)
        if need_e1:
            lam, vec = torch.linalg.eigh(h1p)
        else:
            lam = torch.linalg.eigvalsh(h1p); vec = None
        if eps > 0:
            sabs = lambda x: torch.sqrt(x * x + eps * eps) - eps
        else:
            sabs = torch.abs
        lam1 = sabs(lam).sum()
        s = w.sum(1)
        term = sabs(W + s) + sabs(w).sum(1)
        lam2 = 0.25 * (term * term).sum()
        Lam = lam1 + lam2
        esos = self.const_sos - (lam1 - lam.sum()) - 0.5 * (W * W).sum()
        gap = E_UPPER - esos
        out = dict(e2sq=e2sq, Lam=Lam, lam1=lam1, lam2=lam2, gap=gap, lam=lam)
        if need_e1:
            with torch.no_grad():
                ov = (self.V1 @ vec).abs().cpu().numpy()
                qi, ii = linear_sum_assignment(-ov)
                perm = np.empty(len(qi), dtype=np.int64); perm[qi] = ii
            perm = torch.as_tensor(perm, device=self.dev)
            mlam = lam[perm]
            rec = torch.einsum('j,jp,jq->pq', mlam, self.V1, self.V1)
            e1sq = ((rec - h1p) ** 2).sum()
            out['e1sq'] = e1sq
        return out

    def exact(self, w, W):
        with torch.no_grad():
            o = self.parts(w, W, 0.0, True)
        Lam = float(o['Lam']); gap = float(o['gap'])
        rad = gap * (2 * Lam - gap)
        return dict(error_2=math.sqrt(max(float(o['e2sq']), 0)), error_1=math.sqrt(max(float(o['e1sq']), 0)),
                    Lambda=Lam, E_gap=gap, lambda_eff=math.sqrt(rad) if rad > 0 else float('nan'),
                    lam1=float(o['lam1']), lam2=float(o['lam2']))


def al_optimize(prob, w, W, e2max=0.02 - 2e-9, e1max=0.0195, gmin=GAP_FLOOR + 2e-7,
                outer=30, inner=300, eps_sched=(1e-4, 1e-5, 1e-6, 1e-7, 1e-8), rho0=None,
                log=print, mask=None, time_limit=1e9):
    """Augmented Lagrangian over (w, W), objective lambda_eff (smoothed)."""
    w = w.clone().requires_grad_(True); W = W.clone().requires_grad_(True)
    mu = dict(e2=0.0, e1=0.0, gap=0.0)
    rho = dict(e2=1e3 if rho0 is None else rho0, e1=1e2, gap=1e2)
    best = None
    t0 = time.time()
    for k in range(outer):
        eps = eps_sched[min(k, len(eps_sched) - 1)]
        opt = torch.optim.LBFGS([w, W], lr=1.0, max_iter=inner, history_size=50,
                                tolerance_grad=1e-14, tolerance_change=1e-16, line_search_fn='strong_wolfe')

        def cons(o):
            # normalized inequality constraints c <= 0
            c_e2 = (o['e2sq'] - e2max ** 2) / (e2max ** 2)
            c_e1 = (o['e1sq'] - e1max ** 2) / (e1max ** 2)
            c_gap = (gmin - o['gap'])
            return dict(e2=c_e2, e1=c_e1, gap=c_gap)

        def closure():
            opt.zero_grad()
            ww = w if mask is None else w * mask
            o = prob.parts(ww, W, eps, True)
            c = cons(o)
            f = torch.sqrt(o['gap'].clamp(min=1e-6) * (2 * o['Lam'] - o['gap']))
            for key, ck in c.items():
                f = f + (torch.clamp(mu[key] + rho[key] * ck, min=0) ** 2 - mu[key] ** 2) / (2 * rho[key])
            f.backward()
            return f
        opt.step(closure)
        with torch.no_grad():
            ww = w if mask is None else w * mask
            o = prob.parts(ww, W, eps, True)
            c = cons(o)
            for key in mu:
                mu[key] = max(0.0, mu[key] + rho[key] * float(c[key]))
            ex = prob.exact(ww, W)
        feas = ex['error_2'] <= e2max and ex['error_1'] <= e1max and ex['E_gap'] >= gmin
        log(f"[{k}] eps={eps:.0e} lam_eff={ex['lambda_eff']:.6f} Lam={ex['Lambda']:.5f} e2={ex['error_2']:.10f} "
            f"e1={ex['error_1']:.5f} gap={ex['E_gap']:.8f} mu={ {k_: round(v, 4) for k_, v in mu.items()} } feas={feas} t={time.time()-t0:.0f}s")
        if feas and (best is None or ex['lambda_eff'] < best[0]):
            best = (ex['lambda_eff'], ww.detach().clone(), W.detach().clone(), ex)
        for key in mu:
            if float(c[key]) > 0:
                rho[key] *= 3.0
        if time.time() - t0 > time_limit:
            break
    return best, (w.detach() if mask is None else (w * mask).detach()), W.detach()
