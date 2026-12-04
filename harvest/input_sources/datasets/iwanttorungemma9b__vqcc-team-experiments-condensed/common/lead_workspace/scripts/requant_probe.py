"""Probe: requantize current words to brot-1 bits, refit weights for min E2."""
from common import *
from refit import Problem
import torch, math
pre0 = np.load('../cache/pre_Q1.npz')
words = pre0['words']; te = pre0['tree_edges']
bnew = int(sys.argv[1])
shift = 8 - bnew
wq = ((words + (1 << (shift - 1))) >> shift) % (1 << bnew) if shift > 0 else words
ref = load_ref_cached(); S, b1 = fixed_shifts()
u = decode(wq, te, bnew); u = u / np.linalg.norm(u, axis=1, keepdims=True)
N = 76; R, B, C = 8, 143, 45
U2 = u[76:]
tei = np.asarray(ref['tei'], dtype=np.float64).reshape(N*N, N*N)
d = np.eye(N).reshape(-1); Sv = S.reshape(-1)
Tp = tei + 0.5*np.outer(Sv, d) + 0.5*np.outer(d, Sv)
Z = np.einsum('tp,tq->pqt', U2, U2).reshape(N*N, -1)
pre = dict(pre0); pre['K'] = Z.T @ (Tp @ Z); pre['M'] = (U2 @ U2.T)**2; pre['U2'] = U2; pre['V1'] = u[:76]
prob = Problem(pre, R, B)
w = torch.as_tensor(pre0['w0']).clone().requires_grad_(True); W = torch.zeros(R, C)
f = lambda: prob.parts(w, W, 0.0, False)['e2sq']
print('E2 at old weights', math.sqrt(float(f())))
opt = torch.optim.LBFGS([w], lr=1, max_iter=3000, history_size=50, tolerance_grad=1e-15, tolerance_change=1e-18, line_search_fn='strong_wolfe')
def closure():
    opt.zero_grad(); v = f(); v.backward(); return v
for it in range(2):
    opt.step(closure); print(it, 'min E2', math.sqrt(float(f())))
