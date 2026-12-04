"""Min E2 for C > C0: start from current w plus small random extra copies."""
from refit import *
pre = np.load('../cache/pre_Q1.npz')
R, B, C0 = int(pre['R']), int(pre['B']), int(pre['C'])
Cn = int(sys.argv[1]); rng = np.random.default_rng(1)
prob = Problem(pre, R, B)
w = np.concatenate([pre['w0'], rng.normal(0, 1e-3, (R, B, Cn - C0))], 2)
w = torch.as_tensor(w).requires_grad_(True); W = torch.zeros(R, Cn)
f = lambda: prob.parts(w, W, 0.0, False)['e2sq']
opt = torch.optim.LBFGS([w], lr=1, max_iter=3000, history_size=50, tolerance_grad=1e-15, tolerance_change=1e-18, line_search_fn='strong_wolfe')
def closure():
    opt.zero_grad(); v = f(); v.backward(); return v
for it in range(3):
    opt.step(closure); print(Cn, it, 'min E2', math.sqrt(float(f().detach())), flush=True)
