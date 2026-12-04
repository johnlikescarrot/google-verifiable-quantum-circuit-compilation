"""Min E2 over w for given C (ignoring Lambda): feasibility test for copy reduction."""
from refit import *
pre = np.load('../cache/pre_brot7_round.npz')
R, B, C0 = int(pre['R']), int(pre['B']), int(pre['C'])
Cn = int(sys.argv[1])
prob = Problem(pre, R, B)
w0 = pre['w0']
# init: per group, best rank-Cn approx of P = A A^T in M-metric
w = np.zeros((R, B, Cn))
for r in range(R):
    A = w0[r]
    Mr = pre['M'][r*B:(r+1)*B, r*B:(r+1)*B]
    ev, V = np.linalg.eigh(Mr); ev = np.clip(ev, 1e-12, None)
    Mh = V @ np.diag(np.sqrt(ev)) @ V.T; Mih = V @ np.diag(1/np.sqrt(ev)) @ V.T
    Pm = Mh @ A @ A.T @ Mh
    e, Q = np.linalg.eigh(Pm)
    idx = np.argsort(e)[::-1][:Cn]
    w[r] = Mih @ Q[:, idx] * np.sqrt(np.clip(e[idx], 0, None))
w = torch.as_tensor(w).requires_grad_(True)
W = torch.zeros(R, Cn)
def f():
    o = prob.parts(w, W, 0.0, False)
    return o['e2sq']
print('init E2', math.sqrt(float(f())))
opt = torch.optim.LBFGS([w], lr=1, max_iter=2000, history_size=50, tolerance_grad=1e-15, tolerance_change=1e-18, line_search_fn='strong_wolfe')
def closure():
    opt.zero_grad(); v = f(); v.backward(); return v
for it in range(3):
    opt.step(closure)
    print(it, 'E2', math.sqrt(float(f())))
