"""Global lattice quantizer for the DF two-body angle words (Babai nearest plane over all 85,800 words at once).

Builds the exact Gauss-Newton Hessian H = J^T J of the verifier's error_2 residual in closed form (block formula below), Cholesky-factorizes it,
targets the regularized continuous Newton point, and rounds with Babai nearest-plane in the H metric. Then re-fits the continuous weights w and
reports the exact error_2. Compare: all earlier quantizers moved one word at a time.

  ||dRm||^2 = sum_{i,j} [ 4 S_ij ((u_i.u_j)(du_i.du_j) + (du_i.u_j)(u_i.du_j)) + 8 (du_i^T B_j u_i)(du_j^T B_i u_j) ]
  S_ij = w_i^T G w_j, G = <A^a, A^b>, A^(r,c) = sum_b w_rbc u_rb u_rb^T, B_j = sum_c w_jc A^(r_j,c).

usage: babai.py test
       babai.py run BROT OUTER MU OUT.npz [init.npz]
"""
import math
import sys
import time

import numpy as np
import scipy.linalg as sl
import torch

sys.path.insert(0, '/workspaces/Quantum1/data/verifiers')
import dfthcsos.verify as DV  # noqa: E402

SUB = '/workspaces/dfthc_work/candidates/df_compliant_dfxora_relaxed_npzfd4d4d00/submission.npz'
dev = 'cuda'
z = np.load(SUB)
edges = z['tree_edges']
words = z['angle_words']
inp = DV.load_inputs(SUB)
ref = inp.ref
N = ref['orbitals']
tei = np.asarray(ref['tei'], np.float64)
S_shift = inp.S
T = tei.copy()
d_ = np.arange(N)
T[:, :, d_, d_] += 0.5 * S_shift[:, :, None]
T[d_, d_, :, :] += 0.5 * S_shift[None, :, :]
Tm = torch.tensor(T.reshape(N * N, N * N), dtype=torch.float32, device=dev)
del T, tei
w0 = inp.w
R, B, C = w0.shape
E = [(int(p), int(c)) for p, c in edges]
L_EDGES = len(E)
RB = R * B
M = RB * L_EDGES
ib = torch.arange(B, device=dev).repeat_interleave(L_EDGES)


def decode_with_jac(theta):
    """theta (V,75) -> u (V,N), D (V,75,N) = du/dtheta, forward mode."""
    V = theta.shape[0]
    cols = torch.zeros(V, N, device=dev, dtype=theta.dtype)
    cols[:, 0] = 1.0
    D = torch.zeros(V, L_EDGES, N, device=dev, dtype=theta.dtype)
    cs, sn = torch.cos(theta), torch.sin(theta)
    for t, (p, c) in enumerate(E):
        cp, sp = cs[:, t], sn[:, t]
        pv, cv = cols[:, p].clone(), cols[:, c].clone()
        Dp, Dc = D[:, :, p].clone(), D[:, :, c].clone()
        cols[:, p] = cp * pv - sp * cv
        cols[:, c] = sp * pv + cp * cv
        D[:, :, p] = cp[:, None] * Dp - sp[:, None] * Dc
        D[:, :, c] = sp[:, None] * Dp + cp[:, None] * Dc
        D[:, t, p] = -sp * pv - cp * cv
        D[:, t, c] = cp * pv - sp * cv
    return cols, D


def decode(theta):
    cols, _ = decode_with_jac(theta)
    return cols


def build_X(u, w):
    return torch.einsum('rbp,rbq,rbc->rcpq', u, u, w)


@torch.no_grad()
def e2_exact(theta, w):
    u = decode(theta).reshape(R, B, N)
    X = build_X(u, w).reshape(R * C, N * N)
    return math.sqrt(float((X.T @ X - Tm).double().pow(2).sum()))


class Model:
    def __init__(self, theta, w):
        self.theta, self.w = theta, w
        u, D = decode_with_jac(theta)
        self.U = u.reshape(R, B, N)
        self.D = D.reshape(R, B, L_EDGES, N)
        A = build_X(self.U, w)
        self.Xf = A.reshape(R * C, N * N)
        G = self.Xf @ self.Xf.T
        self.G = G.reshape(R, C, R, C)
        self.Bm = torch.einsum('rbc,rcpq->rbpq', w, A)
        self.wr = w

    def block(self, r1, r2):
        D1, D2, U1, U2 = self.D[r1], self.D[r2], self.U[r1], self.U[r2]
        f1, f2 = D1.reshape(-1, N), D2.reshape(-1, N)
        S = self.wr[r1] @ self.G[r1, :, r2, :] @ self.wr[r2].T
        UU = U1 @ U2.T
        DD = f1 @ f2.T
        Q12, Q21 = f1 @ U2.T, f2 @ U1.T
        BU12 = self.Bm[r2] @ U1.T      # [j,p,i]
        K12 = torch.einsum('itp,jpi->itj', D1, BU12).reshape(-1, B)
        BU21 = self.Bm[r1] @ U2.T      # [i,p,j]
        K21 = torch.einsum('jtp,ipj->jti', D2, BU21).reshape(-1, B)
        ex = lambda m: m[ib][:, ib]
        return (4 * ex(S * UU) * DD + 4 * ex(S) * Q12[:, ib] * Q21[:, ib].T + 8 * K12[:, ib] * K21[:, ib].T)

    def diag(self):
        out = []
        for r in range(R):
            b = self.block(r, r)
            out.append(torch.diagonal(b).cpu().numpy())
            del b
        torch.cuda.empty_cache()
        return np.concatenate(out)


def f_auto(th, w):
    V = th.shape[0]
    cols = [torch.ones(V, dtype=th.dtype, device=dev)] + [torch.zeros(V, dtype=th.dtype, device=dev) for _ in range(N - 1)]
    cs, sn = torch.cos(th), torch.sin(th)
    for t, (p, c) in enumerate(E):
        pv, cv = cols[p], cols[c]
        cols[p] = cs[:, t] * pv - sn[:, t] * cv
        cols[c] = sn[:, t] * pv + cs[:, t] * cv
    u = torch.stack(cols, 1).reshape(R, B, N)
    X = torch.einsum('rbp,rbq,rbc->rcpq', u, u, w).reshape(R * C, N * N)
    return X.T @ X


def test():
    theta = torch.tensor(np.pi * words[N:].astype(np.float64) / 128.0, dtype=torch.float32, device=dev)
    w = torch.tensor(w0, dtype=torch.float32, device=dev)
    u2, D = decode_with_jac(theta)
    v = torch.randn_like(theta)
    _, jv = torch.func.jvp(lambda th: decode(th), (theta,), (v,))
    print('decode jacobian rel err', float((torch.einsum('vtp,vt->vp', D, v) - jv).norm() / jv.norm()), flush=True)
    m = Model(theta, w)
    _, vjp_fn = torch.func.vjp(lambda th: f_auto(th, w), theta)
    hv_auto = vjp_fn(torch.func.jvp(lambda th: f_auto(th, w), (theta,), (v,))[1])[0].detach().reshape(-1)
    vf = v.reshape(-1)
    hv = torch.zeros_like(vf)
    t0 = time.time()
    for r1 in range(R):
        for r2 in range(R):
            b = m.block(r1, r2)
            s1, s2 = r1 * B * L_EDGES, r2 * B * L_EDGES
            hv[s1:s1 + B * L_EDGES] += b @ vf[s2:s2 + B * L_EDGES]
            del b
        torch.cuda.empty_cache()
    print(f'block Hv in {time.time() - t0:.0f}s; ||Hv|| {float(hv.norm()):.5e} auto {float(hv_auto.norm()):.5e}; rel diff {float((hv - hv_auto).norm() / hv_auto.norm()):.3e}; '
          f'cosine {float((hv * hv_auto).sum() / hv.norm() / hv_auto.norm()):.8f}', flush=True)


def refit_w(theta, w, steps=400, lr=3e-4):
    wt = w.clone().detach().requires_grad_(True)
    with torch.no_grad():
        u = decode(theta).reshape(R, B, N)
    opt = torch.optim.Adam([wt], lr=lr)
    best = (1e9, wt.detach().clone())
    for _ in range(steps):
        opt.zero_grad()
        X = build_X(u, wt).reshape(R * C, N * N)
        lv = (X.T @ X - Tm).pow(2).sum()
        lv.backward()
        e = math.sqrt(float(lv))
        if e < best[0]:
            best = (e, wt.detach().clone())
        opt.step()
    return best[1], best[0]


def run(brot, outer, mu_rel, out, init=None):
    s = math.pi / (1 << (brot - 1))
    if init:
        zz = np.load(init)
        theta = torch.tensor(zz['theta'], dtype=torch.float32, device=dev)
        w = torch.tensor(zz['w'], dtype=torch.float32, device=dev)
    else:
        theta = torch.tensor(np.pi * words[N:].astype(np.float64) / 128.0, dtype=torch.float32, device=dev)
        w = torch.tensor(w0, dtype=torch.float32, device=dev)
    print(f'brot {brot} step {s:.5f} start e2 {e2_exact(theta, w):.5f} naive-round e2 {e2_exact(torch.round(theta / s) * s, w):.5f}', flush=True)
    for it in range(outer):
        t0 = time.time()
        m = Model(theta, w)
        h = m.diag()
        order = np.argsort(h, kind='stable')
        pos = np.empty(M, dtype=np.int64)
        pos[order] = np.arange(M)
        H = np.zeros((M, M), dtype=np.float32, order='F')
        for r1 in range(R):
            for r2 in range(r1, R):
                b = m.block(r1, r2).cpu().numpy()
                p1 = pos[r1 * B * L_EDGES:(r1 + 1) * B * L_EDGES]
                p2 = pos[r2 * B * L_EDGES:(r2 + 1) * B * L_EDGES]
                H[np.ix_(p1, p2)] = b
                if r1 != r2:
                    H[np.ix_(p2, p1)] = b.T
                del b
            torch.cuda.empty_cache()
            print(f'  assembled group {r1} {time.time() - t0:.0f}s', flush=True)
        # H = (H + H.T) / 2 on the lower triangle: SPOTRF reads only the lower triangle, already filled.
        d = np.diag(H).copy()
        print(f'  tr H {d.sum():.4f} naive rounding e2 {s / math.sqrt(12) * math.sqrt(d.sum()):.4f} max {d.max():.3f} min {d.min():.3e}', flush=True)
        mu = mu_rel * float(d.max())
        H[np.diag_indices(M)] += mu
        th0 = theta.detach().clone().requires_grad_(True)
        lv = (f_auto(th0, w) - Tm).pow(2).sum()
        lv.backward()
        g = th0.grad.detach().cpu().numpy().reshape(-1)[order].astype(np.float32)
        print(f'  |g| {np.linalg.norm(g):.4e}; mu {mu:.3e}; cholesky starts {time.time() - t0:.0f}s', flush=True)
        t1 = time.time()
        L, info = sl.lapack.spotrf(H, lower=1, clean=1, overwrite_a=1)
        print(f'  cholesky info {info} in {time.time() - t1:.0f}s', flush=True)
        if info != 0:
            print('CHOLESKY FAILED', info, flush=True)
            return
        ldiag = np.diag(L).astype(np.float64)
        babai_est = s / math.sqrt(12) * math.sqrt(float((ldiag ** 2).sum()))
        print(f'  Babai expected quantization e2 {babai_est:.5f} (naive {s / math.sqrt(12) * math.sqrt(float(d.sum())):.4f}, gain {math.sqrt(float(d.sum()) / float((ldiag ** 2).sum())):.2f}x)', flush=True)
        # GN objective: e^2(theta+x) ~ e0^2 + g.x + x^T H x  => Newton x = -H^-1 g / 2
        x, info2 = sl.lapack.spotrs(L, -0.5 * g, lower=1)
        th_cur = theta.detach().cpu().numpy().reshape(-1)[order]
        target = (th_cur + x) / s
        dd = np.zeros(M, dtype=np.float32)
        zv = np.zeros(M, dtype=np.int64)
        t2 = time.time()
        for i in range(M - 1, -1, -1):
            acc = float(np.dot(L[i + 1:, i], dd[i + 1:])) if i < M - 1 else 0.0
            zi = np.rint(target[i] - acc / L[i, i])
            zv[i] = int(zi)
            dd[i] = zi - target[i]
        print(f'  babai pass {time.time() - t2:.0f}s; max |word move| {np.abs(zv - np.rint(th_cur / s)).max():.0f} mean moved {np.mean(zv != np.rint(th_cur / s)):.3f}', flush=True)
        del L, H
        new_z = np.empty(M, dtype=np.int64)
        new_z[order] = zv
        new_theta = torch.tensor(new_z.astype(np.float64) * s, dtype=torch.float32, device=dev).reshape(RB, L_EDGES)
        e_fixed = e2_exact(new_theta, w)
        w2, e_w = refit_w(new_theta, w)
        print(f'  ITER {it}: e2 at Babai words (w fixed) {e_fixed:.5f}; after w refit {e_w:.5f}; total {time.time() - t0:.0f}s', flush=True)
        theta, w = new_theta, w2
        np.savez(out + f'.it{it}.npz', theta=theta.cpu().numpy(), w=w.cpu().numpy(), z=new_z, e2=e_w, brot=brot)


def polish(brot, outer, sweeps, out, init):
    """Quadratic-model greedy coordinate descent over all words, using the exact closed-form Hessian. Relinearize, refit w, repeat."""
    s = math.pi / (1 << (brot - 1))
    zz = np.load(init)
    theta = torch.tensor(zz['theta'], dtype=torch.float32, device=dev)
    w = torch.tensor(zz['w'], dtype=torch.float32, device=dev)
    print(f'polish brot {brot}: start e2 {e2_exact(theta, w):.5f}', flush=True)
    for it in range(outer):
        t0 = time.time()
        m = Model(theta, w)
        H = np.zeros((M, M), dtype=np.float32, order='F')
        for r1 in range(R):
            for r2 in range(r1, R):
                b = m.block(r1, r2).cpu().numpy()
                a1, a2 = r1 * B * L_EDGES, r2 * B * L_EDGES
                H[a1:a1 + B * L_EDGES, a2:a2 + B * L_EDGES] = b
                if r1 != r2:
                    H[a2:a2 + B * L_EDGES, a1:a1 + B * L_EDGES] = b.T
                del b
            torch.cuda.empty_cache()
        th0 = theta.detach().clone().requires_grad_(True)
        (f_auto(th0, w) - Tm).pow(2).sum().backward()
        g = th0.grad.detach().cpu().numpy().reshape(-1).astype(np.float32)
        d = np.diag(H).astype(np.float32)
        print(f'  outer {it}: assembled {time.time() - t0:.0f}s |g| {np.linalg.norm(g):.3e}', flush=True)
        x = np.zeros(M, dtype=np.float32)
        tot = 0.0
        for sw in range(sweeps):
            nmv = 0
            gain = 0.0
            for i in np.random.default_rng(sw + it).permutation(M):
                if d[i] <= 1e-12:
                    continue
                k = np.rint(-g[i] / (2 * d[i] * s))
                if k == 0:
                    continue
                dx = float(k) * s
                de = float(g[i]) * dx + float(d[i]) * dx * dx
                if de >= 0:
                    continue
                x[i] += dx
                g += 2 * dx * H[:, i]
                nmv += 1
                gain += de
            tot += gain
            print(f'   sweep {sw}: moves {nmv} model delta e2^2 {gain:.5e} cum {tot:.5e} ({time.time() - t0:.0f}s)', flush=True)
            if nmv == 0:
                break
        del H
        new_theta = theta + torch.tensor(x, dtype=torch.float32, device=dev).reshape(RB, L_EDGES)
        e_fixed = e2_exact(new_theta, w)
        w2, e_w = refit_w(new_theta, w, steps=300)
        print(f'  OUTER {it}: e2 fixed-w {e_fixed:.5f}; after w refit {e_w:.5f}; {time.time() - t0:.0f}s', flush=True)
        theta, w = new_theta, w2
        np.savez(out + f'.p{it}.npz', theta=theta.cpu().numpy(), w=w.cpu().numpy(), e2=e_w, brot=brot)


if __name__ == '__main__':
    if sys.argv[1] == 'polish':
        polish(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6])
    elif sys.argv[1] == 'test':
        test()
    else:
        run(int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), sys.argv[5], sys.argv[6] if len(sys.argv) > 6 else None)
