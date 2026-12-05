"""Fix w (E2 fixed & feasible); optimize W (R,C) with SLSQP: min Lambda s.t. gap>=gmin, e1<=e1max."""
from refit import *
from scipy.optimize import minimize
pre = np.load(sys.argv[1] if len(sys.argv) > 1 else '../cache/pre_Q1.npz')
R, B, C = int(pre['R']), int(pre['B']), int(pre['C'])
prob = Problem(pre, R, B)
w = torch.as_tensor(pre['w0']); W0 = pre['W0'].copy()
gmin = GAP_FLOOR + 1e-7; e1max = 0.0199
def ev(x, key):
    W = torch.as_tensor(x.reshape(R, C)).requires_grad_(True)
    o = prob.parts(w, W, 0.0, True)
    val = {'Lam': o['gap']*(2*o['Lam']-o['gap']), 'gap': o['gap'] - gmin, 'e1': e1max**2 - o['e1sq']}[key]
    val.backward()
    return float(val), W.grad.numpy().ravel().copy()
cache = {}
def get(x, key):
    k = (x.tobytes(), key)
    if k not in cache: cache[k] = ev(x, key)
    return cache[k]
print('start', prob.exact(w, torch.as_tensor(W0)))
res = minimize(lambda x: get(x, 'Lam')[0], W0.ravel(), jac=lambda x: get(x, 'Lam')[1], method='SLSQP',
               constraints=[{'type': 'ineq', 'fun': lambda x: get(x, 'gap')[0], 'jac': lambda x: get(x, 'gap')[1]},
                            {'type': 'ineq', 'fun': lambda x: get(x, 'e1')[0], 'jac': lambda x: get(x, 'e1')[1]}],
               options={'maxiter': 400, 'ftol': 1e-12})
print(res.message, res.nit)
Wn = torch.as_tensor(res.x.reshape(R, C))
print('end', prob.exact(w, Wn))
np.save('../candidates/W_only_opt.npy', res.x.reshape(R, C))
